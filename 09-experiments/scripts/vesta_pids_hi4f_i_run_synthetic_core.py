from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_ROOT))

from vesta_pids_hi4f_i import run_track_f_core
from vesta_pids_hi4f_i.canonical_json import canonical_bytes, load_json_strict
from vesta_pids_hi4f_i.error_codes import ContractError
from vesta_pids_hi4f_i.path_fence import validate_input_path


ROOT = SCRIPT_ROOT.parents[1]
HI4F_DIR = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1"
HT2_DIR = ROOT / "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1"
HT1_DIR = ROOT / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"

DIRECT_PINS = {
    "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md": "0026ad79c9b56b1d6eb45ed5e015599ab64bcbe890acf3a426048407a5fba501",
    "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json": "4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/vesta_pids_hi4f_gate_decision.json": "58b23995c4e4bdb67d3191273703a07f105b4e0963e1d7307f5fc91acd676fa8",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af",
    "08-writing/vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-review-packet-v0.1-20260806.md": "11fa33cdf39f6daceacc73ed84d53aefeb5de983ff47688ade13142ebf635304",
    "09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json": "60ac4852e856e2e20c71f2f723e56e0bd0f10dc22c8f3840334d69c87e2702e1",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json": "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/independent_verifier_report.json": "b3c70941b77b8cf7abfd96189d32baf65f1b94bdea44f3a9be96387afcfc213e",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json": "22a2093fda014ef8e0f3b4b2e9f7b61cff6016c46f761e8c8ca3e5910907025b",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
}


def validate_direct_pins() -> None:
    for relative, expected in DIRECT_PINS.items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ContractError("ENTRY_PIN_MISMATCH", detail=relative)


def charter_bundle() -> dict:
    question_registry = load_json_strict((HT1_DIR / "investigation_question_type_registry.json").read_text(encoding="utf-8"))
    return {
        "ht1_semantics_manifest_hash": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304",
        "question_registry": {"question_types": [row["question_type"] for row in question_registry["entries"]]},
        "authority_registry": {},
        "hi4f_charter_hash": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--hi4f-charter", required=True)
    parser.add_argument("--ht2-stack-manifest", required=True)
    args = parser.parse_args()
    try:
        validate_direct_pins()
        allowed_root = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_I_CORE_IMPLEMENTATION_v0.1"
        input_path = validate_input_path(args.input, allowed_roots=[allowed_root])
        hi4f_path = Path(args.hi4f_charter).resolve(strict=True)
        ht2_path = Path(args.ht2_stack_manifest).resolve(strict=True)
        if hi4f_path != HI4F_DIR.resolve() or ht2_path != (HT2_DIR / "ht2_stack_manifest.json").resolve():
            raise ContractError("CHARTER_PATH_MISMATCH")
        raw_input = load_json_strict(input_path.read_text(encoding="utf-8"))
        output_root = Path(args.output_dir)
        if output_root.exists():
            raise ContractError("OUTPUT_DIRECTORY_MUST_BE_FRESH", detail=str(output_root))
        output_root.mkdir(parents=True)
        result = run_track_f_core(raw_input, charter_bundle=charter_bundle())
        artifacts = {
            "core_output.json": result,
            "stage_ledger.json": result["stage_ledger"],
            "field_accounting.json": result["field_accounting"],
            "diagnostics.json": result["diagnostics"],
            "ht2_batch_input.json": result["ht2_batch_input"],
        }
        manifest_rows = []
        for name, value in sorted(artifacts.items()):
            raw = canonical_bytes(value)
            (output_root / name).write_bytes(raw)
            manifest_rows.append({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        (output_root / "manifest.json").write_bytes(canonical_bytes({"rows": manifest_rows, "status": "F0_F5_EXECUTED_F6_INPUT_PREPARED_HT2_NOT_INVOKED"}))
        return 0
    except (ContractError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

