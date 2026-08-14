from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
HT1 = ROOT / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
sys.path.insert(0, str(ROOT / "09-experiments/scripts"))
import vesta_pids_ht2 as old
import vesta_pids_ht2e as new
from vesta_pids_ht2.slot_compiler import validate_cardinality_authority as old_card
from vesta_pids_ht2e.slot_compiler import validate_cardinality_authority as new_card
from vesta_pids_qr1_entrypoint import QR1IdentityError, compile_exact_qr1_slot


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def authority() -> dict[str, Any]:
    return {
        "authority_type": "FROZEN_SCENARIO_CHARTER",
        "authority_reference": "qr1-verifier://at-most-one",
        "authority_hash": hashlib.sha256(b"qr1-verifier-at-most-one").hexdigest(),
        "scope_of_authority": "QR1_INDEPENDENT_SYNTHETIC_ONLY",
        "cardinality_statement": "at most one primary explanation",
        "result_blind": True,
        "ground_truth_independent": True,
    }


def slot(qtype: str) -> dict[str, Any]:
    row = {
        "investigation_slot_id": "verifier-slot", "question_type": qtype,
        "scope_id": "QR1_VERIFIER", "evidence_graph_id": "verifier-graph",
        "focal_object": {"focal_object_type": "ENTITY", "focal_object_id": "focal-verifier"},
        "time_scope": {"start_timestamp": 1, "end_timestamp": 3, "timezone_or_clock_basis": "SYNTHETIC"},
        "boundary_scope": {"host_boundary": "host-v", "process_boundary": "declared", "dataset_partition": "SYNTHETIC_ONLY", "provenance_window_id": "verifier-window"},
        "answer_role": "PRIMARY_EXPLANATION",
        "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "answer_cardinality": "AT_MOST_ONE", "cardinality_basis": authority(),
        "visibility_contract_id": "QR1_VERIFIER_GT_BLIND_v0.1",
        "canonicalization_version": "ht1.slot.v0.1",
    }
    if qtype == "OTHER_DECLARED":
        row["question_extension"] = {"extension_id": "verifier-other", "schema_hash": hashlib.sha256(b"other").hexdigest(), "required_fields": ["question_specific_semantic_answer"]}
    return row


def index() -> dict[str, Any]:
    return {
        "evidence_graph_id": "verifier-graph", "node_ids": ["a", "b", "middle", "focal-verifier"],
        "edge_ids": ["edge-a", "edge-b"], "event_ids": ["event-a", "event-b"],
        "identity_alias_map": {}, "timestamp_records": {"edge-a": 1, "edge-b": 1, "event-a": 2, "event-b": 2},
        "edge_event_types": {"edge-a": "SYNTHETIC_ENTRY", "edge-b": "SYNTHETIC_ENTRY", "event-a": "SYNTHETIC_IMPACT", "event-b": "SYNTHETIC_IMPACT"},
        "host_process_file_identity_records": {}, "visibility_contract_id": "QR1_VERIFIER_GT_BLIND_v0.1",
        "manifest_hash": hashlib.sha256(b"verifier-graph").hexdigest(), "synthetic_or_contract_only": True,
    }


