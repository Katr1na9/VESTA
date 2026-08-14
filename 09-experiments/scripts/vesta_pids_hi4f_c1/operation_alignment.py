from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .constants import ALIGNMENT_CONTRACT_ID, CANONICAL_OPERATION_ORDER, FULL_PROFILE_ID
from .derived_batch_lineage import build_lineage
from .field_accounting import accounting
from .operation_mapping import map_legacy_operations
from .operation_profile import validate_profile
from .operation_vocabulary import validate_canonical_vocabulary
from .payload_invariance import compare_non_operation_payload
from .result_types import AlignmentError


def _contract_hash(registry: dict, profile: dict, operation_contract: dict) -> str:
    return canonical_sha256({"alignment_contract_id": ALIGNMENT_CONTRACT_ID, "alignment_registry": registry, "integration_profile": profile, "ht2_operation_contract": operation_contract, "canonical_order": list(CANONICAL_OPERATION_ORDER), "permitted_mutation": "$.requested_operations"})


def align_requested_operations(original_f6_batch: dict, *, alignment_registry: dict, integration_profile: dict, ht2_operation_contract: dict) -> dict:
    if not isinstance(original_f6_batch, dict) or "requested_operations" not in original_f6_batch:
        raise AlignmentError("INVALID_SOURCE_BATCH")
    source_before = canonical_sha256(original_f6_batch)
    source_snapshot = copy.deepcopy(original_f6_batch)
    validate_canonical_vocabulary(ht2_operation_contract.get("canonical_operations", []))
    profile = validate_profile(integration_profile)
    mapped = map_legacy_operations(original_f6_batch["requested_operations"], alignment_registry)
    if not set(mapped["mapped_operations"]).issubset(set(profile["canonical_operations"])):
        raise AlignmentError("CANONICAL_OPERATION_UNAVAILABLE", "$.requested_operations")
    derived_operations = list(CANONICAL_OPERATION_ORDER)
    derived = copy.deepcopy(original_f6_batch)
    derived["requested_operations"] = derived_operations
    invariance = compare_non_operation_payload(source_snapshot, derived)
    if canonical_sha256(original_f6_batch) != source_before or original_f6_batch != source_snapshot:
        raise AlignmentError("SOURCE_F6_MUTATION")
    producer = {row["canonical_identifier"]: row for row in mapped["operation_lineage"]}
    lineage = []
    for operation in derived_operations:
        if operation in producer:
            row = copy.deepcopy(producer[operation])
            row["profile_overlap"] = True
        else:
            row = {"source_identifier": None, "canonical_identifier": operation, "ownership_class": "INTEGRATION_PROFILE_OPERATION", "mapping_rule_id": None, "profile_operation_id": f"{FULL_PROFILE_ID}:{operation}", "profile_overlap": False}
        lineage.append(row)
    derived_sha = canonical_sha256(derived)
    contract_sha = _contract_hash(alignment_registry, integration_profile, ht2_operation_contract)
    external_lineage = build_lineage(contract_id=ALIGNMENT_CONTRACT_ID, contract_sha256=contract_sha, source_sha256=source_before, source_operations=copy.deepcopy(original_f6_batch["requested_operations"]), profile_id=profile["profile_id"], operation_lineage=lineage, derived_operations=derived_operations, derived_sha256=derived_sha)
    return {
        "alignment_status": "ALIGNMENT_APPLIED",
        "source_f6_batch_sha256": source_before,
        "source_requested_operations": copy.deepcopy(original_f6_batch["requested_operations"]),
        "canonical_mapped_operations": mapped["mapped_operations"],
        "integration_profile_operations": profile["canonical_operations"],
        "derived_requested_operations": derived_operations,
        "operation_lineage": lineage,
        "derived_ht2_batch": derived,
        "payload_invariance_report": invariance,
        "derived_batch_lineage": external_lineage,
        "derived_batch_sha256": derived_sha,
        "alignment_contract_id": ALIGNMENT_CONTRACT_ID,
        "alignment_contract_sha256": contract_sha,
        "field_accounting": accounting(len(invariance["pre_hashes"]), mapped["duplicates_removed"]),
        "diagnostics": [],
        "ht2_runtime_invoked": False,
        "f7_integrated_output_sealed": False,
    }
