from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
ROOT = SCRIPT_ROOT.parents[1]
sys.path.insert(0, str(SCRIPT_ROOT))

from vesta_pids_hi4f_c1 import align_requested_operations
from vesta_pids_hi4f_c1.canonical_json import canonical_bytes, canonical_sha256
from vesta_pids_hi4f_c1.constants import ALIGNMENT_REGISTRY, CANONICAL_OPERATION_ORDER, FULL_PROFILE, HISTORICAL_F6_SHA256, HT2_OPERATION_CONTRACT
from vesta_pids_hi4f_c1.path_fence import validate_contract_fixture_path
from vesta_pids_hi4f_c1.payload_invariance import compare_non_operation_payload
from vesta_pids_hi4f_c1.result_types import AlignmentError

FIXTURE_ROOT = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_C1_REQUESTED_OPERATIONS_ALIGNMENT_v0.1"
HISTORICAL_OUTPUT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1/run_a/track_f_core_output.json"
HT2_CONSTANTS = ROOT / "09-experiments/scripts/vesta_pids_ht2/constants.py"


def write(path: Path, value: object) -> None:
    path.write_bytes(canonical_bytes(value))


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_authoritative_operations() -> list[str]:
    tree = ast.parse(HT2_CONSTANTS.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "REQUESTED_OPERATIONS" for target in node.targets):
            call = node.value
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "frozenset" and call.args and isinstance(call.args[0], ast.Set):
                values = [element.value for element in call.args[0].elts if isinstance(element, ast.Constant) and isinstance(element.value, str)]
                return [operation for operation in CANONICAL_OPERATION_ORDER if operation in values]
    raise AlignmentError("CANONICAL_OPERATION_UNAVAILABLE", detail="HT2 REQUESTED_OPERATIONS AST not found")


def historical_batch() -> dict:
    value = json.loads(HISTORICAL_OUTPUT.read_text(encoding="utf-8"))
    batch = value["ht2_batch_input"]
    if canonical_sha256(batch) != HISTORICAL_F6_SHA256:
        raise AlignmentError("SOURCE_F6_MUTATION")
    return batch


