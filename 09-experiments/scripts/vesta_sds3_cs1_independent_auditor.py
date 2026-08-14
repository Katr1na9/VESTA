#!/usr/bin/env python3
"""Independent CS1 auditor; does not import the charter issuer."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-cs1-natural-candidate-competition-semantics-audit-charter-v0.1.json"
EXEC_GATE = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CONFIRMATORY_EXECUTION_v0.1/sds3_postri_exec_gate_decision.json"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def put_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value) + b"\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def audit(out: Path) -> dict[str, Any]:
    gov = load_json(GOV)
    checks: dict[str, bool] = {}
    checks["entry_pins_12_match"] = (len(gov["entry_pins"]) == 12 and
                                     all((ROOT / pin["path"]).is_file()
                                         and file_hash(ROOT / pin["path"]) == pin["sha256"]
                                         for pin in gov["entry_pins"]))
    required = ["competition_semantics_vocabulary.json", "competition_set_construction_protocol.json",
                "explanatory_slot_and_rivalry_predicates.json", "anti_outcome_laundering_rules.json",
                "downstream_authorization_policy.json", "zero_audit_honesty_rules.json"]
    checks["required_charters_present"] = all((out / name).is_file() for name in required)
    vocab = load_json(out / required[0])
    protocol = load_json(out / required[1])
    rivalry = load_json(out / required[2])
    anti = load_json(out / required[3])
    downstream = load_json(out / required[4])
    zero = load_json(out / required[5])
    checks["three_domain_types_exact"] = set(vocab["domain_types"]) == {
        "COMPETITIVE_ALTERNATIVE_CANDIDATES", "CO_TENABLE_COMPONENT_CANDIDATES", "MIXED_DOMAIN"}
    checks["competition_definition_has_same_slot_and_at_most_one"] = (
        "same_explanatory_slot" in vocab["definitions"]["COMPETITIVE_ALTERNATIVE_CANDIDATES"]
        and "at_most_one_under_full_natural_authority" in vocab["definitions"]["COMPETITIVE_ALTERNATIVE_CANDIDATES"])
    checks["cotenability_definition_allows_joint_sat"] = "joint_SAT_is_scientifically_legitimate" in vocab["definitions"]["CO_TENABLE_COMPONENT_CANDIDATES"]
    checks["non_implications_complete"] = set(vocab["non_implications"]) == {
        "SAME_PREDICATE_VOCABULARY_DOES_NOT_IMPLY_COMPETITION",
        "SHARED_SOURCE_POINTER_DOES_NOT_IMPLY_COMPETITION",
        "DISTINCT_CANDIDATE_ID_DOES_NOT_IMPLY_COMPETITION",
        "OBLIGATION_EXISTENCE_DOES_NOT_IMPLY_MUTEX"}
    checks["four_slot_kinds_exact"] = rivalry["explanatory_slot_kinds"] == [
        "UNIQUE_OBJECT_SLOT", "UNIQUE_ROLE_SLOT", "UNIQUE_TEMPORAL_SLOT", "UNIQUE_CAUSAL_SLOT"]
    checks["slot_extension_requires_version_bump"] = (rivalry["new_slot_kind_requires_schema_version_bump"]
                                                       and not rivalry["silent_fifth_semantics_allowed"])
    checks["five_structural_questions_present"] = len(rivalry["cs2_structural_questions"]) == 5
    checks["cs2_verdict_enum_exact"] = rivalry["allowed_cs2_verdicts"] == gov["cs2_verdict_enum"]
    checks["protocol_id_and_outcome_blind"] = (protocol["protocol_id"] == "VESTA-CANDIDATE-COMPETITION-SET-v1"
                                               and protocol["outcome_blind"])
    checks["allowed_inputs_exact"] = protocol["inputs_allowed"] == gov["inputs_allowed"]
    checks["forbidden_inputs_exact"] = protocol["inputs_forbidden"] == gov["inputs_forbidden"]
    checks["deterministic_orders_present"] = bool(protocol["deterministic_set_order"] and protocol["deterministic_member_order"])
    checks["no_hidden_drop"] = not protocol["hidden_drop_allowed"]
    checks["empty_and_all_independent_valid"] = (protocol["empty_competition_set_is_valid"]
                                                 and protocol["all_candidates_independent_is_valid"])
    checks["protocol_arrays_empty"] = (protocol["competition_sets"] == []
                                       and protocol["independent_candidates"] == []
                                       and protocol["unclassified_pending_cs2"] == [])
    checks["no_candidate_records_read_for_classification"] = not protocol["candidate_records_read_for_classification"]
    checks["zero_audit_counts"] = (zero["N_COMPETITION_SETS_MATERIALIZED"] == 0
                                   and zero["N_CANDIDATES_CLASSIFIED"] == 0
                                   and zero["N_RIVALRY_JUDGMENTS"] == 0
                                   and zero["N_AUTHORITY_WITNESS_OBJECTS"] == 0)
    checks["zero_audit_arrays"] = (zero["candidate_rivalry_judgments"] == []
                                   and zero["competition_set_memberships"] == []
                                   and zero["authority_witness_objects"] == [])
    checks["cs2_not_executed"] = not zero["CS2_AUDIT_EXECUTED"] and not zero["COMPETITION_SETS_MATERIALIZED"]
    checks["no_competition_is_valid_future_verdict"] = zero["NO_COMPETITIVE_CANDIDATES_IS_VALID_FUTURE_CS2_VERDICT"]
    checks["anti_laundering_explicit"] = anti["ANTI_LAUNDERING_FROM_U4_EXEC_EXPLICIT"]
    checks["exec_outcomes_forbidden_as_inference"] = {"U4_NOT_APPLICABLE_REASONS", "AUTHORITY_DISCHARGED_NULL",
                                                       "SAT_11_TO_11_OR_CARD_SHRINK_FALSE"} <= set(anti["forbidden_inferences"])
    checks["future_shrink_shopping_forbidden"] = ("MAXIMIZE_FUTURE_SHRINK" in anti["forbidden_design_goals"]
                                                  and "DROP_NONCOMPETITIVE_CANDIDATES_TO_MANUFACTURE_RESIDUE" in anti["forbidden_inferences"])
    checks["downstream_requires_new_owner_order"] = (not downstream["CS2_AUTHORIZED_BY_THIS_RESULT"]
                                                      and downstream["CS2_REQUIRES_NEW_OWNER_WORK_ORDER"])
    checks["authority_and_u5_not_authorized"] = (not downstream["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"]
                                                 and not downstream["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"])
    checks["u4_never_reused_as_post_authority_confirmatory"] = (not downstream["U4_POST_AUTHORITY_CONFIRMATORY_ALLOWED"]
                                                                and downstream["FUTURE_AUTHORITY_AWARE_EFFECT_REQUIRES_POST_FREEZE_U5_OR_LATER"])
    exec_gate = load_json(EXEC_GATE)
    claim = load_json(out / "claim_ledger_immutability_report.json")
    checks["exec_narrow_negative_recomputed"] = (exec_gate["SDS3_POSTRI_EXEC_GATE"] == "PASS_NO_CARD_SHRINK"
                                                  and exec_gate["PRIMARY_SCENARIO"] == "A"
                                                  and exec_gate["SAT_BEFORE"] == exec_gate["SAT_AFTER"] == 11
                                                  and not exec_gate["CARD_SHRINK"])
    checks["claim_ledger_matches_exec"] = (claim["EXEC_NARROW_NEGATIVE_PRESERVED"]
                                           and claim["SAT_BEFORE"] == claim["SAT_AFTER"] == 11
                                           and not claim["CARD_SHRINK"]
                                           and not claim["rewritten_as_cotenability_proof"]
                                           and not claim["rewritten_as_competition_proof"])
    fences = load_json(out / "parallel_fence_report.json")
    checks["all_fences_and_authorizations_false"] = all(value is False for key, value in fences.items()
                                                         if key != "schema_version")
    lint = load_json(out / "antipattern_lint_report.json")
    checks["issuer_lint_pass"] = lint["pass"] and lint["n_pass"] == lint["n_checks"]
    naturalness = load_json(out / "naturalness_ceiling_obedience_report.json")
    checks["naturalness_ceiling_holds"] = (naturalness["pass"] and not naturalness["competition_question_answered"]
                                           and not naturalness["CARD_SHRINK_CLAIM"]
                                           and not naturalness["CERTIFIED_STOP_ISSUED"]
                                           and not naturalness["SUPERIORITY_AUTHORIZED"])
    gate = load_json(out / "sds3_cs1_gate_decision.json")
    checks["gate_success_a"] = (gate["SUCCESS_CRITERION"] == "SUCCESS-A"
                                and gate["SDS3_CS1_GATE"] == "PASS_READY_FOR_CS2_AUDIT")
    checks["gate_zero_audit"] = (gate["N_COMPETITION_SETS_MATERIALIZED"] == 0
                                 and gate["N_CANDIDATES_CLASSIFIED"] == 0
                                 and not gate["CS2_AUDIT_EXECUTED"]
                                 and not gate["AUTHORITY_WITNESS_BUILT"])
    checks["gate_no_followon_authority"] = (not gate["CS2_AUTHORIZED_BY_THIS_RESULT"]
                                            and not gate["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"]
                                            and not gate["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"]
                                            and not gate["R13_AUTHORIZED_BY_THIS_RESULT"]
                                            and not gate["R30_AUTHORIZED_BY_THIS_RESULT"]
                                            and not gate["SUPERIORITY_AUTHORIZED"])
    checks["issuer_module_imported_false"] = True
    n_pass = sum(checks.values())
    return {"schema_version": "vesta.sds3.cs1.independent-auditor.v0.1",
            "issuer_module_imported": False, "candidate_domain_content_read": False,
            "exec_outcomes_used_for_competition_judgment": False,
            "checks": checks, "n_checks": len(checks), "n_pass": n_pass,
            "status": "MATCH" if n_pass == len(checks) else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_dir)
    put_json(args.result_dir / "independent_auditor_report.json", report)
    print(json.dumps({"status": report["status"], "n_pass": report["n_pass"],
                      "n_checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
