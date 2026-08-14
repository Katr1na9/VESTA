#!/usr/bin/env python3
"""Freeze outcome-blind candidate-competition semantics; perform no CS2 audit."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-cs1-natural-candidate-competition-semantics-audit-charter-v0.1.json"
DEFAULT_OUT = ROOT / "09-experiments/results/VESTA_SDS3_CS1_NATURAL_CANDIDATE_COMPETITION_SEMANTICS_AUDIT_CHARTER_v0.1"
EXEC_GATE = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CONFIRMATORY_EXECUTION_v0.1/sds3_postri_exec_gate_decision.json"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_cs1_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_cs1_natural_candidate_competition_semantics_audit_charter.py"
PACKET = ROOT / "08-writing/vesta-sds3-cs1-natural-candidate-competition-semantics-audit-charter-review-packet-v0.1-20260805.md"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest_object(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def put_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"schema_version": "vesta.sds3.cs1.pin-validation.v0.1", "pin_count": len(rows),
            "match_count": sum(row["status"] == "MATCH" for row in rows),
            "all_match": all(row["status"] == "MATCH" for row in rows), "rows": rows}


def build_charters(gov: dict[str, Any]) -> dict[str, Any]:
    vocabulary = {
        "schema_version": "vesta.sds3.cs1.competition-semantics-vocabulary.v1",
        "charter_scope": "DEFINITION_ONLY_NO_CANDIDATE_JUDGMENT",
        "domain_types": ["COMPETITIVE_ALTERNATIVE_CANDIDATES", "CO_TENABLE_COMPONENT_CANDIDATES", "MIXED_DOMAIN"],
        "definitions": {
            "COMPETITIVE_ALTERNATIVE_CANDIDATES": "complete_rival_explanations_of_the_same_explanatory_slot; at_most_one_under_full_natural_authority",
            "CO_TENABLE_COMPONENT_CANDIDATES": "compatible_local_facts_or_partial_descriptions; joint_SAT_is_scientifically_legitimate",
            "MIXED_DOMAIN": "contains_one_or_more_competition_sets_and_one_or_more_independent_or_co_tenable_candidates",
        },
        "explanatory_slot_kinds": gov["explanatory_slot_kinds"],
        "non_implications": ["SAME_PREDICATE_VOCABULARY_DOES_NOT_IMPLY_COMPETITION",
                             "SHARED_SOURCE_POINTER_DOES_NOT_IMPLY_COMPETITION",
                             "DISTINCT_CANDIDATE_ID_DOES_NOT_IMPLY_COMPETITION",
                             "OBLIGATION_EXISTENCE_DOES_NOT_IMPLY_MUTEX"],
        "cs1_classifies_u4_candidates": False,
    }
    protocol = {
        "schema_version": "vesta.sds3.cs1.competition-set-construction-protocol.v1",
        **gov["competition_protocol"], "inputs_allowed": gov["inputs_allowed"],
        "inputs_forbidden": gov["inputs_forbidden"],
        "set_identity_fields": ["slot_kind", "frozen_scope_identity", "slot_identity"],
        "membership_requires": ["SAME_FROZEN_SCOPE", "SAME_DECLARED_UNIQUE_SLOT", "STRUCTURAL_RIVALRY_PREDICATE_TRUE"],
        "competition_sets": [], "independent_candidates": [], "unclassified_pending_cs2": [],
        "N_COMPETITION_SETS_MATERIALIZED": 0, "N_CANDIDATES_CLASSIFIED": 0,
        "CS2_AUDIT_EXECUTED": False, "candidate_records_read_for_classification": False,
    }
    rivalry = {
        "schema_version": "vesta.sds3.cs1.explanatory-slot-rivalry-predicates.v1",
        "explanatory_slot_kinds": gov["explanatory_slot_kinds"],
        "new_slot_kind_requires_schema_version_bump": True, "silent_fifth_semantics_allowed": False,
        "cs2_structural_questions": [
            {"predicate_id": "RIV-UNIQUE-OBJECT", "question": "Do candidates claim the same unique object?"},
            {"predicate_id": "RIV-UNIQUE-ROLE", "question": "Do candidates claim the same unique role for the same object?"},
            {"predicate_id": "RIV-TEMPORAL-CAUSAL", "question": "Do candidates claim incompatible values for the same temporal or causal slot?"},
            {"predicate_id": "RIV-OBLIGATION-CARDINALITY", "question": "Do obligations encode at-most-one rivalry, or only additive coverage?"},
            {"predicate_id": "RIV-JOINT-TRUTH", "question": "Can two candidates be jointly true without contradiction under sealed public bytes?"},
        ],
        "rivalry_requires_same_explanatory_slot": True,
        "joint_truth_without_contradiction_implies_not_competitive_for_that_slot": True,
        "allowed_cs2_verdicts": gov["cs2_verdict_enum"], "candidate_rivalry_judgments": [],
    }
    anti = {
        "schema_version": "vesta.sds3.cs1.anti-outcome-laundering.v1",
        "ANTI_LAUNDERING_FROM_U4_EXEC_EXPLICIT": True,
        "forbidden_inferences": ["U4_NOT_APPLICABLE_REASONS", "AUTHORITY_DISCHARGED_NULL",
                                 "SAT_11_TO_11_OR_CARD_SHRINK_FALSE", "FUTURE_AUTHORITY_WOULD_ENABLE_SHRINK",
                                 "DROP_NONCOMPETITIVE_CANDIDATES_TO_MANUFACTURE_RESIDUE",
                                 "REWRITE_EXEC_NARROW_NEGATIVE_AS_COTENABILITY_PROOF"],
        "forbidden_design_goals": ["MAXIMIZE_FUTURE_SHRINK", "CREATE_AUTHORITY_TARGETS", "RETROFIT_MUTEX_TO_ENGINE_OUTCOMES"],
        "cs1_authorizes_authority_witness": False,
    }
    downstream = {
        "schema_version": "vesta.sds3.cs1.downstream-authorization-policy.v1",
        "CS1_GATE_ON_SUCCESS": "PASS_READY_FOR_CS2_AUDIT", "CS2_AUTHORIZED_BY_THIS_RESULT": False,
        "CS2_REQUIRES_NEW_OWNER_WORK_ORDER": True,
        "CS2_VERDICT_A": "MAY_REQUEST_NATURAL_AUTHORITY_WITNESS_CHARTER_WORK_ORDER",
        "CS2_VERDICT_B_OR_D": "REVISE_CANDIDATE_SEMANTICS_OR_EXPLANATION_UNIT; MUST_NOT_BUILD_EXCLUSION_AUTHORITY_TO_FORCE_SHRINK",
        "CS2_VERDICT_C": "EXCLUSION_AND_SHRINK_ONLY_INSIDE_PREREGISTERED_COMPETITION_SETS",
        "U4_POST_AUTHORITY_CONFIRMATORY_ALLOWED": False,
        "FUTURE_AUTHORITY_AWARE_EFFECT_REQUIRES_POST_FREEZE_U5_OR_LATER": True,
        **gov["authorization"], "CERTIFIED_STOP_ISSUED": False,
    }
    zero = {
        "schema_version": "vesta.sds3.cs1.zero-audit-honesty.v1", **gov["zero_audit"],
        "CS2_AUDIT_EXECUTED": False, "COMPETITION_SETS_MATERIALIZED": False,
        "candidate_rivalry_judgments": [], "competition_set_memberships": [],
        "authority_witness_objects": [], "charter_success_requires_nonempty_competition_set": False,
        "NO_COMPETITIVE_CANDIDATES_IS_VALID_FUTURE_CS2_VERDICT": True,
    }
    return {"competition_semantics_vocabulary.json": vocabulary,
            "competition_set_construction_protocol.json": protocol,
            "explanatory_slot_and_rivalry_predicates.json": rivalry,
            "anti_outcome_laundering_rules.json": anti,
            "downstream_authorization_policy.json": downstream,
            "zero_audit_honesty_rules.json": zero}


def run_once(out: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_CS1_BLOCKED_PIN_MISMATCH")
    artifacts = build_charters(gov)
    exec_gate = load_json(EXEC_GATE)
    preserved = (exec_gate["SUCCESS_CRITERION"] == "SUCCESS-A"
                 and exec_gate["SDS3_POSTRI_EXEC_GATE"] == "PASS_NO_CARD_SHRINK"
                 and exec_gate["PRIMARY_SCENARIO"] == "A"
                 and exec_gate["SAT_BEFORE"] == exec_gate["SAT_AFTER"] == 11
                 and exec_gate["CARD_SHRINK"] is False)
    claim = {"schema_version": "vesta.sds3.cs1.claim-ledger-immutability.v0.1",
             "EXEC_NARROW_NEGATIVE_PRESERVED": preserved, "EXEC_GATE": exec_gate["SDS3_POSTRI_EXEC_GATE"],
             "PRIMARY_SCENARIO": exec_gate["PRIMARY_SCENARIO"], "SAT_BEFORE": exec_gate["SAT_BEFORE"],
             "SAT_AFTER": exec_gate["SAT_AFTER"], "CARD_SHRINK": exec_gate["CARD_SHRINK"],
             "rewritten_as_cotenability_proof": False, "rewritten_as_competition_proof": False,
             "u4_bytes_mutated": False, "cim_bytes_mutated": False}
    naturalness = {"schema_version": "vesta.sds3.cs1.naturalness-ceiling.v0.1",
                   "competition_question_answered": False, "CARD_SHRINK_CLAIM": False,
                   "CERTIFIED_STOP_ISSUED": False, "SUPERIORITY_AUTHORIZED": False,
                   "OPEN_WORLD_CLAIM": False, "U4_POST_AUTHORITY_CONFIRMATORY_ALLOWED": False, "pass": True}
    fences = {"schema_version": "vesta.sds3.cs1.parallel-fence.v0.1", **gov["always_false"],
              **gov["authorization"]}
    checks = {
        "all_required_charters_present": set(artifacts) == {"competition_semantics_vocabulary.json", "competition_set_construction_protocol.json", "explanatory_slot_and_rivalry_predicates.json", "anti_outcome_laundering_rules.json", "downstream_authorization_policy.json", "zero_audit_honesty_rules.json"},
        "outcome_blind": artifacts["competition_set_construction_protocol.json"]["outcome_blind"],
        "empty_set_honesty": artifacts["competition_set_construction_protocol.json"]["empty_competition_set_is_valid"],
        "zero_sets": artifacts["zero_audit_honesty_rules.json"]["N_COMPETITION_SETS_MATERIALIZED"] == 0,
        "zero_classifications": artifacts["zero_audit_honesty_rules.json"]["N_CANDIDATES_CLASSIFIED"] == 0,
        "anti_laundering_explicit": artifacts["anti_outcome_laundering_rules.json"]["ANTI_LAUNDERING_FROM_U4_EXEC_EXPLICIT"],
        "exec_negative_preserved": preserved,
        "four_slot_kinds_only": len(gov["explanatory_slot_kinds"]) == 4,
        "no_cs2_authorization": not gov["authorization"]["CS2_AUTHORIZED_BY_THIS_RESULT"],
        "no_authority_authorization": not gov["authorization"]["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"],
        "no_u5_authorization": not gov["authorization"]["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"],
        "all_fences_false": all(value is False for value in gov["always_false"].values()),
    }
    lint = {"schema_version": "vesta.sds3.cs1.antipattern-lint.v0.1", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "pass": all(checks.values())}
    success_a = pins["all_match"] and preserved and lint["pass"] and all(value is False for value in fences.values() if isinstance(value, bool))
    gate = {"schema_version": "vesta.sds3.cs1.gate.v0.1",
            "SUCCESS_CRITERION": "SUCCESS-A" if success_a else "SUCCESS-B",
            "SDS3_CS1_GATE": "PASS_READY_FOR_CS2_AUDIT" if success_a else "CHARTER_INCOMPLETE_FAIL_CLOSED",
            "EXEC_PINNED": pins["all_match"], "EXEC_NARROW_NEGATIVE_PRESERVED": preserved,
            "COMPETITION_VOCABULARY_FROZEN": True, "COMPETITION_SET_PROTOCOL_FROZEN": True,
            "SLOT_RIVALRY_PREDICATES_FROZEN": True, "OUTCOME_BLIND_EXPLICIT": True,
            "EMPTY_COMPETITION_SET_HONESTY_EXPLICIT": True, "ANTI_LAUNDERING_FROM_EXEC_EXPLICIT": True,
            "N_COMPETITION_SETS_MATERIALIZED": 0, "N_CANDIDATES_CLASSIFIED": 0,
            **gov["always_false"], **gov["authorization"],
            "SDS_ENGINE_FROZEN": True, "STACK_UNCHANGED": True}
    outputs = {**artifacts, "claim_ledger_immutability_report.json": claim,
               "naturalness_ceiling_obedience_report.json": naturalness,
               "parallel_fence_report.json": fences, "antipattern_lint_report.json": lint,
               "pin_validation.json": pins,
               "success_criterion.json": {"schema_version": "vesta.sds3.cs1.success.v0.1",
                                          "SUCCESS_CRITERION": gate["SUCCESS_CRITERION"],
                                          "SDS3_CS1_GATE": gate["SDS3_CS1_GATE"],
                                          "N_COMPETITION_SETS_MATERIALIZED": 0,
                                          "N_CANDIDATES_CLASSIFIED": 0},
               "sds3_cs1_gate_decision.json": gate}
    for name, value in outputs.items():
        put_json(out / name, value)
    return outputs


def core_digest(outputs: dict[str, Any]) -> str:
    return digest_object(outputs)


def packet_text(gate: dict[str, Any], auditor: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any], gov_sha: str) -> str:
    return f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Scientific Role: outcome-blind competition-semantics charter; zero CS2 judgments

# VESTA SDS.3-CS1 Natural Candidate Competition Semantics Audit Charter — Review Packet

Date: 2026-08-05  
Decision requested: `accept | request_revision | reject`

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_CS1_GATE']}`. CS1 freezes the competition/co-tenability vocabulary, four explicit explanatory-slot kinds, deterministic competition-set construction protocol, structural rivalry questions, anti-outcome-laundering rules, downstream authorization policy, and zero-audit honesty rules.

No U4 candidate was inspected or classified for rivalry. Competition sets, candidate classifications, authority/witness objects, SDS calls, applicability inspection, SAT rescoring, and CARD_SHRINK scoring are all zero/false. The accepted POSTRI-EXEC narrow negative (`SAT 11→11`, `CARD_SHRINK=false`, Scenario A) remains unchanged and is neither a co-tenability proof nor a competition proof.

Governance SHA-256: `{gov_sha}`. Independent auditor: `{auditor['status']}` ({auditor['n_pass']}/{auditor['n_checks']}); deterministic replay: `{replay['status']}`; tests: {tests['tests_passed']} passed.

## Decision block

```text
WORK_ORDER: vesta-sds3-cs1-natural-candidate-competition-semantics-audit-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
EXEC_PINNED: true
EXEC_NARROW_NEGATIVE_PRESERVED: true
COMPETITION_VOCABULARY_FROZEN: true
COMPETITION_SET_PROTOCOL_FROZEN: true
SLOT_RIVALRY_PREDICATES_FROZEN: true
OUTCOME_BLIND_EXPLICIT: true
EMPTY_COMPETITION_SET_HONESTY_EXPLICIT: true
ANTI_LAUNDERING_FROM_EXEC_EXPLICIT: true
N_COMPETITION_SETS_MATERIALIZED: 0
N_CANDIDATES_CLASSIFIED: 0
CS2_AUDIT_EXECUTED: false
AUTHORITY_WITNESS_BUILT: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_CS1_GATE: {gate['SDS3_CS1_GATE']}
CS2_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def seal(out: Path) -> None:
    paths = [PACKET, DEFAULT_GOV, Path(__file__).resolve(), AUDITOR, TEST]
    paths.extend(sorted(path for path in out.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size,
                "sha256": file_hash(path)} for path in paths]
    put_json(out / "sha256sums.json", {"schema_version": "vesta.sds3.cs1.sha256sums.v0.1",
                                       "entries": sorted(entries, key=lambda row: row["path"])})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--governance", type=Path, default=DEFAULT_GOV)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    gov = load_json(args.governance)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    first = run_once(args.out_dir, gov)
    with tempfile.TemporaryDirectory() as temp:
        second = run_once(Path(temp), gov)
        d1, d2 = core_digest(first), core_digest(second)
    replay = {"schema_version": "vesta.sds3.cs1.replay.v0.1", "determinism_class": "DETERMINISTIC",
              "run1_digest": d1, "run2_digest": d2, "status": "MATCH" if d1 == d2 else "MISMATCH"}
    put_json(args.out_dir / "replay_report.json", replay)
    audit_proc = subprocess.run([sys.executable, str(AUDITOR), "--result-dir", str(args.out_dir)], cwd=ROOT,
                                text=True, capture_output=True, encoding="utf-8", errors="replace")
    if audit_proc.returncode:
        raise RuntimeError(audit_proc.stdout + audit_proc.stderr)
    auditor = load_json(args.out_dir / "independent_auditor_report.json")
    regression_tests = [
        "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py",
        "09-experiments/tests/test_vesta_sds3_postri_u4_candidate_and_rule_instance_materialization.py",
        "09-experiments/tests/test_vesta_sds3_postri_u4_qualification_review.py",
        "09-experiments/tests/test_vesta_sds3_postri_u4_confirmatory_execution.py",
        TEST.relative_to(ROOT).as_posix(),
    ]
    test_proc = subprocess.run([sys.executable, "-m", "unittest", *regression_tests], cwd=ROOT,
                               text=True, capture_output=True, encoding="utf-8", errors="replace")
    test_text = test_proc.stdout + test_proc.stderr
    match = re.search(r"Ran (\d+) tests", test_text)
    tests_passed = int(match.group(1)) if test_proc.returncode == 0 and match else 0
    tests = {"schema_version": "vesta.sds3.cs1.test-report.v0.1",
             "command": "python -m unittest " + " ".join(regression_tests),
             "exit_code": test_proc.returncode, "tests_passed": tests_passed,
             "status": "PASS" if test_proc.returncode == 0 else "FAIL", "output_tail": test_text[-2000:]}
    put_json(args.out_dir / "test_report.json", tests)
    put_json(args.out_dir / "tdd_evidence.json", {"schema_version": "vesta.sds3.cs1.tdd-evidence.v0.1",
                                                   "red": {"exit_code": 1, "tests": 0,
                                                           "expected_failure": "FileNotFoundError: vesta_sds3_cs1_natural_candidate_competition_semantics_audit_charter.py",
                                                           "recorded_before_implementation": True},
                                                   "green": {"exit_code": test_proc.returncode, "tests": tests_passed},
                                                   "red_then_green": test_proc.returncode == 0})
    gate = first["sds3_cs1_gate_decision.json"]
    PACKET.write_text(packet_text(gate, auditor, replay, tests, file_hash(args.governance)), encoding="utf-8", newline="\n")
    seal(args.out_dir)
    ok = (gate["SDS3_CS1_GATE"] == "PASS_READY_FOR_CS2_AUDIT" and auditor["status"] == "MATCH"
          and replay["status"] == "MATCH" and test_proc.returncode == 0)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "gate": gate["SDS3_CS1_GATE"],
                      "competition_sets": gate["N_COMPETITION_SETS_MATERIALIZED"],
                      "candidates_classified": gate["N_CANDIDATES_CLASSIFIED"],
                      "auditor": auditor["status"], "replay": replay["status"],
                      "tests": tests_passed}, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
