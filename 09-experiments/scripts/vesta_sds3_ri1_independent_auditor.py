#!/usr/bin/env python3
"""Independent RI1 charter auditor; never imports the issuer, REEXEC, or SDS engine."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri1-natural-rule-instance-materialization-charter-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_ri1_natural_rule_instance_materialization_charter.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def put(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    charter = load(result_root / "i_ctrl_rule_instance_enumeration_charter.json")
    schema = load(result_root / "instance_schema.json")
    completeness = load(result_root / "enumeration_completeness_predicates.json")
    outcome = load(result_root / "outcome_blind_enumeration_rules.json")
    zero = load(result_root / "zero_instance_honesty_rules.json")
    c3 = load(result_root / "c3_instance_forbidden_rules.json")
    denominator = load(result_root / "historical_denominator_policy.json")
    future = load(result_root / "future_capture_pre_freeze_checklist.json")
    exits = load(result_root / "exit_predicates.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    fences = load(result_root / "parallel_fence_report.json")
    pins = load(result_root / "pin_validation.json")
    required = {"instance_id", "channel_id", "natural_scope_id", "binding_hash", "candidate_obligation_refs",
                "observation_vocabulary_binding", "authority_source_schema", "determinism_key", "instance_hash",
                "MATERIALIZED", "APPLICABILITY_NOT_INSPECTED", "RULE_NOT_FIRED"}
    independent_pin_rows = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        independent_pin_rows.append(actual == pin["sha256"])
    forbidden_import_fragments = {
        "vesta_sds3_ri1_natural_rule_instance_materialization_charter",
        "vesta_sds2_support_discrimination_mechanism",
        "vesta_sds3_held_out_natural_confirmatory_reexecution",
    }
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    checks = {
        "governance_frozen_before_results": gov["results_observed_before_freeze"] is False,
        "independent_pins_11_of_11": len(independent_pin_rows) == 11 and all(independent_pin_rows),
        "issuer_pin_report_match": pins["pin_count"] == 11 and pins["all_match"],
        "reexec_negative_preserved": ledger["REEXEC_NARROW_NEGATIVE_PRESERVED"] and ledger["REEXEC_GATE"] == "PASS_NO_CARD_SHRINK",
        "reexec_sat_11_to_11": ledger["SAT_BEFORE"] == 11 and ledger["SAT_AFTER"] == 11 and ledger["CARD_SHRINK"] is False,
        "diagnosis_preserved": ledger["diagnosis"] == "NO_CHANNEL_SPECIFIC_NATURAL_RULE_INSTANCE_IN_Q2_BINDING",
        "input_schema_explicit": set(charter["input_schema"]) == {"candidate_domain", "candidate_obligation_registry", "natural_schema_bindings_B_CTRL", "scope_vocabulary", "sds2_semantics"},
        "output_schema_explicit": set(charter["output_schema"]) == {"channel_specific_natural_rule_instances", "instance_manifest", "enumeration_completeness_receipt", "hidden_drop_census"},
        "required_instance_fields_complete": required <= set(schema["required"]),
        "legal_channels_exact": schema["properties"]["channel_id"]["enum"] == ["C2", "C1", "C4"],
        "c3_excluded_from_schema": "C3" not in schema["properties"]["channel_id"]["enum"],
        "complete_registration": charter["complete_registration"] is True,
        "hidden_drops_forbidden": charter["hidden_drop_allowed"] is False,
        "deterministic_total_order": bool(charter["total_order_key"]),
        "outcome_filter_forbidden": charter["outcome_filter_allowed"] is False,
        "instance_array_empty": charter["instances"] == [],
        "materialized_count_zero": charter["materialized_instance_count"] == 0,
        "materialized_flag_false": charter["RULE_INSTANCES_MATERIALIZED"] is False,
        "applicability_not_inspected": charter["APPLICABILITY_INSPECTED"] is False,
        "rules_not_fired": charter["RULES_FIRED"] is False,
        "ri2_predicates_declared_not_executed": len(completeness["predicates"]) == 3 and completeness["INSTANCE_ENUMERATION_COMPLETED"] is False,
        "forbidden_outcomes_complete": {"CHANNEL_APPLICABILITY", "RULE_FIRING_RESULT", "SAT_BEFORE", "SAT_AFTER", "CARD_SHRINK", "GROUND_TRUTH"} <= set(outcome["forbidden_inputs"]),
        "zero_instance_honest": zero["zero_instance_is_valid_outcome"] and not zero["n_rule_instances_gt_zero_required"],
        "positive_applicability_not_required": not zero["n_channel_applicable_gt_zero_required"],
        "future_shrink_not_required": not zero["future_card_shrink_gt_zero_required"],
        "c3_forbidden_no_effect": c3["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT" and not c3["c3_instance_enumeration_allowed"],
        "no_zero_hit_absence_credit": not c3["zero_hit_to_absence_credit_pathway"],
        "historical_denominator_isolated": denominator["status"] == "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK" and not denominator["post_ri_confirmatory_denominator_allowed"],
        "future_precapture_checklist_complete": len(future["required_before_capture"]) == 8,
        "future_unit_must_be_new": future["future_confirmatory_units"] == "NEW_POST_RI_HELD_OUT_CONTROLLED_NATURALISTIC_ONLY",
        "schema_vs_materialization_separated": exits["I_CTRL_SCHEMA_FROZEN"] and not exits["I_CTRL_INSTANCES_MATERIALIZED"],
        "no_natural_effect_claim": not exits["NATURAL_EFFECT_CLAIM_AUTHORIZED"],
        "all_execution_fences_false": fences["all_execution_materialization_mutation_bits_false"],
        "all_authorizations_false": fences["all_authorization_bits_false"],
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for name in own_imports for fragment in forbidden_import_fragments),
        "issuer_does_not_import_sds_or_reexec": not any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_held_out_natural_confirmatory_reexecution" in name for name in issuer_imports),
    }
    return {
        "schema_version": "vesta.sds3.ri1.independent-auditor.v0.1",
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
        "issuer_module_imported": False,
        "sds_engine_imported": False,
        "reexec_issuer_imported": False,
        "materialized_instance_count_recomputed": len(charter["instances"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root)
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
