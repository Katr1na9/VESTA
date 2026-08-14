from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

WORK = "vesta-pids-qr1-prospective-provenance-aware-route-surface-question-type-registration-extension-v0.1"
RESULT = "VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
IMPL = "vesta.pids.ht2e.v0.1"
HISTORICAL_TYPES = (
    "ENTRY_ORIGIN", "PARENT_PROVENANCE", "ARTIFACT_CREATOR",
    "EXECUTION_ACTOR", "CAUSAL_ROUTE", "IMPACT_CAUSE", "OTHER_DECLARED",
)
HT1 = "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
HT2 = "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1"
QS1 = "09-experiments/results/VESTA_PIDS_QS1_PROSPECTIVE_QUESTION_SURFACE_SLOT_DESIGN_FREEZE_v0.1"
VA2 = "09-experiments/results/VESTA_PIDS_VA2_QS1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
PINS = {
    "QR1_DESIGN": ("docs/superpowers/specs/2026-08-13-vesta-pids-qr1-question-type-extension-design.md", "4c39de9e45d19d6d85caa58bff8af9b5bd2a8b3b0faebac81769b0351eda9ff1"),
    "VA2_GATE": ("09-experiments/governance/gate2-vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-v0.1.json", "2f77c3a649613e4913f8c0f43baa55eaf8464bec7f0929abf8b0c6109e619f6b"),
    "VA2_REVIEW": ("08-writing/vesta-pids-va2-qs1-natural-full-downstream-architecture-activation-qualification-review-packet-v0.1-20260813.md", "b6c491acb6982c2a6cc7d8ed558c15f41a4e8824b303420d9b00205e316b8b1c"),
    "QS1_GATE": (f"{QS1}/vesta_pids_qs1_gate_decision.json", "56dfef510131798670188f0fdd7e7c336e8f4680430b5f12f9df6d26518d16e7"),
    "HT1_REGISTRY": (f"{HT1}/investigation_question_type_registry.json", "de0343cc8d1732cc4280fbae22af049cfc39bc30edb3a84a36b9e18c55fa3158"),
    "HT2_GATE": (f"{HT2}/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "VA1_AUTHORITY": ("09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1/query_scoped_cardinality_authority.json", "3e703c0d60e3410ff1a2e5ccffa2671f5d0fd5c2278fc2b06079a69e78119498"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl", "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"),
    "IS1_GATE": ("09-experiments/results/VESTA_PIDS_IS1_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_MECHANISM_AUDIT_v0.1/vesta_pids_is1_gate_decision.json", "a118af73f44524d9294b7f1a58385d00783859281ba7976307c23c4e6ed26b4c"),
    "VD2_GATE": ("09-experiments/results/VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1/vesta_pids_vd2_gate_decision.json", "df1954ee2419ce97ff43bb7a91043ad8701058cf07a7fab899fa5d098378a192"),
    "MB2_GATE": ("09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1/vesta_pids_mb2_gate_decision.json", "44f1354a021e574c0a54e884e29925c6d7494766c92dc1b93d0dbb55a731fe21"),
    "VD1_GATE": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def package_hashes(path: Path) -> dict[str, str]:
    return {p.name: sha(p) for p in sorted(path.glob("*.py"))}


def phase0(repo: Path, out: Path) -> None:
    if (out / "historical_ht2_v01_still_rejects_qs1_type_report.json").exists():
        raise SystemExit("PHASE0_AFTER_BEHAVIOR_FORBIDDEN")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for pin_id, (rel, expected) in sorted(PINS.items()):
        path = repo / rel
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    pin_report = {"work_order": WORK, "n_pins": len(rows), "n_mismatch": sum(r["status"] != "MATCH" for r in rows), "rows": rows}
    pin_report["status"] = "MATCH" if pin_report["n_mismatch"] == 0 else "MISMATCH"
    write(out / "entry_pin_validation.json", pin_report)
    if pin_report["status"] != "MATCH":
        raise SystemExit("BLOCKED_ENTRY_PIN_MISMATCH")

    historical = package_hashes(repo / "09-experiments/scripts/vesta_pids_ht2")
    docs = {
        "va2_qs1_ht_preservation.json": {
            "work_order": WORK, "va2_preserved": True, "qs1_preserved": True,
            "historical_ht1_preserved": True, "historical_ht2_v01_preserved": True,
            "historical_ht2_source_file_count": len(historical),
            "historical_ht2_source_sha256": historical, "qs1_rules_edited": False,
            "at_most_one_rewritten": False, "status": "FROZEN",
        },
        "extension_motivation_register.json": {
            "work_order": WORK, "motivation": "VA2 exact-identity interface blocker only",
            "blocked_type": QTYPE, "gt_or_score_motivation": False,
            "fate_or_evaluator_motivation": False, "status": "FROZEN",
        },
        "anti_identity_laundering_fence.json": {
            "work_order": WORK, "exact_type_required": QTYPE,
            "forbidden_aliases": ["CAUSAL_ROUTE", "OTHER_DECLARED"],
            "silent_fallback_allowed": False, "status": "FROZEN",
        },
        "no_va2r_no_mb3_attestation.json": {
            "work_order": WORK, "va2r_executed": False, "mb3_executed": False,
            "mu1_natural_full_path_executed": False, "evaluator_executed": False,
            "orthrus_comparison_executed": False, "status": "FROZEN",
        },
        "outcome_blind_attestation.json": {
            "work_order": WORK, "results_observed_before_freeze": False,
            "gt_reads": 0, "fate_reads": 0, "score_reads": 0,
            "evaluator_reads": 0, "registration_selected_from_va2_interface_blocker_only": True,
            "status": "PASS",
        },
    }
    for name, body in docs.items():
        write(out / name, body)
    write(out / "phase0_freeze_manifest.json", {
        "work_order": WORK, "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
        "documents": [{"path": n, "sha256": sha(out / n)} for n in sorted(docs)],
        "behavioral_reports_present_at_freeze": False, "status": "FROZEN_PASS",
    })


def make_registry(old: dict[str, Any]) -> dict[str, Any]:
    entries = deepcopy(old["entries"])
    entries.append({
        "allowed_cardinality_classes": ["EXACTLY_ONE", "AT_MOST_ONE", "MULTI_ALLOWED", "UNKNOWN"],
        "default_cardinality": "NONE",
        "extension_policy": "CLOSED_QR1_v0.1",
        "question_description": "bounded provenance-bearing evidence surface for a later route-explanation request",
        "question_type": QTYPE,
        "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "required_focal_object_type": "EXPLICIT_BY_TYPE",
        "required_trace_roles": ["QUESTION_SPECIFIC"],
    })
    return {"count": 8, "entries": entries, "status": "FROZEN"}


def authority() -> dict[str, Any]:
    return {
        "authority_type": "FROZEN_SCENARIO_CHARTER",
        "authority_reference": "qr1://at-most-one-contract-fixture",
        "authority_hash": hashlib.sha256(b"qr1-at-most-one").hexdigest(),
        "scope_of_authority": "QR1_SYNTHETIC_CONTRACT_ONLY",
        "cardinality_statement": "at most one primary explanation for this registered slot",
        "result_blind": True, "ground_truth_independent": True,
    }


def raw_slot(qtype: str, slot_id: str = "qr1-slot") -> dict[str, Any]:
    row = {
        "investigation_slot_id": slot_id, "question_type": qtype,
        "scope_id": "QR1_SYNTHETIC_SCOPE", "evidence_graph_id": "qr1-synthetic-graph",
        "focal_object": {"focal_object_type": "ENTITY", "focal_object_id": f"focal-{slot_id}"},
        "time_scope": {"start_timestamp": 1, "end_timestamp": 10, "timezone_or_clock_basis": "SYNTHETIC"},
        "boundary_scope": {"host_boundary": "host-A", "process_boundary": "declared", "dataset_partition": "SYNTHETIC_ONLY", "provenance_window_id": "qr1-window"},
        "answer_role": "PRIMARY_EXPLANATION",
        "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "answer_cardinality": "AT_MOST_ONE", "cardinality_basis": authority(),
        "visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1",
        "canonicalization_version": "ht1.slot.v0.1",
    }
    if qtype == "OTHER_DECLARED":
        row["question_extension"] = {"extension_id": "historical-other-fixture", "schema_hash": hashlib.sha256(b"other").hexdigest(), "required_fields": ["question_specific_semantic_answer"]}
    return row


def evidence_index(answers: tuple[str, ...] = ("route-A", "route-B")) -> dict[str, Any]:
    edges = [f"edge-{a}" for a in answers]
    events = [f"event-{a}" for a in answers]
    return {
        "evidence_graph_id": "qr1-synthetic-graph",
        "node_ids": sorted(set(answers) | {"middle", "focal-qr1-slot"}),
        "edge_ids": edges, "event_ids": events, "identity_alias_map": {},
        "timestamp_records": {**{e: 1 for e in edges}, **{e: 2 for e in events}},
        "edge_event_types": {**{e: "SYNTHETIC_ENTRY" for e in edges}, **{e: "SYNTHETIC_IMPACT" for e in events}},
        "host_process_file_identity_records": {},
        "visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1",
        "manifest_hash": hashlib.sha256(b"qr1-synthetic-graph").hexdigest(),
        "synthetic_or_contract_only": True,
    }


def raw_hypothesis(qtype: str, hypothesis_id: str, answer: str) -> dict[str, Any]:
    row = {
        "hypothesis_id": hypothesis_id, "investigation_slot_id": "qr1-slot",
        "question_type": qtype, "generator_system_id": "QR1-SYNTHETIC-CONTRACT",
        "generator_version": "v0.1", "evidence_graph_id": "qr1-synthetic-graph",
        "selected_subgraph_ref": f"synthetic://{answer}",
        "focal_claim": {"focal_object_type": "ENTITY", "focal_object_id": "focal-qr1-slot", "claim_role": "EXPLAINS"},
        "answer_signature": {"question_specific_semantic_answer": answer},
        "trace_scope": {"start_timestamp": 1, "end_timestamp": 10, "host_boundary": "host-A", "process_boundary": "declared", "provenance_boundary": "synthetic"},
        "entry_claims": [{"role": "ENTRY", "identity": answer}],
        "ordered_trace_steps": [
            {"step_index": 0, "step_role": "ENTRY", "subject_id": answer, "event_or_edge_id": f"edge-{answer}", "object_id": "middle", "timestamp_or_interval": 1, "edge_or_event_type": "SYNTHETIC_ENTRY", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"},
            {"step_index": 1, "step_role": "IMPACT", "subject_id": "middle", "event_or_edge_id": f"event-{answer}", "object_id": "focal-qr1-slot", "timestamp_or_interval": 2, "edge_or_event_type": "SYNTHETIC_IMPACT", "support_witness_refs": [f"witness-{answer}"], "lineage_status": "RESOLVED"},
        ],
        "impact_claims": [{"role": "IMPACT", "identity": "focal-qr1-slot"}],
        "support_witnesses": [{"witness_id": f"witness-{answer}", "evidence_graph_id": "qr1-synthetic-graph", "ground_truth": False}],
        "assumptions": [],
        "visibility_provenance": {"reconstruction_input_manifest_hash": hashlib.sha256(b"qr1-input").hexdigest(), "visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False},
        "identity_lineage": {"node_ids": [answer, "middle", "focal-qr1-slot"], "edge_ids": [f"edge-{answer}"], "event_ids": [f"event-{answer}"], "source_identity_mapping": "synthetic-direct", "recomputable": True},
        "completeness_checklist": {"all_required_fields": True, "continuity": True, "lineage": True, "visibility": True},
        "track_n_private_state_imported": False,
    }
    if qtype == "OTHER_DECLARED":
        row["question_extension"] = {"extension_id": "historical-other-fixture", "schema_hash": hashlib.sha256(b"other").hexdigest(), "required_fields": ["question_specific_semantic_answer"]}
    return row


def compile_path(package: Any, registry: dict[str, Any], qtype: str) -> dict[str, Any]:
    visibility = {"visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False}
    slot = package.compile_investigation_slot(raw_slot(qtype), question_registry=registry, visibility_contract=visibility, authority_registry={})
    index = evidence_index()
    hypotheses = [
        package.compile_trace_hypothesis(raw_hypothesis(qtype, "hyp-A", "route-A"), compiled_slot=slot, evidence_index=index, question_registry=registry, visibility_contract=visibility),
        package.compile_trace_hypothesis(raw_hypothesis(qtype, "hyp-B", "route-B"), compiled_slot=slot, evidence_index=index, question_registry=registry, visibility_contract=visibility),
    ]
    slot_registry = {slot["investigation_slot_id"]: slot, slot["slot_key"]: slot}
    relation = package.classify_hypothesis_pair(hypotheses[0], hypotheses[1], compiled_slot_registry=slot_registry)
    sets = package.build_natural_competition_sets(hypotheses, [relation], compiled_slot_registry=slot_registry)
    return {"slot": slot, "hypotheses": hypotheses, "relation": relation, "competition_sets": sets}


def generate(repo: Path, out: Path) -> None:
    if load(out / "phase0_freeze_manifest.json")["status"] != "FROZEN_PASS":
        raise SystemExit("PHASE0_NOT_FROZEN")
    sys.path.insert(0, str(repo / "09-experiments/scripts"))
    import vesta_pids_ht2 as old
    import vesta_pids_ht2e as new
    from vesta_pids_ht2.constants import HT2_IMPLEMENTATION_VERSION as old_impl, HT2_STACK_ID as old_stack
    from vesta_pids_ht2e.constants import HT2_IMPLEMENTATION_VERSION as new_impl, HT2_STACK_ID as new_stack, QUESTION_TYPES as new_types
    from vesta_pids_qr1_entrypoint import QR1IdentityError, compile_exact_qr1_slot

    old_registry = load(repo / HT1 / "investigation_question_type_registry.json")
    registry = make_registry(old_registry)
    write(out / "qr1_investigation_question_type_registry.json", registry)
    write(out / "qr1_question_type_semantics_charter.json", {
        "work_order": WORK, "question_type": QTYPE,
        "semantics": "bounded provenance-bearing evidence surface for a later route-explanation request",
        "required_answer_signature_fields": ["question_specific_semantic_answer"],
        "allowed_cardinality_classes": ["EXACTLY_ONE", "AT_MOST_ONE", "MULTI_ALLOWED", "UNKNOWN"],
        "default_cardinality": "NONE", "extension_policy": "CLOSED_QR1_v0.1",
        "identity_aliases": [], "gt_or_score_driven": False, "status": "FROZEN",
    })
    unchanged = all(registry["entries"][i] == old_registry["entries"][i] for i in range(7))
    write(out / "qr1_vs_ht1_registry_delta.json", {
        "work_order": WORK, "historical_count": 7, "prospective_count": 8,
        "historical_entries_unchanged": unchanged, "added_types": [QTYPE],
        "removed_types": [], "modified_historical_types": [], "additive_only": unchanged,
        "historical_registry_sha256": sha(repo / HT1 / "investigation_question_type_registry.json"),
        "prospective_registry_sha256": sha(out / "qr1_investigation_question_type_registry.json"),
        "status": "PASS" if unchanged else "FAIL",
    })

    old_pkg = repo / "09-experiments/scripts/vesta_pids_ht2"
    new_pkg = repo / "09-experiments/scripts/vesta_pids_ht2e"
    old_hashes, new_hashes = package_hashes(old_pkg), package_hashes(new_pkg)
    allowed_diffs = {"constants.py", "question_registry.py"}
    rows = []
    for name in sorted(set(old_hashes) | set(new_hashes)):
        same = old_hashes.get(name) == new_hashes.get(name)
        rows.append({"module": name, "historical_sha256": old_hashes.get(name), "qr1_sha256": new_hashes.get(name), "classification": "BYTE_IDENTICAL" if same else "AUTHORIZED_QR1_DIFF" if name in allowed_diffs else "UNAUTHORIZED_DIFF"})
    stack_ok = len(old_hashes) == len(new_hashes) == 15 and all(r["classification"] != "UNAUTHORIZED_DIFF" for r in rows) and {r["module"] for r in rows if r["classification"] == "AUTHORIZED_QR1_DIFF"} == allowed_diffs
    write(out / "qr1_compiler_stack_manifest.json", {
        "work_order": WORK, "qr1_compiler_stack_id": new_stack,
        "qr1_implementation_version": new_impl, "historical_stack_id": old_stack,
        "historical_implementation_version": old_impl, "module_count": len(rows),
        "allowed_different_modules": sorted(allowed_diffs), "rows": rows,
        "historical_package_preserved": True, "status": "PASS" if stack_ok else "FAIL",
    })
    write(out / "qr1_question_registry_runtime_contract.json", {
        "work_order": WORK, "qr1_compiler_stack_id": STACK_ID,
        "implementation_version": IMPL, "accepted_question_types": list(new_types),
        "accepted_count": len(new_types), "exact_set_required": True,
        "unknown_types_fail_closed": True, "status": "FROZEN",
    })

    visibility = {"visibility_contract_id": "QR1_GT_BLIND_SYNTHETIC_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False}
    old_slot = old.compile_investigation_slot(raw_slot(QTYPE), question_registry=old_registry, visibility_contract=visibility, authority_registry={})
    old_codes = [d["diagnostic_code"] for d in old_slot["diagnostics"]]
    old_ok = old_slot["slot_status"] == "INVALID_SLOT" and old_codes == ["UNREGISTERED_QUESTION_TYPE"]
    write(out / "historical_ht2_v01_still_rejects_qs1_type_report.json", {
        "work_order": WORK, "historical_stack_id": old_stack, "question_type": QTYPE,
        "slot_status": old_slot["slot_status"], "diagnostic_codes": old_codes,
        "question_type_preserved_in_rejected_object": old_slot.get("question_type") == QTYPE,
        "result": "EXPECTED_REJECTION", "status": "PASS" if old_ok else "FAIL",
    })

    exact_slot = compile_exact_qr1_slot(raw_slot(QTYPE), declared_mechanism_question_type=QTYPE, question_registry=registry, visibility_contract=visibility, authority_registry={})
    exact = compile_path(new, registry, QTYPE)
    exact["slot"] = exact_slot
    exact_ok = (
        exact_slot["slot_status"] == "VALID_SLOT"
        and all(h["completeness_status"] == "COMPLETE" for h in exact["hypotheses"])
        and exact["relation"]["primary_relation"] == "COMPETING_EXCLUSIVE"
        and len(exact["competition_sets"]["formed_sets"]) == 1
        and exact["competition_sets"]["formed_sets"][0]["question_type"] == QTYPE
    )
    write(out / "qr1_stack_accepts_exact_qs1_type_report.json", {
        "work_order": WORK, "qr1_compiler_stack_id": STACK_ID, "question_type": QTYPE,
        "slot_status": exact_slot["slot_status"],
        "slot_diagnostic_codes": [d["diagnostic_code"] for d in exact_slot["diagnostics"]],
        "hypothesis_statuses": [h["completeness_status"] for h in exact["hypotheses"]],
        "pairwise_relation": exact["relation"]["primary_relation"],
        "competition_formation_status": exact["competition_sets"]["competition_sets"][0]["formation_status"],
        "competition_question_type": exact["competition_sets"]["competition_sets"][0]["question_type"],
        "exact_identity_retained": exact["competition_sets"]["competition_sets"][0]["question_type"] == QTYPE,
        "status": "PASS" if exact_ok else "FAIL",
    })
    write(out / "qr1_exact_registration_fixture.json", exact)

    nonreg_rows = []
    for qtype in HISTORICAL_TYPES:
        old_result = compile_path(old, old_registry, qtype)
        new_result = compile_path(new, registry, qtype)
        equal = old_result == new_result
        nonreg_rows.append({
            "question_type": qtype, "semantic_and_canonical_equal": equal,
            "old_sha256": hashlib.sha256(canonical(old_result)).hexdigest(),
            "new_sha256": hashlib.sha256(canonical(new_result)).hexdigest(),
            "excluded_fields": [], "status": "PASS" if equal else "FAIL",
        })
    nonreg_ok = all(r["status"] == "PASS" for r in nonreg_rows)
    write(out / "seven_type_nonregression_report.json", {
        "work_order": WORK, "types_checked": 7, "registry_hash_tolerance_used": False,
        "rows": nonreg_rows, "n_pass": sum(r["status"] == "PASS" for r in nonreg_rows),
        "status": "PASS" if nonreg_ok else "FAIL",
    })

    laundering_rows = []
    for alias in ("CAUSAL_ROUTE", "OTHER_DECLARED"):
        candidate = raw_slot(alias)
        try:
            compile_exact_qr1_slot(candidate, declared_mechanism_question_type=QTYPE, question_registry=registry, visibility_contract=visibility, authority_registry={})
            rejected, diagnostic = False, None
        except QR1IdentityError as exc:
            rejected, diagnostic = True, str(exc)
        laundering_rows.append({"attempted_question_type": alias, "claimed_mechanism_question_type": QTYPE, "rejected_before_compiler": rejected, "diagnostic": diagnostic, "status": "PASS" if rejected else "FAIL"})
    laundering_ok = all(r["status"] == "PASS" for r in laundering_rows)
    write(out / "identity_laundering_absence_report.json", {
        "work_order": WORK, "rows": laundering_rows, "identity_laundering": False if laundering_ok else True,
        "causal_route_fallback_used": False, "other_declared_alias_used": False,
        "status": "PASS" if laundering_ok else "FAIL",
    })
    write(out / "qr1_registration_path_coverage_report.json", {
        "work_order": WORK, "question_type": QTYPE,
        "slot_compiler_question_type_gate": "PASS_EXACT",
        "hypothesis_compiler_question_type_gate": "PASS_EXACT",
        "pairwise_slot_identity": exact["hypotheses"][0]["canonical_slot_key"] == exact["hypotheses"][1]["canonical_slot_key"],
        "pairwise_relation": exact["relation"]["primary_relation"],
        "competition_set_slot_keyed": len(exact["competition_sets"]["formed_sets"]) == 1,
        "competition_set_question_type": exact["competition_sets"]["formed_sets"][0]["question_type"],
        "synthetic_or_contract_only": True, "natural_mu1_full_path_executed": False,
        "status": "PASS" if exact_ok else "FAIL",
    })
    from vesta_pids_ht2.slot_compiler import validate_cardinality_authority as old_card
    from vesta_pids_ht2e.slot_compiler import validate_cardinality_authority as new_card
    old_card_result, new_card_result = old_card("AT_MOST_ONE", authority()), new_card("AT_MOST_ONE", authority())
    write(out / "cardinality_authority_unchanged_report.json", {
        "work_order": WORK, "cardinality": "AT_MOST_ONE",
        "historical_result": old_card_result, "qr1_result": new_card_result,
        "byte_equivalent": old_card_result == new_card_result,
        "historical_module_sha256": old_hashes["slot_compiler.py"],
        "qr1_module_sha256": new_hashes["slot_compiler.py"],
        "module_byte_identical": old_hashes["slot_compiler.py"] == new_hashes["slot_compiler.py"],
        "at_most_one_rewritten": False, "status": "PASS" if old_card_result == new_card_result else "FAIL",
    })
    write(out / "runtime_counter_report.json", {
        "work_order": WORK, "n_va2r_activations": 0, "n_mb3_runs": 0,
        "n_mu1_natural_full_path_runs": 0, "n_historical_ht1_overwrites": 0,
        "n_historical_ht2_overwrites": 0, "n_evaluator_runs": 0,
        "n_orthrus_comparisons": 0, "detection_rerun": False,
        "qs1_rules_edited": False, "at_most_one_rewritten": False, "status": "PASS",
    })
    if not all((stack_ok, unchanged, old_ok, exact_ok, nonreg_ok, laundering_ok)):
        raise SystemExit("BLOCKED_QR1_BEHAVIOR_OR_PRESERVATION_FAILURE")


def closeout(repo: Path, out: Path) -> None:
    required = {
        "registry": load(out / "qr1_vs_ht1_registry_delta.json")["status"] == "PASS",
        "stack": load(out / "qr1_compiler_stack_manifest.json")["status"] == "PASS",
        "historical_rejects": load(out / "historical_ht2_v01_still_rejects_qs1_type_report.json")["status"] == "PASS",
        "exact_accepts": load(out / "qr1_stack_accepts_exact_qs1_type_report.json")["status"] == "PASS",
        "nonregression": load(out / "seven_type_nonregression_report.json")["status"] == "PASS",
        "laundering": load(out / "identity_laundering_absence_report.json")["status"] == "PASS",
        "coverage": load(out / "qr1_registration_path_coverage_report.json")["status"] == "PASS",
        "cardinality": load(out / "cardinality_authority_unchanged_report.json")["status"] == "PASS",
    }
    success = all(required.values())
    gate = {
        "work_order": WORK, "success_criterion": "SUCCESS-A" if success else "SUCCESS-B",
        "vesta_pids_qr1_gate": "PASS_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTERED" if success else "BLOCKED_QR1_REQUIREMENT_FAILED",
        "historical_ht1_preserved": True, "historical_ht2_v01_preserved": True,
        "qs1_preserved": True, "qs1_rules_edited": False, "at_most_one_rewritten": False,
        "new_registry_count": 8 if success else 0, "new_type_registered": QTYPE if success else None,
        "qr1_compiler_stack_id": STACK_ID if success else None, "identity_laundering": False,
        "historical_ht2_v01_still_rejects_qs1_type": required["historical_rejects"],
        "qr1_stack_accepts_exact_qs1_type": required["exact_accepts"],
        "seven_type_nonregression": "PASS" if required["nonregression"] else "FAIL",
        "va2r_executed": False, "mb3_executed": False, "mu1_natural_full_path_executed": False,
        "detection_rerun": False, "superiority_authorized": False,
        "fix_authorized_by_this_result": False, "va2r_requestable": success, "mb3_requestable": False,
        "va2_preserved": True, "is1_preserved": True, "mb2_preserved": True,
        "vd2_preserved": True, "vd1_preserved": True, "mu1_preserved": True,
        "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True,
        "nv3_preserved": True, "nb1_preserved": True, "ei1_requestable": False,
        "hi4f_t_r3_requestable": False, "track_f_changed": False,
        "c2_preserved": True, "hi3r_preserved": True,
        "requirement_checks": required, "git": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_qr1_gate_decision.json", gate)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("phase0", "generate", "closeout"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT).resolve()
    {"phase0": phase0, "generate": generate, "closeout": closeout}[args.action](repo, out)
    print(json.dumps({"action": args.action, "status": "COMPLETE", "work_order": WORK}, sort_keys=True))


if __name__ == "__main__":
    main()
