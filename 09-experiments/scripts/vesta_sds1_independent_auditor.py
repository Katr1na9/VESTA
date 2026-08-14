#!/usr/bin/env python3
"""Independent schema auditor for SDS.1; deliberately does not import issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds1-support-discrimination-semantics-charter-v0.1.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    out = parser.parse_args().result_root.resolve()
    gov = load(GOV)
    channels = load(out / "allowed_effect_channel_register.json")
    failures = load(out / "channel_failure_code_register.json")
    no_effect = load(out / "no_effect_and_forbidden_rules.json")
    audit_schema = load(out / "exclusion_audit_chain_schema.json")
    bc_schema = load(out / "bounded_completeness_obligation_schema.json")
    split = load(out / "diagnostic_vs_confirmatory_split_policy.json")
    sds2 = load(out / "sds2_implementation_exit_predicates.json")
    sds3 = load(out / "sds3_confirmatory_exit_predicates.json")
    decision = load(out / "sds1_gate_decision.json")
    pins = load(out / "pin_validation.json")
    primary = load(ROOT / next(pin["path"] for pin in gov["direct_pins"] if pin["pin_id"] == "R2A1-PRIMARY"))
    channel_ids = [row["channel_id"] for row in channels["channels"]]
    priorities = {row["channel_id"]: row["priority"] for row in channels["channels"]}
    expected_codes = {code for row in gov["allowed_effect_channels"] for code in row["failure_codes"]}
    issued_codes = {row["failure_code"] for row in failures["codes"]}
    expected_no_effect = {"PAYLOAD_DIFFERENCE_ALONE", "SOURCE_POINTER_DIFFERENCE_ALONE", "OBS_SEPARATED_ALONE", "BOTH_ASYMMETRY_ALONE", "ZERO_HIT_WITHOUT_BC"}
    issued_no_effect = {row["rule_id"] for row in no_effect["no_effect_rules"] if row["effect"] == "NO_EFFECT"}
    expected_forbidden = {"RULE_CREATED_FROM_EVALUATOR_LABEL", "RULE_CREATED_FROM_FINAL_SAT_TAG", "RULE_CREATED_FROM_ATTACK_CLASS_LABEL"}
    issued_forbidden = {row["rule_id"] for row in no_effect["forbidden_rules"] if row["effect"] == "PROTOCOL_FAIL"}
    issuer_text = (ROOT / "09-experiments/scripts/vesta_sds1_support_discrimination_semantics_charter.py").read_text(encoding="utf-8")
    forbidden_tokens = ("per_instance_observation.jsonl", "per_instance_sat_after.jsonl", "ground_truth/", "ground_truth\\", "G_gt", "evaluator_only/", "node_evaluation")
    forbidden_corpus_reads = [token for token in forbidden_tokens if token in issuer_text]
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    no_issuer_import = all(not name.endswith("vesta_sds1_support_discrimination_semantics_charter") for name in imported)
    checks = {
        "pins_match": pins["all_match"] and pins["r23_nested_all_match"],
        "exact_four_channels": channel_ids == ["C1", "C2", "C3", "C4"] and channels["channel_count"] == 4 and channels["no_fifth_channel"],
        "priority_exact": priorities == {"C1": 2, "C2": 1, "C3": 4, "C4": 3} and channels["implementation_priority"] == ["C2", "C1", "C4", "C3"],
        "failure_codes_exact": issued_codes == expected_codes and len(issued_codes) == 15 and failures["all_fail_closed"],
        "no_effect_exact": issued_no_effect == expected_no_effect,
        "forbidden_exact": issued_forbidden == expected_forbidden and no_effect["query_equivalence_pairs"] == "UNTOUCHED",
        "audit_chain_exact": audit_schema["required"] == gov["audit_chain"]["required_order"] and audit_schema["properties"]["channel"]["enum"] == ["C1", "C2", "C3", "C4"],
        "bc_fail_closed": bc_schema["x-zero-hit-without-bc"] == "NO_EFFECT" and bc_schema["x-silent-completeness-forbidden"] is True and len(bc_schema["x-reused-schema-pins"]) == 3,
        "diagnostic_set_exact": split["diagnostic_pair_ids"] == sorted(primary["pair_ids"]) and split["diagnostic_pair_count"] == 39,
        "diagnostic_not_confirmatory": split["diagnostic_is_confirmatory_denominator"] is False and split["confirmatory_set"] == "PLACEHOLDER_REQUIRES_SDS3_CHARTER",
        "future_predicates_unevaluated": sds2["status"] == sds3["status"] == "UNEVALUATED" and all(not row["evaluated"] for row in sds2["predicates"]),
        "zero_execution": decision["EXECUTION_PERFORMED"] is False and decision["RULES_FIRED_ON_CORPUS"] is False and decision["SAT_SETS_RESCORED"] is False and decision["CARD_SHRINK_SCORED"] is False,
        "no_authorization": all(decision[key] is False for key in ("SDS2_AUTHORIZED_BY_THIS_RESULT", "SDS3_AUTHORIZED_BY_THIS_RESULT", "R13_AUTHORIZED_BY_THIS_RESULT", "R30_AUTHORIZED_BY_THIS_RESULT")),
        "ledger_unchanged": decision["R23_H_B_UNCHANGED"] and decision["R21_FAIL_UNCHANGED"] and decision["P33_FAIL_UNCHANGED"],
        "no_corpus_read_surface": not forbidden_corpus_reads,
        "no_issuer_import": no_issuer_import
    }
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds1.independent-auditor.v0.1", "status": "PASS" if passed else "FAIL",
              "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_imported": not no_issuer_import,
              "forbidden_corpus_read_tokens": forbidden_corpus_reads, "channels_recomputed": len(channel_ids),
              "failure_codes_recomputed": len(issued_codes), "diagnostic_pairs_recomputed": len(split["diagnostic_pair_ids"]),
              "governance_sha256": sha(GOV), "rules_fired": False, "sat_sets_rescored": False}
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
