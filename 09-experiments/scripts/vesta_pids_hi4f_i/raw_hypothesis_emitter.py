from __future__ import annotations

from .canonical_json import canonical_sha256
from .constants import IMPLEMENTATION_VERSION, SYSTEM_ID
from .identity_lineage import build_identity_lineage
from .support_witness import support_witnesses_for_proposal


def emit_raw_hypotheses(raw_slots: list[dict], trace_proposals: list[dict], selected_subgraph: dict, *, support_witness_contract: dict, identity_lineage_contract: dict, candidate_policy: dict) -> dict:
    del support_witness_contract, identity_lineage_contract
    by_trigger: dict[str, list[dict]] = {}
    for proposal in trace_proposals:
        by_trigger.setdefault(proposal["trigger_id"], []).append(proposal)
    hypotheses = []
    non_emission = []
    alias_map = candidate_policy.get("explicit_alias_map", {})
    for slot in raw_slots:
        trigger_id = slot["focal_object"]["trigger_id"]
        proposals = by_trigger.get(trigger_id, [])
        if not proposals:
            non_emission.append({"investigation_slot_id": slot["investigation_slot_id"], "status": "NOT_EMITTED_NO_MINIMUM_WITNESS", "reason": "NO_REGISTERED_TRACE_WITH_SUPPORT_WITNESS"})
            continue
        for proposal in proposals:
            witnesses = support_witnesses_for_proposal(proposal)
            if not witnesses:
                non_emission.append({"investigation_slot_id": slot["investigation_slot_id"], "status": "NOT_EMITTED_NO_MINIMUM_WITNESS", "reason": "EMPTY_SUPPORT_WITNESS_SET"})
                continue
            partial = proposal["state"] == "PARTIAL_TRACE_PROPOSAL_EMITTED"
            status = "RAW_PARTIAL_CANDIDATE_EMITTED" if partial else "RAW_CANDIDATE_EMITTED"
            missing = ["impact_claims"] if partial else []
            answer_signature = {"question_specific_semantic_answer": proposal["terminal_identity"]}
            hypothesis = {
                "hypothesis_id": "",
                "investigation_slot_id": slot["investigation_slot_id"],
                "question_type": slot["question_type"],
                "generator_system_id": SYSTEM_ID,
                "generator_version": IMPLEMENTATION_VERSION,
                "evidence_graph_id": slot["evidence_graph_id"],
                "selected_subgraph_ref": selected_subgraph["selected_subgraph_id"],
                "focal_claim": {"focal_object": slot["focal_object"], "question_type": slot["question_type"]},
                "answer_signature": answer_signature,
                "answer_signature_source_fields": ["ordered_trace_steps[-1].target_identity"],
                "trace_scope": {"scope_id": slot["scope_id"], "time_scope": slot["time_scope"], "boundary_scope": slot["boundary_scope"]},
                "entry_claims": [{"identity": proposal["source_identity"], "basis": "TRACE_ENDPOINT"}],
                "ordered_trace_steps": proposal["ordered_trace_steps"],
                "impact_claims": [] if partial else [{"identity": proposal["terminal_identity"], "basis": "TRACE_ENDPOINT"}],
                "support_witnesses": witnesses,
                "assumptions": [],
                "visibility_provenance": {"ground_truth_visible": False, "evaluator_output_visible": False, "track_n_private_state_visible": False},
                "identity_lineage": build_identity_lineage(proposal, alias_map),
                "explicit_missing_fields": missing,
                "completeness_checklist": {"track_f_does_not_decide_ht1_completeness": True, "explicit_missing_fields": missing},
                "canonical_answer_signature": canonical_sha256(answer_signature),
                "canonical_slot_key": slot["slot_key"],
                "completeness_status": "NOT_EVALUATED_BY_TRACK_F",
                "status": status,
                "raw_emission_status": status,
                "trace_continuity_valid": True,
                "track_n_private_state_imported": False,
            }
            semantic = {k: v for k, v in hypothesis.items() if k not in {"hypothesis_id", "canonical_hypothesis_hash"}}
            digest = canonical_sha256(semantic)
            hypothesis["hypothesis_id"] = f"hypothesis-{digest[:16]}"
            hypothesis["canonical_hypothesis_hash"] = canonical_sha256({k: v for k, v in hypothesis.items() if k != "canonical_hypothesis_hash"})
            hypotheses.append(hypothesis)
    hypotheses.sort(key=lambda row: (row["canonical_slot_key"], row["canonical_hypothesis_hash"]))
    non_emission.sort(key=lambda row: (row["investigation_slot_id"], row["status"], row["reason"]))
    return {"raw_hypotheses": hypotheses, "non_emission_records": non_emission, "cost_counters": {"raw_hypotheses_emitted": len(hypotheses), "raw_hypotheses_not_emitted": len(non_emission), "support_witness_lookups": sum(len(row["support_witnesses"]) for row in hypotheses)}}

