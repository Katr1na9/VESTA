#!/usr/bin/env python3
"""Independent verifier for VESTA SDS.3 CS2; does not import the issuer."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


DOMAIN_HASH = "30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f"
SCOPE_ID = "VESTA-NATURAL-SCOPE-POSTRI-U4-BLOCK-0001-v1"
PROTOCOL_ID = "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1"
CS1_PROTOCOL_ID = "VESTA-CANDIDATE-COMPETITION-SET-v1"
EXPECTED_N = 11

GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-cs2-natural-candidate-competition-semantics-audit-v0.1.json")
DOMAIN_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/natural_candidate_domain.json")
OBLIGATIONS_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/candidate_obligation_registry.jsonl")
OUTPUT_REL = Path("09-experiments/results/VESTA_SDS3_CS2_NATURAL_CANDIDATE_COMPETITION_SEMANTICS_AUDIT_v0.1")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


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
    domain = load_json(root / DOMAIN_REL)
    obligations = load_jsonl(root / OBLIGATIONS_REL)
    classifications = load_jsonl(output / "candidate_competition_classifications.jsonl")
    competition_sets = load_jsonl(output / "competition_sets.jsonl")
    independents = load_jsonl(output / "independent_candidates.jsonl")
    unresolved = load_jsonl(output / "unresolved_candidates.jsonl")
    verdict = load_json(output / "domain_verdict.json")
    gate = load_json(output / "sds3_cs2_gate_decision.json")
    anti = load_json(output / "anti_laundering_obedience_report.json")
    immutability = load_json(output / "exec_claim_immutability_report.json")
    replay = load_json(output / "replay_report.json")
    fences = load_json(output / "parallel_fence_report.json")

    candidate_ids = sorted(row["candidate_id"] for row in domain.get("candidates", []))
    obligation_ids = sorted(row["candidate_id"] for row in obligations)
    classified_ids = sorted(row["candidate_id"] for row in classifications)
    unresolved_ids = sorted(row["candidate_id"] for row in unresolved)
    slot_fields = {"structural_slot_declaration", "structural_slot_declarations"}
    no_candidate_slot_declarations = all(not (slot_fields & set(row)) for row in domain["candidates"])
    no_obligation_slot_semantics = all(
        not ({"structural_slot_declaration", "slot_kind", "slot_identity", "cardinality", "joint_truth_possible"} & set(row))
        for row in obligations
    )
    exact_pin_match = all(
        (root / pin["path"]).is_file() and sha256_file(root / pin["path"]) == pin["sha256"]
        for pin in governance["entry_pins"]
    )
    required_fields = {
        "candidate_id", "competition_status", "slot_kind", "slot_identity", "object_identity",
        "role_identity", "rival_candidate_ids", "rivalry_predicate_ids", "supporting_source_pointers",
        "competition_set_id", "classification_reason", "joint_truth_possible", "cs1_protocol_id", "domain_hash",
    }
    false_fences = [
        "SDS_ENGINE_RUN", "CHANNEL_APPLICABILITY_INSPECTED", "RULES_FIRED", "SAT_SETS_RESCORED",
        "CARD_SHRINK_SCORED", "AUTHORITY_WITNESS_BUILT", "REMATERIALIZATION_PERFORMED", "U5_CAPTURE",
        "ENGINE_RETUNED", "STACK_MUTATED", "COMMIT_PUSH_PR", "EXEC_NARROW_NEGATIVE_REWRITTEN",
    ]
    checks = {
        "governance_frozen_before_outcomes": governance["results_observed_before_freeze"] is False and governance["classification_outcomes_observed_before_freeze"] is False,
        "governance_deterministic": governance["deterministic"] is True,
        "entry_pins_exact_match": exact_pin_match,
        "forbidden_input_enum_exact_cs1": governance["inputs_forbidden"] == ["CHANNEL_APPLICABILITY_OUTCOMES", "RULE_FIRING", "ENGINE_EXCLUSION_EVENTS", "SAT_BEFORE", "SAT_AFTER", "CARD_SHRINK", "AUTHORITY_DISCHARGED_BITS_FROM_EXEC", "GROUND_TRUTH", "ATTACK_LABELS", "EVALUATOR_ORACLES", "FUTURE_SHRINK_FORESIGHT"],
        "domain_hash_match": domain.get("domain_hash") == DOMAIN_HASH,
        "scope_match": domain.get("natural_scope_id") == SCOPE_ID,
        "candidate_protocol_match": domain.get("protocol_id") == PROTOCOL_ID,
        "candidate_count_11": len(candidate_ids) == EXPECTED_N and len(set(candidate_ids)) == EXPECTED_N,
        "obligation_count_11": len(obligations) == EXPECTED_N,
        "obligation_candidate_coverage_exact": obligation_ids == candidate_ids,
        "sealed_candidates_have_no_slot_declarations": no_candidate_slot_declarations,
        "sealed_obligations_have_no_slot_cardinality_or_joint_truth": no_obligation_slot_semantics,
        "classification_count_11": len(classifications) == EXPECTED_N,
        "classification_candidate_coverage_exact": classified_ids == candidate_ids,
        "classification_required_fields_complete": all(required_fields <= set(row) for row in classifications),
        "all_classifications_unresolved": all(row["competition_status"] == "UNRESOLVED" for row in classifications),
        "all_slot_kinds_none": all(row["slot_kind"] == "NONE" and row["slot_identity"] is None for row in classifications),
        "all_joint_truth_unknown": all(row["joint_truth_possible"] == "unknown" for row in classifications),
        "all_rival_lists_empty": all(row["rival_candidate_ids"] == [] and row["competition_set_id"] is None for row in classifications),
        "all_cs1_protocol_ids_match": all(row["cs1_protocol_id"] == CS1_PROTOCOL_ID for row in classifications),
        "all_candidate_domain_hashes_match": all(row["domain_hash"] == DOMAIN_HASH for row in classifications),
        "zero_competition_sets": competition_sets == [],
        "zero_independent_candidates": independents == [],
        "unresolved_count_11_and_exact_coverage": len(unresolved) == EXPECTED_N and unresolved_ids == candidate_ids,
        "domain_verdict_e": verdict["domain_verdict"] == "E_UNCLASSIFIABLE_FAIL_CLOSED",
        "verdict_counts_match": verdict["n_candidates_classified"] == 11 and verdict["n_competition_sets"] == 0 and verdict["n_independent_candidates"] == 0 and verdict["n_unresolved_candidates"] == 11,
        "gate_success_a_and_verdict_e": gate["SUCCESS_CRITERION"] == "SUCCESS-A" and gate["SDS3_CS2_GATE"] == "PASS_VERDICT_E_UNCLASSIFIABLE_FAIL_CLOSED",
        "hidden_drops_zero": gate["HIDDEN_DROPS"] == 0,
        "authority_not_requestable_for_e": gate["AUTHORITY_WITNESS_CHARTER_REQUESTABLE"] is False,
        "semantics_revision_not_auto_requestable_for_e": gate["CANDIDATE_SEMANTICS_REVISION_REQUESTABLE"] is False,
        "all_authorizations_false": all(gate[key] is False for key in ["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT", "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT", "R13_AUTHORIZED_BY_THIS_RESULT", "R30_AUTHORIZED_BY_THIS_RESULT", "SUPERIORITY_AUTHORIZED"]),
        "anti_laundering_pass": anti["status"] == "PASS" and anti["forbidden_inputs_read"] == [] and anti["candidate_drops"] == 0,
        "exec_claim_preserved": immutability["status"] == "PRESERVED" and immutability["EXEC_NARROW_NEGATIVE_REWRITTEN"] is False and immutability["exec_content_parsed_for_classification"] is False,
        "forbidden_execution_fences_false": all(fences[key] is False for key in false_fences),
        "dual_replay_match": replay["status"] == "MATCH" and replay["runs"] == 2 and replay["canonical_result_sha256_run1"] == replay["canonical_result_sha256_run2"],
        "issuer_module_not_imported": True,
    }
    status = "MATCH" if all(checks.values()) else "MISMATCH"
    report = {
        "schema_version": "vesta.sds3.cs2.independent-auditor.v0.1",
        "status": status,
        "issuer_module_imported": False,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "checks": checks,
        "recomputed": {
            "n_candidates": len(candidate_ids),
            "n_competition_sets": len(competition_sets),
            "n_independent": len(independents),
            "n_unresolved": len(unresolved),
            "domain_verdict": verdict["domain_verdict"],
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
    print(json.dumps({"status": report["status"], "n_checks": report["n_checks"], "n_pass": report["n_pass"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
