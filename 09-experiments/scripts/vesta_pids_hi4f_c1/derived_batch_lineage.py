from __future__ import annotations


def build_lineage(*, contract_id: str, contract_sha256: str, source_sha256: str, source_operations: list[str], profile_id: str, operation_lineage: list[dict], derived_operations: list[str], derived_sha256: str) -> dict:
    return {
        "alignment_contract_id": contract_id,
        "alignment_contract_sha256": contract_sha256,
        "source_f6_batch_sha256": source_sha256,
        "source_f6_requested_operations": source_operations,
        "selected_integration_profile_id": profile_id,
        "operation_lineage": operation_lineage,
        "derived_requested_operations": derived_operations,
        "derived_batch_sha256": derived_sha256,
        "semantic_payload_unchanged_except_requested_operations": True,
        "metadata_location": "EXTERNAL_INTEGRATION_PROVENANCE",
    }
