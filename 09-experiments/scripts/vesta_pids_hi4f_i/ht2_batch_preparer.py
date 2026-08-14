from __future__ import annotations

from .canonical_json import canonical_sha256
from .constants import HT2_STACK_MANIFEST_SHA256, HT2_TOP_LEVEL_FIELDS, IMPLEMENTATION_VERSION, SYSTEM_ID
from .error_codes import ContractError


SLOT_REQUIRED = {
    "investigation_slot_id", "question_type", "scope_id", "evidence_graph_id", "focal_object", "time_scope", "boundary_scope", "answer_role", "required_answer_signature_fields", "answer_cardinality", "cardinality_basis", "visibility_contract_id", "canonicalization_version", "slot_key"
}
HYPOTHESIS_REQUIRED = {
    "hypothesis_id", "investigation_slot_id", "question_type", "generator_system_id", "generator_version", "evidence_graph_id", "selected_subgraph_ref", "focal_claim", "answer_signature", "trace_scope", "entry_claims", "ordered_trace_steps", "impact_claims", "support_witnesses", "assumptions", "visibility_provenance", "identity_lineage", "completeness_checklist", "canonical_answer_signature", "canonical_hypothesis_hash", "canonical_slot_key", "completeness_status", "status", "trace_continuity_valid", "track_n_private_state_imported"
}


def prepare_ht2_batch_input(raw_slots: list[dict], raw_hypotheses: list[dict], evidence_indexes: list[dict], *, ht2_raw_input_contract: dict, ht2_field_mapping_registry: dict, ht2_stack_manifest_hash: str) -> dict:
    if ht2_stack_manifest_hash != HT2_STACK_MANIFEST_SHA256:
        raise ContractError("HT2_STACK_MANIFEST_MISMATCH")
    top_required = tuple(ht2_raw_input_contract.get("required_top_level_fields", HT2_TOP_LEVEL_FIELDS))
    if set(top_required) != set(HT2_TOP_LEVEL_FIELDS):
        raise ContractError("HT2_RAW_INPUT_CONTRACT_MISMATCH")
    for index, slot in enumerate(raw_slots):
        missing = SLOT_REQUIRED - set(slot)
        if missing:
            raise ContractError("SILENT_DEFAULT_FORBIDDEN", f"$.raw_slots[{index}]", ",".join(sorted(missing)))
    for index, hypothesis in enumerate(raw_hypotheses):
        missing = HYPOTHESIS_REQUIRED - set(hypothesis)
        if missing:
            raise ContractError("SILENT_DEFAULT_FORBIDDEN", f"$.raw_hypotheses[{index}]", ",".join(sorted(missing)))
    batch_seed = {"raw_slots": raw_slots, "raw_hypotheses": raw_hypotheses, "evidence_indexes": evidence_indexes}
    batch = {
        "batch_id": f"track-f-ht2-batch-{canonical_sha256(batch_seed)[:16]}",
        "contract_version": "vesta-pids-hi4f-to-ht2-v0.1",
        "ht1_semantics_manifest_hash": ht2_raw_input_contract["ht1_semantics_manifest_hash"],
        "question_registry": ht2_raw_input_contract["question_registry"],
        "authority_registry": ht2_raw_input_contract["authority_registry"],
        "visibility_contract": ht2_raw_input_contract["visibility_contract"],
        "evidence_indexes": sorted(evidence_indexes, key=lambda row: (row.get("evidence_graph_id", ""), row.get("manifest_hash", ""))),
        "raw_slots": sorted(raw_slots, key=lambda row: (row["slot_key"], row["investigation_slot_id"])),
        "raw_hypotheses": sorted(raw_hypotheses, key=lambda row: (row["canonical_slot_key"], row["canonical_hypothesis_hash"])),
        "requested_operations": ["COMPILE_INVESTIGATION_SLOTS", "COMPILE_TRACE_HYPOTHESES"],
        "input_provenance": {
            "generator_system_id": SYSTEM_ID,
            "generator_version": IMPLEMENTATION_VERSION,
            "mechanism_charter_hash": ht2_raw_input_contract["mechanism_charter_hash"],
            "synthetic_or_contract_only": True,
            "natural_data": False,
            "ht2_stack_manifest_hash": ht2_stack_manifest_hash,
            "field_mapping_registry_rows_observed": len(ht2_field_mapping_registry.get("rows", [])),
        },
    }
    if set(batch) != set(HT2_TOP_LEVEL_FIELDS):
        raise ContractError("HT2_BATCH_TOP_LEVEL_MISMATCH")
    required_count = len(HT2_TOP_LEVEL_FIELDS) + len(SLOT_REQUIRED) + 1 + len(HYPOTHESIS_REQUIRED)
    if required_count != 51:
        raise ContractError("HT2_REGISTERED_FIELD_COUNT_MISMATCH", detail=str(required_count))
    return batch

