#!/usr/bin/env python3
"""Independent auditor for VESTA SDS.3-Q1; never imports issuer, EXEC, or SDS engine."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-q1-natural-evaluable-unit-qualification-charter-v0.1.json"
EXEC = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_EXECUTION_v0.1"
ISO = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2"


def load(path: Path) -> Any: return json.loads(path.read_text(encoding="utf-8"))
def rows(path: Path) -> list[dict[str, Any]]: return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
def fhash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""): h.update(block)
    return h.hexdigest()
def write(path: Path, value: Any) -> None: path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    nested_path = ROOT / gov["nested_pin_source"]; nested = load(nested_path)
    pins = list(gov["direct_pins"]) + [{"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"]]
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    ok = fhash(nested_path) == gov["nested_pin_source_sha256"] and len(nested["rows"]) == 221 and nested["all_match"] and matches == len(pins)
    return len(pins), matches, ok


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    q = load(out / "q_ctrl_candidate_domain_charter.json"); gamma = load(out / "gamma_ctrl_scope_contract_charter.json")
    b = load(out / "b_ctrl_natural_rule_binding_charter.json"); exits = load(out / "evaluability_exit_predicates.json")
    identity = load(out / "ctrl_identity_immutability_pin.json"); outcome = load(out / "outcome_blind_qualification_rules.json")
    anti = load(out / "anti_laundering_and_no_recut_rules.json"); c3 = load(out / "c3_independence_and_no_silent_bc_rules.json")
    ledger = load(out / "claim_ledger_immutability_report.json"); fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json"); issued_pins = load(out / "pin_validation.json")
    exec_gate = load(EXEC / "sds3_exec_gate_decision.json"); card = load(EXEC / "card_shrink_adjudication.json"); sat = load(EXEC / "sat_before_after_report.json")
    register = rows(ISO / "confirmatory_unit_register.jsonl")
    raw_pin = next(pin for pin in gov["direct_pins"] if pin["pin_id"] == "CTRL-RAW"); raw = ROOT / raw_pin["path"]
    pin_count, pin_matches, pins_ok = recompute_pins(gov)
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_q1_natural_evaluable_unit_qualification_charter") for name in imports)
    forbidden_outputs = {"candidate_domain.json", "canonical_q.jsonl", "natural_rule_bindings.jsonl", "bc_receipt.json", "channel_applicability.jsonl", "sat_after.json", "card_shrink.json", "sds_engine_output.json"}
    present = {path.name for path in out.iterdir() if path.is_file()}
    by_exit = {row["name"]: row for row in exits["predicates"]}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_ok and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and pin_matches == issued_pins["match_count"],
        "exec_nested_221_rechecked": issued_pins["nested_pin_count"] == 221,
        "exec_success_b_diagnosis_preserved": exec_gate["SUCCESS_CRITERION"] == "SUCCESS-B" and exec_gate["SDS3_EXEC_GATE"] == "PASS_NOT_EVALUABLE_HOLES" and not card["CARD_SHRINK"] and card["adjudication"].startswith("NOT_EVALUABLE") and sat["status"].startswith("NOT_EVALUABLE") and not ledger["NATURAL_NO_EFFECT_CLAIM"],
        "single_ctrl_identity_exact": len(register) == 1 and identity["qualification_subject"] == register[0]["unit_id"] == "SDS3U2-CTRL-BLOCK-0001" and identity["integrity_pass"],
        "raw_hash_bytes_events_recomputed": fhash(raw) == identity["raw_sha256"] == identity["actual_raw_sha256"] and raw.stat().st_size == 2406 == identity["actual_raw_bytes"] and len(rows(raw)) == 11 == identity["actual_event_count"],
        "q_schema_complete": q["candidate_generation_protocol"]["candidate_capacity"] >= 2 and q["candidate_generation_protocol"]["all_generated_candidates_registered"] and not q["candidate_generation_protocol"]["hidden_drop_allowed"] and q["domain_hash"] is None,
        "q_not_materialized": q["materialized_candidates"] == [] and q["candidate_generation_protocol"]["insufficient_candidate_result"] == "QUALIFICATION_INCOMPLETE_DO_NOT_SYNTHESIZE",
        "q_outcome_blind": {"SDS_OUTCOMES", "CHANNEL_APPLICABILITY", "SAT_RESULTS", "CARD_SHRINK", "GROUND_TRUTH", "EVALUATOR_LABELS"} <= set(q["forbidden_generation_inputs"]),
        "gamma_schema_complete": all(key in gamma for key in ("coverage_obligation_schema", "retention_assumption_schema", "sensor_assumption_schema", "bounded_completeness_evidence_schema")),
        "gamma_no_silent_bc": not gamma["frozen_corpus_is_closed_world"] and gamma["c3_absence_credit_before_discharge"] == "FORBIDDEN_NO_EFFECT" and not gamma["absence_authority_discharged"] and gamma["materialized_evidence"] == [],
        "b_exact_four_channels": b["channel_priority"] == ["C2", "C1", "C4", "C3"] and set(b["per_channel_templates"]) == {"C1", "C2", "C3", "C4"} and b["no_fifth_channel"],
        "b_no_synthetic_laundering": b["synthetic_scope_rules_remain_fixture_only"] and not b["copy_synthetic_fixture_rule_as_natural_binding_allowed"] and b["materialized_bindings"] == [],
        "schema_vs_materialization_separated": exits["schema_predicates_frozen"] and not exits["q2_materialization_complete"] and not by_exit["NATURAL_CANDIDATE_DOMAIN_FROZEN"]["current"] and not by_exit["NATURAL_RULE_BINDINGS_MATERIALIZED"]["current"],
        "outcome_blind_rules_enforced": not outcome["channel_or_sat_outcome_conditioned_selection_allowed"] and outcome["all_generated_candidates_must_be_registered"] and not outcome["rule_shopping_on_ctrl_content_allowed"],
        "anti_laundering_and_no_recut_pass": anti["pass"] and not anti["ctrl_raw_bytes_changed"] and not anti["block_recut"] and not anti["recapture"] and not anti["synthetic_fixture_rule_copied_as_natural"],
        "c3_independent_and_fail_closed": c3["pass"] and not c3["coverage_retention_bc_evidence_materialized"] and not c3["absence_authority_discharged"] and c3["c1_c2_c4_may_qualify_independently_of_c3"],
        "all_execution_and_mutation_bits_false": fences["all_execution_and_mutation_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "ledger_immutable_and_lint_pass": ledger["pass"] and ledger["EXEC_NOT_EVALUABLE_PRESERVED"] and lint["pass"],
        "no_materialization_or_effect_outputs": not forbidden_outputs & present,
    }
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds3.q1.independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
              "pin_count_recomputed": pin_count, "pin_match_count_recomputed": pin_matches,
              "Q_CTRL_CHARTER_FROZEN": checks["q_schema_complete"], "GAMMA_CTRL_CHARTER_FROZEN": checks["gamma_schema_complete"],
              "B_CTRL_CHARTER_FROZEN": checks["b_exact_four_channels"], "SDS_ENGINE_RUN": False,
              "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False}
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__": raise SystemExit(main())
