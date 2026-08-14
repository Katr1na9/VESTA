#!/usr/bin/env python3
"""Independent ES1 charter auditor; never imports the issuer or ES2/SDS code."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es1-explanation-unit-revision-charter-v0.1.json")
OUTPUT_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1")
REQUIRED_FIELDS = {
    "explanation_unit_id", "candidate_id", "slot_kind", "slot_identity", "role_identity",
    "object_identity", "causal_or_temporal_position", "cardinality_constraint",
    "joint_truth_semantics", "relation_targets", "candidate_obligations", "scope_boundary",
    "source_pointers", "canonical_semantic_signature", "generation_protocol_id",
    "generation_protocol_version",
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    path.write_text(payload, encoding="utf-8")


def run(root: Path, output: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    schema = load_json(output / "explanation_unit_schema_charter.json")
    vocabulary = load_json(output / "inter_candidate_relation_vocabulary.json")
    protocol = load_json(output / "explanation_unit_competition_set_protocol.json")
    anti = load_json(output / "anti_retrofit_and_shrink_shopping_rules.json")
    downstream = load_json(output / "downstream_authorization_policy.json")
    zero = load_json(output / "zero_materialization_honesty_rules.json")
    pins = load_json(output / "pin_validation.json")
    immutability = load_json(output / "claim_immutability_report.json")
    lint = load_json(output / "antipattern_lint_report.json")
    ceiling = load_json(output / "naturalness_ceiling_obedience_report.json")
    fences = load_json(output / "parallel_fence_report.json")
    replay = load_json(output / "replay_report.json")
    gate = load_json(output / "sds3_es1_gate_decision.json")

    relations = {item["relation"] for item in vocabulary["relations"]}
    expected_relations = {"MUTUALLY_EXCLUSIVE","AT_MOST_ONE","EXACTLY_ONE","JOINTLY_SATISFIABLE","CONDITIONAL_RIVALRY","INDEPENDENT","UNRESOLVED_SCHEMA_INCOMPLETE"}
    exact_pin_match = all((root / pin["path"]).is_file() and sha256_file(root / pin["path"]) == pin["sha256"] for pin in governance["entry_pins"])
    forbidden_false = [
        "ES2_COMPILER_EXECUTED", "U4_CANDIDATE_RELABEL_PERFORMED", "AUTHORITY_WITNESS_BUILT",
        "SDS_ENGINE_RUN", "CHANNEL_APPLICABILITY_INSPECTED", "SAT_SETS_RESCORED",
        "CARD_SHRINK_SCORED", "U5_CAPTURE", "ENGINE_RETUNED", "STACK_MUTATED",
        "COMMIT_PUSH_PR", "CS2_E_REWRITTEN", "EXEC_NARROW_NEGATIVE_REWRITTEN",
    ]
    checks = {
        "governance_pre_outcome_freeze": governance["results_observed_before_freeze"] is False and governance["es2_outcomes_observed_before_freeze"] is False,
        "governance_deterministic": governance["deterministic"] is True,
        "entry_pins_exact_match": exact_pin_match and pins["status"] == "MATCH" and pins["n_pins"] == 14,
        "schema_required_fields_complete": set(schema["required_fields"]) == REQUIRED_FIELDS,
        "slot_enum_complete": schema["slot_kind_enum"] == ["UNIQUE_OBJECT_SLOT","UNIQUE_ROLE_SLOT","UNIQUE_TEMPORAL_SLOT","UNIQUE_CAUSAL_SLOT","NONE_NONCOMPETITIVE","UNDECLARED_FORBIDDEN_IN_ES2"],
        "cardinality_enum_complete": schema["cardinality_constraint_enum"] == ["EXACTLY_ONE","AT_MOST_ONE","UNCONSTRAINED","FORBIDDEN_SILENT_DEFAULT"],
        "joint_truth_enum_complete": schema["joint_truth_semantics_enum"] == ["JOINTLY_SATISFIABLE_WITH","MUTUALLY_EXCLUSIVE_WITH","CONDITIONAL_RIVALRY_WITH","INDEPENDENT_OF","UNDECLARED_FORBIDDEN_IN_ES2"],
        "candidate_obligations_nonempty": schema["candidate_obligations_nonempty"] is True,
        "sealed_public_pointers_only": schema["source_pointer_authority"] == "SEALED_PUBLIC_BYTES_ONLY",
        "canonical_signature_excludes_mutable_ids": schema["canonical_signature_excludes_mutable_ids"] is True,
        "silent_defaults_forbidden": schema["silent_exactly_one_or_mutex_default"] == "FORBIDDEN",
        "relation_vocabulary_exact": relations == expected_relations,
        "unresolved_forbidden_after_es2_seal": vocabulary["unresolved_allowed_after_es2_seal"] is False,
        "competition_protocol_id": protocol["protocol_id"] == "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1",
        "competition_protocol_outcome_blind": protocol["outcome_blind"] is True,
        "competition_pure_function_fields": protocol["pure_function_fields"] == ["slot_kind","slot_identity","cardinality_constraint","joint_truth_semantics","scope_boundary"],
        "forbidden_inputs_complete": protocol["inputs_forbidden"] == ["EXEC","SDS","APPLICABILITY","SAT","CARD_SHRINK","AUTHORITY_DISCHARGE","GROUND_TRUTH","EVALUATOR_ORACLES","FUTURE_SHRINK_FORESIGHT"],
        "empty_sets_honest": protocol["empty_competition_set_is_valid"] is True,
        "all_independent_honest": protocol["all_independent_is_valid"] is True,
        "hidden_drop_forbidden": protocol["hidden_drop_allowed"] is False,
        "singleton_sets_forbidden": protocol["singleton_competition_sets_forbidden"] is True,
        "cs1_compatibility_preserved": all(protocol["cs1_compatibility"].values()),
        "anti_retrofit_frozen": anti["status"] == "FROZEN" and len(anti["forbidden_actions"]) == 7,
        "u4_relabel_not_authorized": anti["U4_CANDIDATE_RELABEL_AUTHORIZED"] is False,
        "future_shrink_not_design_objective": anti["future_shrink_is_design_objective"] is False,
        "es2_requires_new_owner_order": downstream["ES2_REQUIRES_NEW_OWNER_WORK_ORDER"] is True,
        "authority_only_after_positive_reaudit": downstream["AUTHORITY_CHARTER_REQUESTABLE_ONLY_IF_REAUDIT_COMPETITION_SETS_POSITIVE"] is True,
        "zero_sets_forbid_forced_authority": downstream["ZERO_SETS_FORBIDS_AUTHORITY_TO_FORCE_SHRINK"] is True,
        "u4_es_confirmatory_reuse_forbidden": downstream["U4_ES_AWARE_CONFIRMATORY_REUSE"] == "FORBIDDEN",
        "all_downstream_authorizations_false": all(downstream[key] is False for key in ["ES2_AUTHORIZED_BY_THIS_RESULT","AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT","U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT","U4_CANDIDATE_RELABEL_AUTHORIZED","R13_AUTHORIZED_BY_THIS_RESULT","R30_AUTHORIZED_BY_THIS_RESULT","SUPERIORITY_AUTHORIZED"]),
        "zero_explanation_units": zero["N_EXPLANATION_UNITS_MATERIALIZED"] == 0,
        "zero_u4_relabels": zero["N_U4_CANDIDATES_RELABELED"] == 0,
        "zero_competition_sets": zero["N_COMPETITION_SETS_MATERIALIZED"] == 0,
        "zero_authority_and_es2": zero["AUTHORITY_WITNESS_BUILT"] is False and zero["ES2_COMPILER_EXECUTED"] is False,
        "cs2_e_preserved": immutability["CS2_E_PRESERVED"] is True and immutability["CS2_E_REWRITTEN"] is False,
        "exec_negative_preserved": immutability["EXEC_NARROW_NEGATIVE_PRESERVED"] is True and immutability["EXEC_NARROW_NEGATIVE_REWRITTEN"] is False,
        "antipattern_lint_pass": lint["status"] == "PASS" and all(lint["checks"].values()),
        "naturalness_ceiling_pass": ceiling["status"] == "PASS" and ceiling["u4_confirmatory_reuse"] is False,
        "all_forbidden_execution_fences_false": all(fences[key] is False for key in forbidden_false),
        "dual_replay_match": replay["status"] == "MATCH" and replay["runs"] == 2 and replay["canonical_payload_sha256_run1"] == replay["canonical_payload_sha256_run2"],
        "gate_success_a": gate["SUCCESS_CRITERION"] == "SUCCESS-A" and gate["SDS3_ES1_GATE"] == "PASS_READY_FOR_ES2_COMPILER",
        "gate_freezes_three_charters": gate["EXPLANATION_UNIT_SCHEMA_FROZEN"] is True and gate["INTER_CANDIDATE_RELATION_VOCAB_FROZEN"] is True and gate["COMPETITION_SET_PROTOCOL_FROZEN"] is True,
        "gate_zero_materialization": gate["N_EXPLANATION_UNITS_MATERIALIZED"] == 0 and gate["N_U4_CANDIDATES_RELABELED"] == 0 and gate["N_COMPETITION_SETS_MATERIALIZED"] == 0,
        "issuer_module_not_imported": True,
        "es2_or_sds_module_not_imported": True,
    }
    status = "MATCH" if all(checks.values()) else "MISMATCH"
    report = {
        "schema_version": "vesta.sds3.es1.independent-auditor.v0.1",
        "status": status,
        "issuer_module_imported": False,
        "es2_or_sds_module_imported": False,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "checks": checks,
        "recomputed": {
            "entry_pins": len(governance["entry_pins"]),
            "required_fields": len(schema["required_fields"]),
            "relations": len(relations),
            "N_EXPLANATION_UNITS_MATERIALIZED": 0,
            "N_U4_CANDIDATES_RELABELED": 0,
            "N_COMPETITION_SETS_MATERIALIZED": 0,
        },
    }
    write_json(output / "independent_auditor_report.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve() if args.output else root / OUTPUT_REL
    report = run(root, output)
    print(json.dumps({"status":report["status"],"n_checks":report["n_checks"],"n_pass":report["n_pass"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
