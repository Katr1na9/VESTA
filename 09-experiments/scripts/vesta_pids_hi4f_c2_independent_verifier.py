from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_ALIGNMENT_v0.1"
)
R2 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
)
C1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1"
)
GATE = "BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE"
REQUEST_SHA = "e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011"
REJECTION_SHA = "406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value) + b"\n")


def check(checks: list[dict[str, Any]], check_id: str, condition: bool, detail: str) -> None:
    checks.append(
        {
            "check_id": check_id,
            "status": "MATCH" if condition else "MISMATCH",
            "detail": detail,
        }
    )


def main() -> int:
    checks: list[dict[str, Any]] = []
    pin = load(OUT / "entry_pin_validation.json")
    census = load(OUT / "evidence_index_contract_census.json")
    producer = load(OUT / "track_f_evidence_index_producer_contract.json")
    c1_behavior = load(OUT / "c1_evidence_index_behavior_contract.json")
    consumer = load(OUT / "ht2_evidence_index_consumer_contract.json")
    consistency = load(OUT / "ht2_evidence_index_internal_consistency_report.json")
    mismatch = load(OUT / "evidence_index_mismatch_classification.json")
    ownership = load(OUT / "evidence_index_contract_ownership_decision.json")
    equivalence = load(OUT / "evidence_index_semantic_equivalence_proof.json")
    dispositions = load(OUT / "evidence_index_source_field_disposition_registry.json")
    transform = load(OUT / "c2_authorized_evidence_index_transformation_contract.json")
    non_evidence = load(OUT / "c2_non_evidence_payload_invariance_report.json")
    operations = load(OUT / "c2_requested_operations_invariance_report.json")
    j01 = load(OUT / "j01_evidence_index_blocker_reconstruction.json")
    derivation = load(OUT / "j01_c2_static_alignment_derivation.json")
    a1 = load(OUT / "c2_a1_composition_contract.json")
    replay = load(OUT / "c2_alignment_replay_report.json")
    decision = load(OUT / "vesta_pids_hi4f_c2_gate_decision.json")

    check(checks, "C2-IV-001", pin["status"] == "MATCH", "all entry inventories and hard pins")
    check(
        checks,
        "C2-IV-002",
        pin["inventories"]["R2"]["declared_entries"] == 234
        and pin["inventories"]["R2"]["missing_or_mismatch"] == 0,
        "R2 234/234",
    )
    r2_gate = load(R2 / "vesta_pids_hi4f_t_r2_gate_decision.json")
    check(
        checks,
        "C2-IV-003",
        r2_gate.get("SUCCESS_CRITERION", r2_gate.get("success_criterion")) == "SUCCESS-B",
        "historical R2 SUCCESS-B",
    )
    check(
        checks,
        "C2-IV-004",
        r2_gate.get("VESTA_PIDS_HI4F_T_R2_GATE", r2_gate.get("gate"))
        == "BLOCKED_NEW_HT2_CONTRACT_REJECTION",
        "historical R2 gate unchanged",
    )
    r2_registry = load(R2 / "canonical_ht2_request_seal_registry.json")
    r2_rejection = load(R2 / "ht2_rejection_registry.json")
    check(
        checks,
        "C2-IV-005",
        r2_registry[0]["sha256"] == REQUEST_SHA,
        "full sealed J01 request SHA",
    )
    check(
        checks,
        "C2-IV-006",
        r2_rejection[0]["derived_canonical_ht2_request_sha256"] == REQUEST_SHA
        and r2_rejection[0]["error_code"] == "INVALID_EVIDENCE_INDEX"
        and r2_rejection[0]["field_path"] == "$.evidence_index.node_ids",
        "exact sealed blocker",
    )
    ht2_execution = load(R2 / "fixtures/J01_complete_single/ht2_execution.json")
    check(
        checks,
        "C2-IV-007",
        ht2_execution["result_sha256"] == REJECTION_SHA,
        "full sealed rejection SHA",
    )
    check(
        checks,
        "C2-IV-008",
        census["status"] == "PASS"
        and census["n_unclassified_contract_occurrences"] == 0
        and census["n_contract_occurrences_classified"] > 0,
        "complete classified census",
    )

    track_f_core = (
        REPO / "09-experiments/scripts/vesta_pids_hi4f_i/core_pipeline.py"
    ).read_text(encoding="utf-8")
    track_f_preparer = (
        REPO / "09-experiments/scripts/vesta_pids_hi4f_i/ht2_batch_preparer.py"
    ).read_text(encoding="utf-8")
    check(
        checks,
        "C2-IV-009",
        '"evidence_graph_id": sealed["evidence_graph"]["evidence_graph_id"]'
        in track_f_core
        and '"selected_subgraph_ref": selected["selected_subgraph_id"]'
        in track_f_core
        and '"node_ids"' not in track_f_core[
            track_f_core.index("evidence_indexes =") : track_f_core.index("ht2_contract =")
        ],
        "Track F produces descriptors without node_ids",
    )
    check(
        checks,
        "C2-IV-010",
        '"evidence_indexes": sorted(evidence_indexes' in track_f_preparer,
        "Track F keeps plural registry",
    )
    check(
        checks,
        "C2-IV-011",
        producer["object_type"] == "LOOKUP_DESCRIPTOR"
        and producer["node_ids_semantics"] == "ABSENT_NOT_MATERIALIZED"
        and producer["grouping_semantically_meaningful"] is True,
        "producer contract reconstruction",
    )

    c1_source = (
        REPO / "09-experiments/scripts/vesta_pids_hi4f_c1/operation_alignment.py"
    ).read_text(encoding="utf-8")
    c1_invariance = (
        REPO / "09-experiments/scripts/vesta_pids_hi4f_c1/payload_invariance.py"
    ).read_text(encoding="utf-8")
    check(
        checks,
        "C2-IV-012",
        'derived["requested_operations"] = derived_operations' in c1_source
        and "compare_non_operation_payload(source_snapshot, derived)" in c1_source
        and 'key != "requested_operations"' in c1_invariance,
        "historical C1 changes operations only",
    )
    check(
        checks,
        "C2-IV-013",
        c1_behavior["historical_c1_evidence_index_alignment_coverage"] == "NONE"
        and c1_behavior["behavior"] == "PASSTHROUGH_UNCHANGED",
        "C1 evidence contract not retroactively extended",
    )

    ht2_batch = (
        REPO / "09-experiments/scripts/vesta_pids_ht2/batch_pipeline.py"
    ).read_text(encoding="utf-8")
    ht2_index = (
        REPO / "09-experiments/scripts/vesta_pids_ht2/evidence_index.py"
    ).read_text(encoding="utf-8")
    for field in consumer["required_item_fields"]:
        check(
            checks,
            f"C2-IV-HT2-{field}",
            f'"{field}"' in ht2_index,
            f"HT2 required materialized field {field}",
        )
    check(
        checks,
        "C2-IV-014",
        'evidence_input = batch_input["evidence_indexes"]' in ht2_batch
        and "isinstance(evidence_input, dict)" in ht2_batch
        and "isinstance(evidence_input, list)" in ht2_batch,
        "HT2 public plural container and registry normalization",
    )
    check(
        checks,
        "C2-IV-015",
        consistency["status"] == "CONSISTENT_WITH_INTERNAL_NORMALIZATION"
        and consistency["internal_consumer_inconsistency"] is False,
        "singular validator path is internal",
    )
    check(
        checks,
        "C2-IV-016",
        mismatch["primary_class"]
        == "PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE"
        and mismatch["field_name_only"] is False
        and mismatch["item_semantics_equivalent"] is False,
        "semantic mismatch, not plural typo",
    )
    check(
        checks,
        "C2-IV-017",
        ownership["owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
        and ownership["new_c2_boundary_alignment_owner_proven"] is False,
        "ownership fail-closed",
    )
    check(
        checks,
        "C2-IV-018",
        equivalence["status"] == "NOT_PROVEN"
        and equivalence["n_expected_result_dependencies"] == 0
        and equivalence["n_ground_truth_dependencies"] == 0,
        "equivalence not fabricated",
    )
    check(
        checks,
        "C2-IV-019",
        dispositions["n_unaccounted_source_evidence_fields"] == 0
        and dispositions["silent_field_drops"] == 0,
        "source fields accounted without transformation",
    )
    check(
        checks,
        "C2-IV-020",
        transform["status"] == "NOT_CREATED"
        and transform["alignment_stack_created"] is False
        and derivation["status"] == "NOT_CREATED",
        "no partial or fake stack",
    )
    check(
        checks,
        "C2-IV-021",
        non_evidence["n_non_evidence_semantic_fields_changed"] == 0
        and operations["requested_operations_changed_by_c2"] is False
        and operations["legacy_operation_names_reintroduced"] is False,
        "payload and operation invariance",
    )
    check(
        checks,
        "C2-IV-022",
        j01["canonical_j01_derived_ht2_request_sha256"] == REQUEST_SHA
        and j01["r2_j01_reexecuted"] is False,
        "J01 static reconstruction only",
    )
    check(
        checks,
        "C2-IV-023",
        a1["a1_authority_semantic_content_changed"] is False
        and a1["a1_mutation_stage_changed"] is False
        and a1["a1_targets_changed"] is False,
        "A1 preserved",
    )
    check(
        checks,
        "C2-IV-024",
        replay["static_contract_analysis_replay"] == "BYTE_EXACT_MATCH"
        and replay["c2_alignment_replay_status"] == "NOT_EXECUTED_NO_ALIGNMENT"
        and replay["ht2_integration_replay_status"] == "NOT_EXECUTED",
        "static replay separated from integration",
    )
    for filename in [
        "track_f_runtime_absence_report.json",
        "c1_live_runtime_absence_report.json",
        "ht2_runtime_absence_report.json",
        "r2_retry_absence_report.json",
        "f7_absence_report.json",
        "f8_absence_report.json",
        "natural_data_absence_report.json",
        "cadets_e3_absence_report.json",
        "ground_truth_absence_report.json",
        "u5_absence_report.json",
    ]:
        row = load(OUT / filename)
        check(
            checks,
            f"C2-IV-ABS-{filename}",
            row["access_or_invocation_count"] == 0 and row["status"] == "ABSENT",
            filename,
        )
    check(
        checks,
        "C2-IV-025",
        decision["success_criterion"] == "SUCCESS-B"
        and decision["vesta_pids_hi4f_c2_gate"] == GATE
        and decision["hi4f_t_r3_requestable"] is False
        and decision["hi4f_t_r3_authorized_by_this_result"] is False,
        "downstream authorization fence",
    )
    check(
        checks,
        "C2-IV-026",
        load(C1 / "f6_ht2_alignment_stack_manifest.json")["stack_id"]
        == "VESTA-TRACK-F-F6-HT2-OPERATION-ALIGNMENT-STACK-v1",
        "historical C1 stack remains distinct",
    )

    mismatches = [row for row in checks if row["status"] != "MATCH"]
    report = {
        "independent_verifier_status": "MATCH" if not mismatches else "MISMATCH",
        "issuer_module_imported": False,
        "track_f_runtime_imported": False,
        "c1_runtime_imported": False,
        "ht2_runtime_imported": False,
        "orthrus_runtime_imported": False,
        "checks": len(checks),
        "matched": len(checks) - len(mismatches),
        "mismatched": len(mismatches),
        "rows": checks,
    }
    write(OUT / "independent_verifier_report.json", report)
    decision["independent_verifier_status"] = report["independent_verifier_status"]
    write(OUT / "vesta_pids_hi4f_c2_gate_decision.json", decision)
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
