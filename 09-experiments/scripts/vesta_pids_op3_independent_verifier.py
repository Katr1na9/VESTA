from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from vesta_pids_ht2 import compile_contract_batch


WORK_ORDER = (
    "vesta-pids-op3-track-o-oracle-assisted-synthetic-"
    "end-to-end-qualification-v0.1"
)
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_OP3_TRACK_O_ORACLE_ASSISTED_SYNTHETIC_E2E_QUALIFICATION_v0.1"
)
HT1_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_"
    "COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json"
)
REQUIRED_INDEX_FIELDS = {
    "evidence_graph_id",
    "node_ids",
    "edge_ids",
    "event_ids",
    "identity_alias_map",
    "timestamp_records",
    "edge_event_types",
    "host_process_file_identity_records",
    "visibility_contract_id",
    "manifest_hash",
    "synthetic_or_contract_only",
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if condition else "FAIL",
                "detail": detail,
            }
        )

    pins = load(out / "op2_pin_validation.json")
    stages = load(out / "track_o_pipeline_stage_registry.json")
    fixtures = load(out / "track_o_fixture_execution_registry.json")
    acceptance = load(out / "ht2_acceptance_report.json")
    materializer = load(out / "op2_materializer_invocation_report.json")
    census = load(out / "op1_gt_item_consumption_census.json")
    effects = load(out / "effect_separation_ledger.json")
    replay = load(out / "dual_run_replay_report.json")
    study_a = load(out / "study_a_noninterference_report.json")
    controls = load(out / "synthetic_negative_control_report.json")
    runtime = load(out / "runtime_invocation_report.json")
    policy = load(out / "downstream_requestability_policy.json")
    ht1_manifest = load(repo / HT1_REL)
    run1 = load(out / "run1/execution_manifest.json")
    run2 = load(out / "run2/execution_manifest.json")

    check("OP3-V-01", pins["all_match"] is True, "all OP1/OP2/C2/stack pins match")
    check(
        "OP3-V-02",
        stages["registered_before_first_ht2_invocation"] is True
        and stages["results_observed_before_registry_freeze"] is False
        and len(stages["rows"]) == 11,
        "pipeline stage registry frozen before execution",
    )
    check(
        "OP3-V-03",
        fixtures["registry_frozen_before_execution"] is True
        and fixtures["n_semantic_fixtures"] == 20
        and fixtures["n_execution_variants"] == 21
        and len(fixtures["rows"]) == 21
        and fixtures["historical_expected_registry_read"] is False,
        "full fixture registry without favorable subset or expected-result reads",
    )
    check(
        "OP3-V-04",
        acceptance["n_invocations"] == 21
        and acceptance["n_accept"] == 21
        and acceptance["n_reject"] == 0
        and acceptance["HT2_ACCEPTS_OP2_MATERIALIZED_EVIDENCE_INDEX"] is True,
        "all baseline HT2 invocations accept",
    )
    check(
        "OP3-V-05",
        materializer["op2_materializer_stack_digest"]
        == "0341d0f34be24cb2e32987706cc56975fa9df37b985eac845ce50a4ff86a2b6f"
        and materializer["n_fields_from_op1_gt_items"] == 0
        and materializer["gt_fields_used"] == [],
        "OP2 materializer unchanged and GT-free",
    )
    check(
        "OP3-V-06",
        census["n_items"] == 5
        and census["n_classified"] == 5
        and census["n_consumed_in_reconstruction"] == 0
        and census["consumed_item_ids"] == [],
        "complete five-item GT consumption census",
    )
    check(
        "OP3-V-07",
        all(
            row["consumed_by_track_o_reconstruction"] is False
            and row["affects_traversal_control"] is False
            and row["affects_evidence_index_materialization"] is False
            for row in census["rows"]
        ),
        "no GT traversal or index effect",
    )
    check(
        "OP3-V-08",
        effects["gt_privilege_effect"]["status"] == "NOT_OBSERVED"
        and effects["op2_index_is_gt_derived"] is False
        and effects["invalid_evidence_index_resolution_is_gt_assisted_gain"] is False,
        "effect channels separated honestly",
    )
    check(
        "OP3-V-09",
        run1 == run2
        and replay["byte_exact_summary_match"] is True
        and replay["status"] == "BYTE_EXACT_MATCH",
        "dual-run canonical replay",
    )
    check(
        "OP3-V-10",
        controls["n_controls"] == 3
        and controls["n_pass"] == 3
        and controls["status"] == "PASS",
        "J16/J17/J18 negative controls retained and pass",
    )
    check(
        "OP3-V-11",
        study_a["track_f_changed"] is False
        and study_a["c2_preserved"] is True
        and study_a["c2_success_criterion"] == "SUCCESS-B"
        and study_a["contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS",
        "Study A remains frozen",
    )
    check(
        "OP3-V-12",
        runtime["N_ORTHRUS_RUNTIME_INVOCATIONS"] == 0
        and runtime["N_TRACK_N_RUNTIME_INVOCATIONS"] == 0
        and runtime["N_TRACK_F_RUNTIME_INVOCATIONS"] == 0
        and runtime["N_N_VS_O_COMPARISON_INVOCATIONS"] == 0,
        "no Track N/F/comparison runtime",
    )
    check(
        "OP3-V-13",
        policy["N_VS_O_COMPARISON_REQUESTABLE"] is True
        and policy["N_VS_O_COMPARISON_AUTHORIZED_BY_THIS_RESULT"] is False
        and policy["EI1_REQUESTABLE"] is False
        and policy["HI4F_T_R3_REQUESTABLE"] is False,
        "downstream requestability and authorization separated",
    )

    # Independently replay HT2 on every sealed run1 request without importing OP3.
    independent_matches = 0
    index_contract_matches = 0
    no_gt_surface = 0
    for row in fixtures["rows"]:
        variant = row["variant_id"]
        record = load(out / "run1" / variant / "track_o_execution.json")
        request = record["stage_outputs"]["O8_C1_CANONICAL_REQUEST"]
        index_registry = request["evidence_indexes"]
        index = index_registry[next(iter(index_registry))]
        if set(index) == REQUIRED_INDEX_FIELDS and index["synthetic_or_contract_only"] is True:
            index_contract_matches += 1
        if (
            record["op1_gt_items_consumed"] == []
            and request["input_provenance"]["op1_gt_items_consumed"] == []
            and request["input_provenance"]["fields_from_op1_gt_items_in_evidence_index"] == 0
        ):
            no_gt_surface += 1
        replayed = compile_contract_batch(request, ht1_semantics_manifest=ht1_manifest)
        if replayed == record["ht2"]["output"]:
            independent_matches += 1
    check(
        "OP3-V-14",
        independent_matches == 21,
        "independent native HT2 replay matches all 21 sealed outputs",
    )
    check(
        "OP3-V-15",
        index_contract_matches == 21 and no_gt_surface == 21,
        "all sealed requests carry complete GT-free OP2 indexes",
    )

    return {
        "work_order": WORK_ORDER,
        "verifier_independent": True,
        "issuer_module_imported": False,
        "op3_pipeline_module_imported": False,
        "native_ht2_replays": 21,
        "native_ht2_replay_matches": independent_matches,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(row["status"] == "PASS" for row in checks),
        "n_fail": sum(row["status"] == "FAIL" for row in checks),
        "status": "MATCH" if all(row["status"] == "PASS" for row in checks) else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    report = args.report.resolve() if args.report else out / "independent_verifier_report.json"
    result = verify(repo, out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
