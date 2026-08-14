from __future__ import annotations

from typing import Any

from .canonical_json import sha256_value
from .competition_set_builder import build_natural_competition_sets
from .constants import BATCH_REQUIRED_FIELDS, HT2_IMPLEMENTATION_VERSION, REQUESTED_OPERATIONS
from .field_accounting import account_fields, merge_accounting
from .hypothesis_compiler import compile_trace_hypothesis
from .question_registry import compile_question_registry
from .relation_classifier import classify_hypothesis_pair
from .result_types import HT2ContractError
from .slot_compiler import compile_investigation_slot


def _manifest_hashes(manifest: dict[str, Any]) -> set[str]:
    values = {sha256_value(manifest)}
    for field in ("_file_sha256", "manifest_sha256", "sha256"):
        if manifest.get(field):
            values.add(str(manifest[field]))
    return values


def compile_contract_batch(
    batch_input: dict,
    *,
    ht1_semantics_manifest: dict,
) -> dict:
    if not isinstance(batch_input, dict):
        raise HT2ContractError("INVALID_BATCH_INPUT", "$")
    unknown = set(batch_input) - BATCH_REQUIRED_FIELDS
    missing = BATCH_REQUIRED_FIELDS - set(batch_input)
    if unknown:
        raise HT2ContractError("REJECT_UNKNOWN_INPUT_FIELD", f"$.{sorted(unknown)[0]}")
    if missing:
        raise HT2ContractError("MISSING_BATCH_FIELD", f"$.{sorted(missing)[0]}")
    provenance = batch_input["input_provenance"]
    if not isinstance(provenance, dict) or provenance.get("synthetic_or_contract_only") is not True or provenance.get("natural_data") is not False:
        raise HT2ContractError("NATURAL_DATA_PROVENANCE_FORBIDDEN", "$.input_provenance")
    operations = batch_input["requested_operations"]
    if not isinstance(operations, list) or set(operations) != REQUESTED_OPERATIONS or len(operations) != len(REQUESTED_OPERATIONS):
        raise HT2ContractError("INVALID_REQUESTED_OPERATIONS", "$.requested_operations")
    if batch_input["ht1_semantics_manifest_hash"] not in _manifest_hashes(ht1_semantics_manifest):
        raise HT2ContractError("ENTRY_PIN_MISMATCH", "$.ht1_semantics_manifest_hash")
    compile_question_registry(batch_input["question_registry"])

    top_accounting = account_fields(batch_input, allowed=BATCH_REQUIRED_FIELDS)
    compiled_slots: list[dict[str, Any]] = []
    slot_registry: dict[str, dict[str, Any]] = {}
    for raw_slot in batch_input["raw_slots"]:
        compiled = compile_investigation_slot(
            raw_slot,
            question_registry=batch_input["question_registry"],
            visibility_contract=batch_input["visibility_contract"],
            authority_registry=batch_input["authority_registry"],
        )
        compiled_slots.append(compiled)
        for key in (compiled.get("investigation_slot_id"), compiled.get("slot_key")):
            if key:
                slot_registry[str(key)] = compiled

    evidence_registry: dict[str, dict[str, Any]] = {}
    evidence_input = batch_input["evidence_indexes"]
    if isinstance(evidence_input, dict):
        if "evidence_graph_id" in evidence_input:
            evidence_registry[str(evidence_input["evidence_graph_id"])] = evidence_input
        else:
            evidence_registry = {str(key): value for key, value in evidence_input.items()}
    elif isinstance(evidence_input, list):
        evidence_registry = {str(value.get("evidence_graph_id")): value for value in evidence_input}
    else:
        raise HT2ContractError("INVALID_EVIDENCE_INDEX", "$.evidence_indexes")

    compiled_hypotheses: list[dict[str, Any]] = []
    for raw_hypothesis in batch_input["raw_hypotheses"]:
        slot = slot_registry.get(str(raw_hypothesis.get("investigation_slot_id")))
        if slot is None:
            raise HT2ContractError("MISSING_INVESTIGATION_SLOT", "$.raw_hypotheses[*].investigation_slot_id")
        evidence_index = evidence_registry.get(str(raw_hypothesis.get("evidence_graph_id")))
        if evidence_index is None:
            raise HT2ContractError("INVALID_EVIDENCE_INDEX", "$.raw_hypotheses[*].evidence_graph_id")
        compiled_hypotheses.append(
            compile_trace_hypothesis(
                raw_hypothesis,
                compiled_slot=slot,
                evidence_index=evidence_index,
                question_registry=batch_input["question_registry"],
                visibility_contract=batch_input["visibility_contract"],
            )
        )

    pairwise_relations: list[dict[str, Any]] = []
    for index, left in enumerate(compiled_hypotheses):
        for right in compiled_hypotheses[index + 1 :]:
            pairwise_relations.append(classify_hypothesis_pair(left, right, compiled_slot_registry=slot_registry))
    pairwise_relations.sort(key=lambda relation: relation["ordered_canonical_hypothesis_hashes"])
    competition_result = build_natural_competition_sets(compiled_hypotheses, pairwise_relations, compiled_slot_registry=slot_registry)

    accounting = merge_accounting(
        [top_accounting]
        + [slot["field_accounting"] for slot in compiled_slots]
        + [hypothesis["field_accounting"] for hypothesis in compiled_hypotheses]
    )
    diagnostics = sorted(
        [item for slot in compiled_slots for item in slot["diagnostics"]]
        + [item for hypothesis in compiled_hypotheses for item in hypothesis["diagnostics"]],
        key=lambda item: (item["object_id"], item["severity"], item["diagnostic_code"], item["canonical_field_path"]),
    )
    semantic_output = {
        "batch_id": batch_input["batch_id"],
        "contract_version": batch_input["contract_version"],
        "ht1_semantics_manifest_hash": batch_input["ht1_semantics_manifest_hash"],
        "ht2_implementation_version": HT2_IMPLEMENTATION_VERSION,
        "compiled_slots": compiled_slots,
        "compiled_hypotheses": compiled_hypotheses,
        "pairwise_relations": pairwise_relations,
        "competition_sets": competition_result["competition_sets"],
        "field_accounting": accounting,
        "diagnostics": diagnostics,
        "operation_summary": {
            "compiled_slots": len(compiled_slots),
            "compiled_hypotheses": len(compiled_hypotheses),
            "classified_pairs": len(pairwise_relations),
            "formed_synthetic_or_contract_competition_sets": len(competition_result["formed_sets"]),
            "natural_competition_sets_formed": 0,
        },
        "input_manifest_hash": sha256_value(batch_input),
    }
    semantic_output["output_manifest_hash"] = sha256_value(semantic_output)
    semantic_output["canonical_output_sha256"] = sha256_value(semantic_output)
    return semantic_output
