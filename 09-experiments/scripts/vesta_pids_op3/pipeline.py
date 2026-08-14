from __future__ import annotations

import copy
from typing import Any

from vesta_pids_hi4f_c1 import align_requested_operations
from vesta_pids_hi4f_c1.constants import (
    ALIGNMENT_REGISTRY,
    FULL_PROFILE,
    HT2_OPERATION_CONTRACT,
)
from vesta_pids_hi4f_i.focal_trigger import instantiate_focal_triggers
from vesta_pids_hi4f_i.graph_contract import validate_graph
from vesta_pids_hi4f_i.identity_lineage import build_identity_lineage
from vesta_pids_hi4f_i.selected_subgraph import build_selected_subgraph
from vesta_pids_hi4f_i.shared_input_binding import bind_shared_detector_artifacts
from vesta_pids_hi4f_i.slot_emitter import emit_raw_slots
from vesta_pids_hi4f_i.support_witness import support_witnesses_for_proposal
from vesta_pids_hi4f_i.trace_proposer import propose_dependency_traces
from vesta_pids_ht2 import compile_contract_batch
from vesta_pids_ht2.result_types import HT2ContractError
from vesta_pids_op2.canonical_json import canonical_bytes, sha256_bytes
from vesta_pids_op2.materializer import materialize_evidence_index


TRACK_O = "VESTA-ORACLE-ASSISTED"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
IMPLEMENTATION_VERSION = "vesta-pids-op3-track-o-v0.1"
OP2_STACK_DIGEST = "0341d0f34be24cb2e32987706cc56975fa9df37b985eac845ce50a4ff86a2b6f"
HT2_STACK_SHA256 = "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367"
HT1_SEMANTICS_SHA256 = "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304"

REQUIRED_INPUT_FIELDS = {
    "run_id",
    "contract_version",
    "system_id",
    "input_provenance",
    "shared_reconstruction_input",
    "evidence_graph",
    "detector_artifacts",
    "visibility_contract",
    "mechanism_configuration",
    "charter_hashes",
}
FORBIDDEN_KEY_TOKENS = (
    "expected_result",
    "evaluator_output",
    "future_output",
    "known_attack",
    "favorable_path",
    "y_true",
    "malicious",
    "benign",
)


class OP3ContractError(ValueError):
    def __init__(self, code: str, path: str = "$") -> None:
        super().__init__(f"{code}: {path}")
        self.code = code
        self.path = path


def _canonical_sha(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))