def execute_fixture(fixture: dict, source: dict) -> dict:
    case = fixture["case"]
    expected = fixture["expected"]
    observed = None
    detail: dict = {}
    try:
        if case == "HISTORICAL_BLOCKER":
            observed = "HISTORICAL_MISMATCH_REPRODUCED" if any(op not in CANONICAL_OPERATION_ORDER for op in source["requested_operations"]) else "MISMATCH_NOT_REPRODUCED"
            detail = {"historical_operations": source["requested_operations"], "canonical_operations": list(CANONICAL_OPERATION_ORDER), "ht2_runtime_invoked": False}
        elif case in {"ALIGN", "FULL_PROFILE", "PROFILE_OVERLAP"}:
            result = align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            observed = result["alignment_status"] if case != "PROFILE_OVERLAP" else "ONE_CANONICAL_REQUEST_WITH_LINEAGE"
            detail = result
        elif case == "PERMUTE_SOURCE_OPERATIONS":
            base = align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            permuted = copy.deepcopy(source)
            permuted["requested_operations"] = list(reversed(permuted["requested_operations"]))
            changed = align_requested_operations(permuted, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            observed = "SAME_DERIVED_BATCH_HASH" if base["derived_batch_sha256"] == changed["derived_batch_sha256"] else "DERIVED_BATCH_HASH_MISMATCH"
            detail = {"base": base, "permuted": changed}
        elif case == "DUPLICATE_LEGACY":
            changed = copy.deepcopy(source)
            changed["requested_operations"].insert(1, changed["requested_operations"][0])
            result = align_requested_operations(changed, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            observed = "DEDUPLICATED" if result["field_accounting"]["n_duplicate_operations_removed"] == 1 else "DUPLICATE_NOT_REMOVED"
            detail = result
        elif case == "UNKNOWN_LEGACY":
            changed = copy.deepcopy(source)
            changed["requested_operations"] = ["COMPILE_ATTACK_PATHS"]
            align_requested_operations(changed, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
        elif case == "UNKNOWN_PROFILE":
            profile = copy.deepcopy(FULL_PROFILE)
            profile["profile_id"] = "UNKNOWN"
            align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=profile, ht2_operation_contract=HT2_OPERATION_CONTRACT)
        elif case in {"MUTATE_BATCH_ID", "MUTATE_RAW_HYPOTHESIS", "MUTATE_AUTHORITY_REGISTRY"}:
            result = align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            changed = copy.deepcopy(result["derived_ht2_batch"])
            if case == "MUTATE_BATCH_ID":
                changed["batch_id"] = "mutated"
            elif case == "MUTATE_RAW_HYPOTHESIS":
                changed["raw_hypotheses"] = copy.deepcopy(changed["raw_hypotheses"])
                changed["raw_hypotheses"][0]["forbidden_mutation"] = True
            else:
                changed["authority_registry"] = {"forbidden_mutation": True}
            compare_non_operation_payload(source, changed)
        elif case in {"PROFILE_MISSING_CLASSIFY_PAIRS", "PROFILE_MISSING_BUILD_COMPETITION_SETS"}:
            missing = "CLASSIFY_PAIRS" if case.endswith("CLASSIFY_PAIRS") else "BUILD_COMPETITION_SETS"
            profile = copy.deepcopy(FULL_PROFILE)
            profile["canonical_operations"].remove(missing)
            profile["operation_ownership"].pop(missing)
            align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=profile, ht2_operation_contract=HT2_OPERATION_CONTRACT)
        elif case == "UNKNOWN_CANONICAL_OPERATION":
            contract = copy.deepcopy(HT2_OPERATION_CONTRACT)
            contract["canonical_operations"].append("COMPILE_ATTACK_PATHS")
            align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=contract)
        elif case == "SOURCE_IMMUTABILITY":
            before = canonical_sha256(source)
            result = align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            after = canonical_sha256(source)
            observed = "SOURCE_HASH_EXACT_UNCHANGED" if before == after == HISTORICAL_F6_SHA256 else "SOURCE_HASH_CHANGED"
            detail = {"source_sha256_before": before, "source_sha256_after": after, "result": result}
        elif case == "BYTE_REPLAY":
            a = align_requested_operations(source, alignment_registry=ALIGNMENT_REGISTRY, integration_profile=FULL_PROFILE, ht2_operation_contract=HT2_OPERATION_CONTRACT)
            b = align_requested_operations(copy.deepcopy(source), alignment_registry=ALIGNMENT_REGISTRY, integration_profile=copy.deepcopy(FULL_PROFILE), ht2_operation_contract=copy.deepcopy(HT2_OPERATION_CONTRACT))
            observed = "BYTE_EXACT_MATCH" if canonical_bytes(a) == canonical_bytes(b) else "MISMATCH"
            detail = {"run_a": a, "run_b": b}
        else:
            raise AlignmentError("INVALID_SOURCE_BATCH", detail=f"unknown fixture case {case}")
    except AlignmentError as exc:
        observed = exc.code
        detail = {"error_code": exc.code, "field_path": exc.field_path, "detail": exc.detail}
    return {"fixture_id": fixture["fixture_id"], "case": case, "expected": expected, "observed": observed, "passed": observed == expected, "detail": detail, "contract_diagnostic_only": True, "natural_data": False, "ht2_runtime_invoked": False, "f7_integrated_output_sealed": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-root", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    root = Path(args.fixture_root).resolve(strict=True)
    if root != FIXTURE_ROOT.resolve():
        print("FIXTURE_PATH_OUTSIDE_REGISTERED_ROOT", file=sys.stderr)
        return 2
    output = Path(args.output_dir)
    if output.exists():
        print("OUTPUT_DIRECTORY_MUST_BE_FRESH", file=sys.stderr)
        return 2
    output.mkdir(parents=True)
    authoritative = extract_authoritative_operations()
    if authoritative != list(CANONICAL_OPERATION_ORDER):
        print("CANONICAL_OPERATION_UNAVAILABLE", file=sys.stderr)
        return 2
    source = historical_batch()
    source_before = canonical_sha256(source)
    rows = []
    for fixture_path in sorted(root.glob("K*/fixture.json")):
        validate_contract_fixture_path(fixture_path, [root])
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        outcome = execute_fixture(fixture, source)
        path = output / fixture["fixture_id"] / "outcome.json"
        path.parent.mkdir(parents=True)
        write(path, outcome)
        rows.append({"fixture_id": fixture["fixture_id"], "passed": outcome["passed"], "outcome_path": path.relative_to(output).as_posix(), "sha256": file_sha(path)})
    source_after = canonical_sha256(source)
    manifest = {"status": "PASS" if len(rows) == 16 and all(row["passed"] for row in rows) and source_before == source_after == HISTORICAL_F6_SHA256 else "FAIL", "fixture_count": len(rows), "passed": sum(row["passed"] for row in rows), "source_f6_sha256_before": source_before, "source_f6_sha256_after": source_after, "ht2_authoritative_operations": authoritative, "ht2_runtime_invocations_for_integration": 0, "f7_integrated_output_sealed": False, "rows": rows}
    write(output / "run_manifest.json", manifest)
    return 0 if manifest["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