def hypothesis(qtype: str, answer: str) -> dict[str, Any]:
    row = {
        "hypothesis_id": f"verifier-{answer}", "investigation_slot_id": "verifier-slot",
        "question_type": qtype, "generator_system_id": "QR1-INDEPENDENT-VERIFIER",
        "generator_version": "v0.1", "evidence_graph_id": "verifier-graph",
        "selected_subgraph_ref": f"synthetic://{answer}",
        "focal_claim": {"focal_object_type": "ENTITY", "focal_object_id": "focal-verifier", "claim_role": "EXPLAINS"},
        "answer_signature": {"question_specific_semantic_answer": answer},
        "trace_scope": {"start_timestamp": 1, "end_timestamp": 3, "host_boundary": "host-v", "process_boundary": "declared", "provenance_boundary": "synthetic"},
        "entry_claims": [{"role": "ENTRY", "identity": answer}],
        "ordered_trace_steps": [
            {"step_index": 0, "step_role": "ENTRY", "subject_id": answer, "event_or_edge_id": f"edge-{answer}", "object_id": "middle", "timestamp_or_interval": 1, "edge_or_event_type": "SYNTHETIC_ENTRY", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"},
            {"step_index": 1, "step_role": "IMPACT", "subject_id": "middle", "event_or_edge_id": f"event-{answer}", "object_id": "focal-verifier", "timestamp_or_interval": 2, "edge_or_event_type": "SYNTHETIC_IMPACT", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"},
        ],
        "impact_claims": [{"role": "IMPACT", "identity": "focal-verifier"}],
        "support_witnesses": [{"witness_id": f"witness-{answer}", "evidence_graph_id": "verifier-graph", "ground_truth": False}],
        "assumptions": [],
        "visibility_provenance": {"reconstruction_input_manifest_hash": hashlib.sha256(b"verifier-input").hexdigest(), "visibility_contract_id": "QR1_VERIFIER_GT_BLIND_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False},
        "identity_lineage": {"node_ids": [answer, "middle", "focal-verifier"], "edge_ids": [f"edge-{answer}"], "event_ids": [f"event-{answer}"], "source_identity_mapping": "verifier-direct", "recomputable": True},
        "completeness_checklist": {"all_required_fields": True, "continuity": True, "lineage": True, "visibility": True},
        "track_n_private_state_imported": False,
    }
    if qtype == "OTHER_DECLARED":
        row["question_extension"] = {"extension_id": "verifier-other", "schema_hash": hashlib.sha256(b"other").hexdigest(), "required_fields": ["question_specific_semantic_answer"]}
    return row


def main() -> None:
    checks: list[dict[str, Any]] = []
    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    old_registry = load(HT1 / "investigation_question_type_registry.json")
    new_registry = load(OUT / "qr1_investigation_question_type_registry.json")
    check("QR1-IV-01-generator-not-imported", "vesta_pids_qr1" not in sys.modules, "vesta_pids_qr1" in sys.modules)
    check("QR1-IV-02-historical-registry-pin", sha(HT1 / "investigation_question_type_registry.json") == "de0343cc8d1732cc4280fbae22af049cfc39bc30edb3a84a36b9e18c55fa3158", sha(HT1 / "investigation_question_type_registry.json"))
    check("QR1-IV-03-eight-exact-types", len(new_registry["entries"]) == 8 and {e["question_type"] for e in new_registry["entries"]} == {e["question_type"] for e in old_registry["entries"]} | {QTYPE}, [e["question_type"] for e in new_registry["entries"]])
    check("QR1-IV-04-historical-seven-unchanged", new_registry["entries"][:7] == old_registry["entries"], new_registry["entries"][:7] == old_registry["entries"])
    check("QR1-IV-05-new-entry-closed", new_registry["entries"][7]["extension_policy"] == "CLOSED_QR1_v0.1" and "AT_MOST_ONE" in new_registry["entries"][7]["allowed_cardinality_classes"], new_registry["entries"][7])

    visibility = {"visibility_contract_id": "QR1_VERIFIER_GT_BLIND_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False}
    historical = old.compile_investigation_slot(slot(QTYPE), question_registry=old_registry, visibility_contract=visibility, authority_registry={})
    historical_codes = [d["diagnostic_code"] for d in historical["diagnostics"]]
    check("QR1-IV-06-old-rejects", historical["slot_status"] == "INVALID_SLOT" and historical_codes == ["UNREGISTERED_QUESTION_TYPE"], {"status": historical["slot_status"], "codes": historical_codes})

    compiled_slot = compile_exact_qr1_slot(slot(QTYPE), declared_mechanism_question_type=QTYPE, question_registry=new_registry, visibility_contract=visibility, authority_registry={})
    check("QR1-IV-07-new-accepts-exact", compiled_slot["slot_status"] == "VALID_SLOT" and compiled_slot["question_type"] == QTYPE, compiled_slot["slot_status"])
    hypotheses = [new.compile_trace_hypothesis(hypothesis(QTYPE, a), compiled_slot=compiled_slot, evidence_index=index(), question_registry=new_registry, visibility_contract=visibility) for a in ("a", "b")]
    check("QR1-IV-08-hypotheses-complete", all(h["completeness_status"] == "COMPLETE" and h["question_type"] == QTYPE for h in hypotheses), [h["completeness_status"] for h in hypotheses])
    slot_registry = {compiled_slot["investigation_slot_id"]: compiled_slot, compiled_slot["slot_key"]: compiled_slot}
    relation = new.classify_hypothesis_pair(hypotheses[0], hypotheses[1], compiled_slot_registry=slot_registry)
    check("QR1-IV-09-pairwise-exclusive", relation["primary_relation"] == "COMPETING_EXCLUSIVE", relation["primary_relation"])
    competition = new.build_natural_competition_sets(hypotheses, [relation], compiled_slot_registry=slot_registry)
    formed = competition["formed_sets"]
    check("QR1-IV-10-competition-formed-exact", len(formed) == 1 and formed[0]["question_type"] == QTYPE, formed)

    for number, alias in enumerate(("CAUSAL_ROUTE", "OTHER_DECLARED"), start=11):
        try:
            compile_exact_qr1_slot(slot(alias), declared_mechanism_question_type=QTYPE, question_registry=new_registry, visibility_contract=visibility, authority_registry={})
            rejected = False
        except QR1IdentityError:
            rejected = True
        check(f"QR1-IV-{number:02d}-laundering-{alias.lower()}", rejected, rejected)

    check("QR1-IV-13-at-most-one-unchanged", old_card("AT_MOST_ONE", authority()) == new_card("AT_MOST_ONE", authority()), new_card("AT_MOST_ONE", authority()))
    stack = load(OUT / "qr1_compiler_stack_manifest.json")
    check("QR1-IV-14-only-authorized-module-diffs", stack["status"] == "PASS" and stack["allowed_different_modules"] == ["constants.py", "question_registry.py"], stack["allowed_different_modules"])
    nonreg = load(OUT / "seven_type_nonregression_report.json")
    check("QR1-IV-15-seven-type-exact-nonregression", nonreg["status"] == "PASS" and nonreg["n_pass"] == 7 and not nonreg["registry_hash_tolerance_used"], nonreg["n_pass"])
    runtime = load(OUT / "runtime_counter_report.json")
    check("QR1-IV-16-no-forbidden-runtime", all(runtime[k] == 0 for k in ("n_va2r_activations", "n_mb3_runs", "n_mu1_natural_full_path_runs", "n_evaluator_runs", "n_orthrus_comparisons")), runtime)
    phase0 = load(OUT / "phase0_freeze_manifest.json")
    check("QR1-IV-17-phase0-before-behavior", phase0["behavioral_reports_present_at_freeze"] is False and phase0["status"] == "FROZEN_PASS", phase0["status"])
    gate = load(OUT / "vesta_pids_qr1_gate_decision.json")
    check("QR1-IV-18-claim-ceiling", gate["success_criterion"] == "SUCCESS-A" and gate["superiority_authorized"] is False and gate["fix_authorized_by_this_result"] is False and gate["mb3_requestable"] is False, gate["vesta_pids_qr1_gate"])

    report = {
        "work_order": gate["work_order"], "verifier": "independent QR1 verifier",
        "generator_module_imported": "vesta_pids_qr1" in sys.modules,
        "historical_and_qr1_stacks_directly_invoked": True,
        "checks": checks, "n_checks": len(checks),
        "n_match": sum(c["status"] == "MATCH" for c in checks),
        "n_mismatch": sum(c["status"] != "MATCH" for c in checks),
    }
    report["status"] = "MATCH" if report["n_mismatch"] == 0 else "MISMATCH"
    (OUT / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({"status": report["status"], "checks": f"{report['n_match']}/{report['n_checks']}"}, sort_keys=True))
    if report["status"] != "MATCH":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