def _scan_forbidden(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            lowered = str(key).lower()
            if any(token in lowered for token in FORBIDDEN_KEY_TOKENS):
                if lowered == "evaluator_output_visible" and child is False:
                    pass
                else:
                    raise OP3ContractError("FORBIDDEN_POLICY_SOURCE", f"{path}.{key}")
            _scan_forbidden(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _scan_forbidden(child, f"{path}[{index}]")


def _validate_and_bind_fixture(raw_input: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw_input, dict):
        raise OP3ContractError("INVALID_FIXTURE_INPUT")
    missing = REQUIRED_INPUT_FIELDS - set(raw_input)
    unknown = set(raw_input) - REQUIRED_INPUT_FIELDS
    if missing:
        raise OP3ContractError("MISSING_REQUIRED_SHARED_INPUT", f"$.{sorted(missing)[0]}")
    if unknown:
        raise OP3ContractError("UNKNOWN_SHARED_INPUT_FIELD", f"$.{sorted(unknown)[0]}")
    provenance = raw_input["input_provenance"]
    if (
        provenance.get("source_type") != "SYNTHETIC"
        or provenance.get("natural_data") is not False
        or provenance.get("ground_truth") is not False
        or provenance.get("cadets_e3") is not False
        or provenance.get("u5") is not False
    ):
        raise OP3ContractError("FORBIDDEN_INPUT_PROVENANCE", "$.input_provenance")
    visibility = raw_input["visibility_contract"]
    if (
        visibility.get("ground_truth_visible") is not False
        or visibility.get("evaluator_output_visible") is not False
        or visibility.get("track_n_private_state_visible") is not False
    ):
        raise OP3ContractError("INVALID_SHARED_VISIBILITY", "$.visibility_contract")
    _scan_forbidden({key: value for key, value in raw_input.items() if key != "input_provenance"})
    validate_graph(raw_input["evidence_graph"])
    sealed = copy.deepcopy(raw_input)
    sealed["source_fixture_system_id"] = sealed.pop("system_id")
    if sealed["source_fixture_system_id"] != TRACK_F:
        raise OP3ContractError("UNREGISTERED_SOURCE_FIXTURE_SYSTEM", "$.system_id")
    sealed["system_id"] = TRACK_O
    for name in ("nodes", "edges", "events"):
        sealed["evidence_graph"][name] = sorted(
            sealed["evidence_graph"][name], key=lambda row: str(row["identity"])
        )
    sealed["evidence_graph"]["identity_alias_map"] = dict(
        sorted(sealed["evidence_graph"]["identity_alias_map"].items())
    )
    for name in ("anomaly_scores", "frozen_seeds", "frozen_POIs"):
        sealed["detector_artifacts"][name] = sorted(
            sealed["detector_artifacts"][name],
            key=lambda row: (
                str(row.get("identity", "")),
                str(row.get("source_artifact_id", "")),
            ),
        )
    return sealed


def _authority(profile: str) -> dict[str, Any]:
    if profile == "UNKNOWN":
        return {}
    cardinality = "MULTI_ALLOWED" if profile == "MULTI_CAUSAL_ROUTE" else "EXACTLY_ONE"
    material = {
        "profile": profile,
        "question_type": "CAUSAL_ROUTE",
        "cardinality_statement": cardinality,
        "source": "FROZEN_SYNTHETIC_SEMANTIC_MANIFEST",
    }
    return {
        "CAUSAL_ROUTE": {
            "authority_reference": f"VESTA-OP3:{profile}",
            "authority_hash": _canonical_sha(material),
            "authority_type": "FROZEN_SCENARIO_CHARTER",
            "scope_of_authority": "SYNTHETIC_FIXTURE_ONLY",
            "cardinality_statement": cardinality,
            "result_blind": True,
            "ground_truth_independent": True,
        }
    }


def _emit_track_o_hypotheses(
    raw_slots: list[dict[str, Any]],
    trace_proposals: list[dict[str, Any]],
    selected_subgraph: dict[str, Any],
    *,
    alias_map: dict[str, Any],
    visibility_contract_id: str,
) -> dict[str, Any]:
    by_trigger: dict[str, list[dict[str, Any]]] = {}
    for proposal in trace_proposals:
        by_trigger.setdefault(proposal["trigger_id"], []).append(proposal)
    hypotheses: list[dict[str, Any]] = []
    non_emission: list[dict[str, Any]] = []
    for slot in raw_slots:
        trigger_id = slot["focal_object"]["trigger_id"]
        proposals = by_trigger.get(trigger_id, [])
        if not proposals:
            non_emission.append(
                {
                    "investigation_slot_id": slot["investigation_slot_id"],
                    "status": "NOT_EMITTED_NO_MINIMUM_WITNESS",
                    "reason": "NO_REGISTERED_TRACE_WITH_SUPPORT_WITNESS",
                }
            )
            continue
        for proposal in proposals:
            witnesses = support_witnesses_for_proposal(proposal)
            if not witnesses:
                non_emission.append(
                    {
                        "investigation_slot_id": slot["investigation_slot_id"],
                        "status": "NOT_EMITTED_NO_MINIMUM_WITNESS",
                        "reason": "EMPTY_SUPPORT_WITNESS_SET",
                    }
                )
                continue
            partial = proposal["state"] == "PARTIAL_TRACE_PROPOSAL_EMITTED"
            status = (
                "RAW_PARTIAL_CANDIDATE_EMITTED"
                if partial
                else "RAW_CANDIDATE_EMITTED"
            )
            missing = ["impact_claims"] if partial else []
            answer_signature = {
                "question_specific_semantic_answer": proposal["terminal_identity"]
            }
            hypothesis = {
                "hypothesis_id": "",
                "investigation_slot_id": slot["investigation_slot_id"],
                "question_type": slot["question_type"],
                "generator_system_id": TRACK_O,
                "generator_version": IMPLEMENTATION_VERSION,
                "evidence_graph_id": slot["evidence_graph_id"],
                "selected_subgraph_ref": selected_subgraph["selected_subgraph_id"],
                "focal_claim": {
                    "focal_object": slot["focal_object"],
                    "question_type": slot["question_type"],
                },
                "answer_signature": answer_signature,
                "answer_signature_source_fields": [
                    "ordered_trace_steps[-1].target_identity"
                ],
                "trace_scope": {
                    "scope_id": slot["scope_id"],
                    "time_scope": slot["time_scope"],
                    "boundary_scope": slot["boundary_scope"],
                },
                "entry_claims": [
                    {"identity": proposal["source_identity"], "basis": "TRACE_ENDPOINT"}
                ],
                "ordered_trace_steps": proposal["ordered_trace_steps"],
                "impact_claims": (
                    []
                    if partial
                    else [
                        {
                            "identity": proposal["terminal_identity"],
                            "basis": "TRACE_ENDPOINT",
                        }
                    ]
                ),
                "support_witnesses": witnesses,
                "assumptions": [],
                "visibility_provenance": {
                    "visibility_contract_id": visibility_contract_id,
                    "ground_truth_visible": False,
                    "evaluator_output_visible": False,
                    "track_n_private_state_visible": False,
                    "op1_gt_items_consumed": [],
                },
                "identity_lineage": build_identity_lineage(proposal, alias_map),
                "explicit_missing_fields": missing,
                "completeness_checklist": {
                    "track_o_does_not_decide_ht1_completeness": True,
                    "explicit_missing_fields": missing,
                },
                "canonical_answer_signature": _canonical_sha(answer_signature),
                "canonical_slot_key": slot["slot_key"],
                "completeness_status": "NOT_EVALUATED_BY_TRACK_O",
                "status": status,
                "raw_emission_status": status,
                "trace_continuity_valid": True,
                "track_n_private_state_imported": False,
            }
            semantic = {
                key: value
                for key, value in hypothesis.items()
                if key not in {"hypothesis_id", "canonical_hypothesis_hash"}
            }
            digest = _canonical_sha(semantic)
            hypothesis["hypothesis_id"] = f"track-o-hypothesis-{digest[:16]}"
            hypothesis["canonical_hypothesis_hash"] = _canonical_sha(
                {
                    key: value
                    for key, value in hypothesis.items()
                    if key != "canonical_hypothesis_hash"
                }
            )
            hypotheses.append(hypothesis)
    hypotheses.sort(
        key=lambda row: (row["canonical_slot_key"], row["canonical_hypothesis_hash"])
    )
    non_emission.sort(
        key=lambda row: (
            row["investigation_slot_id"],
            row["status"],
            row["reason"],
        )
    )
    return {"raw_hypotheses": hypotheses, "non_emission_records": non_emission}


def _prepare_track_o_batch(
    sealed: dict[str, Any],
    raw_slots: list[dict[str, Any]],
    raw_hypotheses: list[dict[str, Any]],
    evidence_index: dict[str, Any],
    *,
    question_registry: dict[str, Any],
    authority_registry: dict[str, Any],
) -> dict[str, Any]:
    seed = {
        "raw_slots": raw_slots,
        "raw_hypotheses": raw_hypotheses,
        "evidence_index": evidence_index,
    }
    return {
        "batch_id": f"track-o-ht2-batch-{_canonical_sha(seed)[:16]}",
        "contract_version": "vesta-pids-op3-track-o-to-ht2-v0.1",
        "ht1_semantics_manifest_hash": HT1_SEMANTICS_SHA256,
        "question_registry": question_registry,
        "authority_registry": authority_registry,
        "visibility_contract": sealed["visibility_contract"],
        "evidence_indexes": {evidence_index["evidence_graph_id"]: evidence_index},
        "raw_slots": sorted(
            raw_slots, key=lambda row: (row["slot_key"], row["investigation_slot_id"])
        ),
        "raw_hypotheses": sorted(
            raw_hypotheses,
            key=lambda row: (
                row["canonical_slot_key"],
                row["canonical_hypothesis_hash"],
            ),
        ),
        "requested_operations": [
            "COMPILE_INVESTIGATION_SLOTS",
            "COMPILE_TRACE_HYPOTHESES",
        ],
        "input_provenance": {
            "generator_system_id": TRACK_O,
            "generator_version": IMPLEMENTATION_VERSION,
            "synthetic_or_contract_only": True,
            "natural_data": False,
            "op2_materializer_stack_digest": OP2_STACK_DIGEST,
            "op1_gt_items_consumed": [],
            "fields_from_op1_gt_items_in_evidence_index": 0,
            "ht2_stack_manifest_hash": HT2_STACK_SHA256,
        },
    }


def run_track_o_fixture(
    raw_input: dict[str, Any],
    *,
    authority_profile: str,
    question_registry: dict[str, Any],
    ht1_semantics_manifest: dict[str, Any],
) -> dict[str, Any]:
    raw_before = copy.deepcopy(raw_input)
    sealed = _validate_and_bind_fixture(raw_input)
    source_for_materializer = copy.deepcopy(raw_input)
    evidence_index = materialize_evidence_index(source_for_materializer)
    binding = bind_shared_detector_artifacts(sealed["detector_artifacts"])
    triggers = instantiate_focal_triggers(
        {"status": "INPUT_VALIDATED", "sealed_input": sealed},
        trigger_rules={"allowed_trigger_types": ["FROZEN_SEED_OR_POI"]},
    )
    runtime_question_registry = copy.deepcopy(question_registry)
    runtime_question_registry.setdefault(
        "question_types",
        [row["question_type"] for row in runtime_question_registry.get("entries", [])],
    )
    runtime_question_registry["evidence_graph_id"] = sealed["evidence_graph"][
        "evidence_graph_id"
    ]
    authority_registry = _authority(authority_profile)
    slot_result = emit_raw_slots(
        triggers,
        question_mapping_registry=runtime_question_registry,
        authority_registry=authority_registry,
        visibility_contract=sealed["visibility_contract"],
    )
    trace_result = propose_dependency_traces(
        triggers,
        evidence_index=sealed["evidence_graph"],
        traversal_contract=sealed["mechanism_configuration"],
        mechanism_config=sealed["mechanism_configuration"],
    )
    selected = build_selected_subgraph(
        trace_result["trace_proposals"],
        evidence_index=sealed["evidence_graph"],
        selected_subgraph_contract={"boundary_exclusions": []},
    )
    hypothesis_result = _emit_track_o_hypotheses(
        slot_result["raw_slots"],
        trace_result["trace_proposals"],
        selected,
        alias_map=sealed["evidence_graph"]["identity_alias_map"],
        visibility_contract_id=sealed["visibility_contract"]["visibility_contract_id"],
    )
    original_batch = _prepare_track_o_batch(
        sealed,
        slot_result["raw_slots"],
        hypothesis_result["raw_hypotheses"],
        evidence_index,
        question_registry=runtime_question_registry,
        authority_registry=authority_registry,
    )
    original_before = copy.deepcopy(original_batch)
    c1 = align_requested_operations(
        original_batch,
        alignment_registry=ALIGNMENT_REGISTRY,
        integration_profile=FULL_PROFILE,
        ht2_operation_contract=HT2_OPERATION_CONTRACT,
    )
    if original_batch != original_before:
        raise OP3ContractError("C1_SOURCE_BATCH_MUTATED", "$.track_o_batch")
    canonical_request = c1["derived_ht2_batch"]
    request_before = copy.deepcopy(canonical_request)
    try:
        output = compile_contract_batch(
            canonical_request, ht1_semantics_manifest=ht1_semantics_manifest
        )
        ht2 = {
            "invocation_status": "ACCEPT",
            "error_code": None,
            "field_path": None,
            "output": output,
        }
    except HT2ContractError as exc:
        ht2 = {
            "invocation_status": "REJECT",
            "error_code": exc.diagnostic_code,
            "field_path": exc.field_path,
            "diagnostic": str(exc),
            "output": None,
        }
    if canonical_request != request_before:
        raise OP3ContractError("HT2_INPUT_MUTATED", "$.canonical_request")
    if raw_input != raw_before:
        raise OP3ContractError("SOURCE_FIXTURE_MUTATED", "$")
    stage_outputs = {
        "O0_VALIDATED_SHARED_INPUT": sealed,
        "O1_SHARED_BINDING": binding,
        "O2_FOCAL_TRIGGERS": triggers,
        "O3_RAW_SLOTS": slot_result["raw_slots"],
        "O4_TRACE_PROPOSALS": trace_result["trace_proposals"],
        "O5_SELECTED_SUBGRAPH": selected,
        "O6_RAW_HYPOTHESES": hypothesis_result["raw_hypotheses"],
        "O7_OP2_EVIDENCE_INDEX": evidence_index,
        "O8_C1_CANONICAL_REQUEST": canonical_request,
        "O9_HT2_OUTPUT": ht2,
    }
    return {
        "run_id": raw_input["run_id"],
        "system_id": TRACK_O,
        "source_fixture_system_id": raw_input["system_id"],
        "authority_profile": authority_profile,
        "stage_hashes": {
            stage: _canonical_sha(value) for stage, value in stage_outputs.items()
        },
        "op2_materializer": {
            "stack_digest": OP2_STACK_DIGEST,
            "fields_from_op1_gt_items": 0,
            "evidence_index_sha256": _canonical_sha(evidence_index),
        },
        "c1_alignment": {
            "status": c1["alignment_status"],
            "source_sha256": c1["source_f6_batch_sha256"],
            "derived_sha256": c1["derived_batch_sha256"],
            "payload_invariance_status": c1["payload_invariance_report"]["status"],
        },
        "ht2": ht2,
        "raw_slot_count": len(slot_result["raw_slots"]),
        "raw_hypothesis_count": len(hypothesis_result["raw_hypotheses"]),
        "op1_gt_items_consumed": [],
        "gt_privilege_effect": "NOT_OBSERVED",
        "canonical_request_sha256": _canonical_sha(canonical_request),
        "canonical_output_sha256": _canonical_sha(ht2),
        "stage_outputs": stage_outputs,
    }
