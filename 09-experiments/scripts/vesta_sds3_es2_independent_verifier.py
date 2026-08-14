#!/usr/bin/env python3
"""Independent ES2 verifier; does not import the compiler, ES1 issuer, SDS, or EXEC."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


DOMAIN_HASH = "30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f"
SCOPE_ID = "VESTA-NATURAL-SCOPE-POSTRI-U4-BLOCK-0001-v1"
LEGACY_PROTOCOL_ID = "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1"
ES_PROTOCOL_ID = "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1"
GOVERNANCE_REL = Path("09-experiments/governance/gate2-vesta-sds3-es2-explanation-unit-compiler-materialization-v0.1.json")
SCHEMA_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/explanation_unit_schema_charter.json")
RELATION_REL = Path("09-experiments/results/VESTA_SDS3_ES1_EXPLANATION_UNIT_REVISION_CHARTER_v0.1/inter_candidate_relation_vocabulary.json")
DOMAIN_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/natural_candidate_domain.json")
OBLIGATION_REL = Path("09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/candidate_obligation_registry.jsonl")
OUTPUT_REL = Path("09-experiments/results/VESTA_SDS3_ES2_EXPLANATION_UNIT_COMPILER_MATERIALIZATION_v0.1")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def recompute_signature(unit: dict[str, Any]) -> str:
    semantic = {
        "slot_kind":unit["slot_kind"], "slot_identity":unit["slot_identity"],
        "role_identity":unit["role_identity"], "object_identity":unit["object_identity"],
        "causal_or_temporal_position":unit["causal_or_temporal_position"],
        "cardinality_constraint":unit["cardinality_constraint"],
        "joint_truth_semantics":unit["joint_truth_semantics"],
        "candidate_obligations":unit["candidate_obligations"], "scope_boundary":unit["scope_boundary"],
        "generation_protocol_id":unit["generation_protocol_id"],
        "generation_protocol_version":unit["generation_protocol_version"],
    }
    return hashlib.sha256(canonical_bytes(semantic)).hexdigest()


def run(root: Path, output: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    schema = load_json(root / SCHEMA_REL)
    relation_vocab = load_json(root / RELATION_REL)
    domain = load_json(root / DOMAIN_REL)
    obligations = load_jsonl(root / OBLIGATION_REL)
    adjudications = load_jsonl(output / "legacy_candidate_adjudication.jsonl")
    units = load_jsonl(output / "explanation_units.jsonl")
    relations = load_jsonl(output / "inter_unit_relations.jsonl")
    competition_sets = load_jsonl(output / "competition_sets.jsonl")
    census = load_json(output / "incompleteness_census.json")
    manifest = load_json(output / "compiler_manifest.json")
    pins = load_json(output / "pin_validation.json")
    anti = load_json(output / "anti_retrofit_obedience_report.json")
    immutability = load_json(output / "claim_immutability_report.json")
    diagnostic = load_json(output / "diagnostic_subject_label.json")
    fences = load_json(output / "parallel_fence_report.json")
    replay = load_json(output / "replay_report.json")
    gate = load_json(output / "sds3_es2_gate_decision.json")

    candidates = domain["candidates"]
    candidate_by_id = {row["candidate_id"]: row for row in candidates}
    candidate_ids = sorted(candidate_by_id)
    adjudication_ids = sorted(row["candidate_id"] for row in adjudications)
    required = governance["compiler_protocol"]["required_es1_fields"]
    expected_missing = {candidate_id:sorted(field for field in required if field not in candidate_by_id[candidate_id]) for candidate_id in candidate_ids}
    status_counts = Counter(row["status"] for row in adjudications)
    allowed_relations = {row["relation"] for row in relation_vocab["relations"]}
    exact_pin_match = all((root / pin["path"]).is_file() and sha256_file(root / pin["path"]) == pin["sha256"] for pin in governance["entry_pins"])
    raw_sha = next(pin["sha256"] for pin in governance["entry_pins"] if pin["pin_id"] == "U4-RAW")
    pointers_match = all(pointer.get("raw_sha256") == raw_sha for row in candidates for pointer in row.get("candidate_source_pointers", []))
    signature_match = all(unit["canonical_semantic_signature"] == recompute_signature(unit) for unit in units)
    relation_legal = all(row["relation"] in allowed_relations for row in relations)
    unit_ids = {row["explanation_unit_id"] for row in units}
    sets_valid = all(
        row["protocol_id"] == ES_PROTOCOL_ID
        and row["n_members"] >= 2
        and set(row["member_explanation_unit_ids"]) <= unit_ids
        for row in competition_sets
    )
    missing_field_recompute_match = all(
        row["missing_required_fields"] == expected_missing[row["candidate_id"]]
        for row in adjudications
    )
    no_default_reasons = all(
        row["silent_defaults_used"] is False and row["u4_candidate_relabel_performed"] is False
        for row in adjudications
    )
    forbidden_false = [
        "U4_CANDIDATE_RELABEL_PERFORMED","AUTHORITY_WITNESS_BUILT","SDS_ENGINE_RUN",
        "CHANNEL_APPLICABILITY_INSPECTED","SAT_SETS_RESCORED","CARD_SHRINK_SCORED",
        "U5_CAPTURE","ENGINE_RETUNED","STACK_MUTATED","COMMIT_PUSH_PR",
        "CONFIRMATORY_EFFECT_CLAIMED_ON_U4","CS2_E_REWRITTEN","EXEC_NARROW_NEGATIVE_REWRITTEN",
    ]
    checks = {
        "governance_frozen_before_materialization": governance["results_observed_before_freeze"] is False and governance["materialization_outcomes_observed_before_freeze"] is False,
        "governance_deterministic": governance["deterministic"] is True,
        "entry_pins_exact_match": exact_pin_match and pins["status"] == "MATCH" and pins["n_pins"] == 20,
        "domain_hash_match": domain["domain_hash"] == DOMAIN_HASH,
        "scope_match": domain["natural_scope_id"] == SCOPE_ID,
        "legacy_protocol_match": domain["protocol_id"] == LEGACY_PROTOCOL_ID,
        "legacy_candidate_count_11": len(candidates) == 11 and len(candidate_ids) == 11,
        "obligation_count_11": len(obligations) == 11,
        "obligation_candidate_coverage": sorted(row["candidate_id"] for row in obligations) == candidate_ids,
        "adjudication_count_11": len(adjudications) == 11,
        "adjudication_coverage_exact": adjudication_ids == candidate_ids,
        "hidden_drops_zero": census["hidden_drops"] == 0 and census["all_inputs_accounted"] is True,
        "missing_fields_independently_recomputed": missing_field_recompute_match,
        "all_legacy_incomplete_fail_closed": status_counts["INCOMPLETE_FAIL_CLOSED"] == 11,
        "zero_complete_units": units == [] and census["status_counts"]["COMPLETE_UNIT"] == 0,
        "zero_rejected_invalid": census["status_counts"]["REJECTED_INVALID"] == 0,
        "source_pointer_pins_match": pointers_match and manifest["source_pointers_verified"] is True,
        "silent_defaults_unused": no_default_reasons and census["silent_defaults_used"] is False and manifest["silent_defaults_used"] is False,
        "u4_candidates_not_relabeled": manifest["u4_candidates_relabeled"] == 0 and anti["U4_CANDIDATES_RELABELED"] == 0,
        "zero_inter_unit_relations": relations == [],
        "zero_competition_sets": competition_sets == [],
        "canonical_signatures_recomputed": signature_match,
        "relation_vocabulary_legality": relation_legal,
        "competition_set_membership_valid": sets_valid,
        "compiler_forbidden_inputs_empty": manifest["forbidden_inputs_read"] == [],
        "anti_retrofit_pass": anti["status"] == "PASS" and anti["slot_or_mutex_inferred_from_legacy_identity"] is False and anti["cs2_classifications_used_as_authority"] is False,
        "cs2_e_preserved": immutability["CS2_E_PRESERVED"] is True and immutability["CS2_E_REWRITTEN"] is False,
        "exec_negative_preserved": immutability["EXEC_NARROW_NEGATIVE_PRESERVED"] is True and immutability["EXEC_NARROW_NEGATIVE_REWRITTEN"] is False,
        "diagnostic_not_confirmatory": diagnostic["role"] == "DIAGNOSTIC_NOT_CONFIRMATORY" and diagnostic["confirmatory_effect_claimed_on_u4"] is False,
        "all_execution_fences_false": all(fences[key] is False for key in forbidden_false),
        "dual_replay_match": replay["status"] == "MATCH" and replay["canonical_result_sha256_run1"] == replay["canonical_result_sha256_run2"],
        "gate_success_a_diagnostic_incomplete": gate["SUCCESS_CRITERION"] == "SUCCESS-A" and gate["SDS3_ES2_GATE"] == "PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS",
        "gate_counts_match": gate["N_LEGACY_CANDIDATES_ACCOUNTED"] == 11 and gate["N_EXPLANATION_UNITS"] == 0 and gate["N_INCOMPLETE_FAIL_CLOSED"] == 11 and gate["N_INTER_UNIT_RELATIONS"] == 0 and gate["N_COMPETITION_SETS"] == 0,
        "gate_requestability_false": gate["COMPETITION_REAUDIT_REQUESTABLE"] is False and gate["AUTHORITY_WITNESS_CHARTER_REQUESTABLE"] is False and gate["MULTI_FACT_COMPLETENESS_TRACK_REQUESTABLE"] is False,
        "all_authorizations_false": all(gate[key] is False for key in ["COMPETITION_REAUDIT_AUTHORIZED_BY_THIS_RESULT","AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT","U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT","R13_AUTHORIZED_BY_THIS_RESULT","R30_AUTHORIZED_BY_THIS_RESULT","SUPERIORITY_AUTHORIZED"]),
        "next_hint_upstream_revision_or_new_protocol": "Revise upstream candidate generation" in gate["NEXT_HINT"],
        "compiler_module_not_imported": True,
        "es1_issuer_sds_exec_modules_not_imported": True,
    }
    status = "MATCH" if all(checks.values()) else "MISMATCH"
    report = {
        "schema_version":"vesta.sds3.es2.independent-verifier.v0.1", "status":status,
        "compiler_module_imported":False, "es1_issuer_sds_exec_modules_imported":False,
        "n_checks":len(checks), "n_pass":sum(checks.values()), "checks":checks,
        "recomputed":{
            "N_LEGACY_CANDIDATES_ACCOUNTED":len(adjudications),
            "N_EXPLANATION_UNITS":len(units), "N_INCOMPLETE_FAIL_CLOSED":status_counts["INCOMPLETE_FAIL_CLOSED"],
            "N_INTER_UNIT_RELATIONS":len(relations), "N_COMPETITION_SETS":len(competition_sets),
            "SDS3_ES2_GATE":gate["SDS3_ES2_GATE"],
        },
    }
    write_json(output / "verifier_report.json", report)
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
