from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parents[1]
sys.path.insert(0, str(SCRIPT_ROOT))

TRACK_F_MANIFEST_SHA = "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c"
HT2_MANIFEST_SHA = "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"
HT1_SHA = "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304"
HI4F_SHA = "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af"


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_manifest(path: Path, expected: str) -> dict:
    if sha(path) != expected:
        raise ValueError(f"ENTRY_PIN_MISMATCH:{path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    mismatches = []
    for row in manifest["rows"]:
        target = ROOT / row["path"]
        if not target.is_file() or sha(target) != row["sha256"]:
            mismatches.append(row["path"])
    if mismatches:
        raise ValueError(f"STACK_MANIFEST_MISMATCH:{mismatches[0]}")
    return {"stack_id": manifest["stack_id"], "manifest_sha256": expected, "entry_count": len(manifest["rows"]), "mismatch_count": 0, "status": "MATCH"}


def charter_bundle() -> dict:
    registry_path = ROOT / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/investigation_question_type_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    return {"ht1_semantics_manifest_hash": HT1_SHA, "question_registry": {"question_types": [row["question_type"] for row in registry["entries"]]}, "authority_registry": {}, "hi4f_charter_hash": HI4F_SHA}


def write(path: Path, value: object) -> None:
    path.write_bytes(canonical_bytes(value))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--track-f-stack-manifest", required=True)
    parser.add_argument("--hi4f-charter", required=True)
    parser.add_argument("--ht2-stack-manifest", required=True)
    parser.add_argument("--ht1-semantics-manifest", required=True)
    args = parser.parse_args()
    output = Path(args.output_dir)
    if output.exists():
        print("OUTPUT_DIRECTORY_MUST_BE_FRESH", file=sys.stderr)
        return 2
    output.mkdir(parents=True)
    try:
        track_manifest = Path(args.track_f_stack_manifest).resolve(strict=True)
        ht2_manifest = Path(args.ht2_stack_manifest).resolve(strict=True)
        stack_before = {"track_f": validate_manifest(track_manifest, TRACK_F_MANIFEST_SHA), "ht2": validate_manifest(ht2_manifest, HT2_MANIFEST_SHA)}
        fixture = Path(args.input).resolve(strict=True)
        allowed = (ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1").resolve()
        if allowed not in fixture.parents or any(token in fixture.as_posix().lower() for token in ("ground_truth", "cadets_e3", "evaluator_only", "u5_records")):
            raise ValueError("FORBIDDEN_FIXTURE_PATH")
        raw_input = json.loads(fixture.read_text(encoding="utf-8"))
        expected_provenance = {"source_type": "SYNTHETIC", "natural_data": False, "cadets_e3": False, "ground_truth": False, "u5": False}
        if raw_input["input_provenance"] != expected_provenance:
            raise ValueError("INVALID_FIXTURE_PROVENANCE")
        ht1_manifest = json.loads(Path(args.ht1_semantics_manifest).read_text(encoding="utf-8"))
        hi4f_dir = Path(args.hi4f_charter).resolve(strict=True)
        if sha(hi4f_dir / "sha256sums.json") != HI4F_SHA:
            raise ValueError("ENTRY_PIN_MISMATCH:HI4F")

        from vesta_pids_hi4f_t import run_integration

        result = run_integration(raw_input, charter_bundle=charter_bundle(), ht1_semantics_manifest=ht1_manifest)
        stack_after = {"track_f": validate_manifest(track_manifest, TRACK_F_MANIFEST_SHA), "ht2": validate_manifest(ht2_manifest, HT2_MANIFEST_SHA)}
        artifacts = {
            "track_f_core_output.json": result["track_f_output"],
            "pre_ht2_track_f_output_seal.json": result["pre_ht2_seal"],
            "track_f_f6_batch_validation.json": result["f6_exactness"],
            "ht2_runtime_invocation_report.json": result["ht2_invocation"],
            "ht2_output_contract_validation.json": result["ht2_validation"],
            "no_backflow_decision.json": result["no_backflow"],
            "stage_ledger.json": result["stage_ledger"],
            "pre_import_module_hash_validation.json": stack_before,
            "post_execution_module_hash_validation.json": stack_after,
        }
        for name, value in artifacts.items():
            write(output / name, value)
        rows = [{"path": name, "bytes": (output / name).stat().st_size, "sha256": sha(output / name)} for name in sorted(artifacts)]
        status = "BLOCKED_AT_S5_HT2_BATCH_REJECTION" if not result["ht2_invocation"]["accepted"] else "INTEGRATED"
        write(output / "run_manifest.json", {"status": status, "rows": rows})
        if not result["ht2_invocation"]["accepted"]:
            print(f"HT2_BATCH_REJECTION:{result['ht2_invocation']['error_code']}:{result['ht2_invocation']['field_path']}", file=sys.stderr)
            return 2
        return 0
    except (OSError, ValueError, KeyError) as exc:
        write(output / "hard_stop.json", {"status": "FAIL", "error": str(exc)})
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
