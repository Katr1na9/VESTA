from __future__ import annotations

from .canonical_json import canonical_sha256
from .constants import C1_STACK_ID, C1_STACK_SHA256, HT2_STACK_ID, HT2_STACK_SHA256, TRACK_F_STACK_ID, TRACK_F_STACK_SHA256


def build_fixture_f7(execution: dict) -> dict:
    passed = execution.get("expected_vs_actual", {}).get("status") == "MATCH" and execution.get("lineage", {}).get("status") == "COMPLETE" and execution.get("no_backflow", {}).get("status") == "PASS"
    ht2 = execution.get("ht2_execution", {})
    output = ht2.get("output") or {}
    special = execution.get("special_action_execution") or {}
    record = {
        "fixture_id": execution.get("fixture_id"),
        "execution_variant_id": execution.get("execution_variant_id"),
        "fixture_input_sha256": execution.get("fixture_input_sha256"),
        "track_f_stack_id": TRACK_F_STACK_ID,
        "track_f_stack_manifest_sha256": TRACK_F_STACK_SHA256,
        "track_f_stage_hashes": execution.get("track_f_execution", {}).get("r2_stage_hashes", {}),
        "original_f6_batch_sha256": execution.get("original_f6_batch_sha256"),
        "c1_stack_id": C1_STACK_ID,
        "c1_stack_manifest_sha256": C1_STACK_SHA256,
        "derived_canonical_ht2_request_sha256": execution.get("derived_canonical_ht2_request_sha256"),
        "special_action_contract_sha256": execution.get("special_action_contract_sha256"),
        "special_mutant_sha256": special.get("mutant_sha256"),
        "ht2_stack_id": HT2_STACK_ID,
        "ht2_stack_manifest_sha256": HT2_STACK_SHA256,
        "ht2_invocation_status": ht2.get("invocation_status"),
        "ht2_output_sha256": canonical_sha256(output) if output else None,
        "ht2_rejection_record_sha256": canonical_sha256(ht2) if ht2.get("invocation_status") == "REJECTED" else None,
        "compiled_slot_hashes": [row.get("compiled_slot_sha256") for row in output.get("compiled_slots", [])],
        "compiled_hypothesis_hashes": [row.get("compiled_hypothesis_sha256") for row in output.get("compiled_hypotheses", [])],
        "pairwise_relation_hashes": [row.get("pairwise_relation_sha256") for row in output.get("pairwise_relations", [])],
        "competition_set_hashes": [row.get("competition_set_sha256") for row in output.get("competition_sets", [])],
        "lineage_status": execution.get("lineage", {}).get("status"),
        "no_backflow_status": execution.get("no_backflow", {}).get("status"),
        "expected_semantics_reference": execution.get("expected_reference"),
        "expected_vs_actual_status": execution.get("expected_vs_actual", {}).get("status"),
        "fixture_pass": passed,
    }
    record["f7_record_sha256"] = canonical_sha256(record)
    return record
