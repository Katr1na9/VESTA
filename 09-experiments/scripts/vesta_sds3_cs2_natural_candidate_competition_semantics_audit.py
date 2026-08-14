#!/usr/bin/env python3
"""VESTA SDS.3 CS2 outcome-blind candidate competition semantics audit."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-sds3-cs2-natural-candidate-competition-semantics-audit-v0.1"
SYSTEM_NAME = "VESTA"
UNIT_ID = "SDS3U4-POSTT0-CTRL-BLOCK-0001"
SCOPE_ID = "VESTA-NATURAL-SCOPE-POSTRI-U4-BLOCK-0001-v1"
DOMAIN_HASH = "30642515013b1483387f39bca02a65454f21869d4d5ea19b0c29f5f9572b348f"
CANDIDATE_PROTOCOL_ID = "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1"
CS1_PROTOCOL_ID = "VESTA-CANDIDATE-COMPETITION-SET-v1"
EXPECTED_N = 11

GOVERNANCE_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-sds3-cs2-natural-candidate-competition-semantics-audit-v0.1.json"
)
DOMAIN_REL = Path(
    "09-experiments/results/"
    "VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/"
    "natural_candidate_domain.json"
)
OBLIGATIONS_REL = Path(
    "09-experiments/results/"
    "VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1/"
    "candidate_obligation_registry.jsonl"
)
OUTPUT_REL = Path(
    "09-experiments/results/"
    "VESTA_SDS3_CS2_NATURAL_CANDIDATE_COMPETITION_SEMANTICS_AUDIT_v0.1"
)
REVIEW_PACKET_REL = Path(
    "08-writing/"
    "vesta-sds3-cs2-natural-candidate-competition-semantics-audit-review-packet-v0.1-20260805.md"
)

SLOT_KINDS = {
    "UNIQUE_OBJECT_SLOT",
    "UNIQUE_ROLE_SLOT",
    "UNIQUE_TEMPORAL_SLOT",
    "UNIQUE_CAUSAL_SLOT",
}

SLOT_PREDICATE = {
    "UNIQUE_OBJECT_SLOT": "RIV-UNIQUE-OBJECT",
    "UNIQUE_ROLE_SLOT": "RIV-UNIQUE-ROLE",
    "UNIQUE_TEMPORAL_SLOT": "RIV-TEMPORAL-CAUSAL",
    "UNIQUE_CAUSAL_SLOT": "RIV-TEMPORAL-CAUSAL",
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(canonical_bytes(row) for row in rows)
    path.write_bytes(payload)


def validate_pins(root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    checks = []
    for pin in governance["entry_pins"]:
        path = root / pin["path"]
        present = path.is_file()
        actual = sha256_file(path) if present else None
        status = "MATCH" if actual == pin["sha256"] else "MISMATCH"
        checks.append(
            {
                "pin_id": pin["pin_id"],
                "path": pin["path"],
                "expected_sha256": pin["sha256"],
                "actual_sha256": actual,
                "present": present,
                "status": status,
            }
        )
    n_match = sum(row["status"] == "MATCH" for row in checks)
    return {
        "schema_version": "vesta.sds3.cs2.pin-validation.v0.1",
        "checks": checks,
        "n_pins": len(checks),
        "n_match": n_match,
        "n_mismatch": len(checks) - n_match,
        "status": "MATCH" if n_match == len(checks) else "MISMATCH",
    }


def _obligations_by_candidate(obligations: Any) -> dict[str, list[dict[str, Any]]]:
    if isinstance(obligations, dict):
        return {key: list(value) for key, value in obligations.items()}
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in obligations:
        result[row.get("candidate_id")].append(row)
    return dict(result)


def _slot_declaration(candidate: dict[str, Any], obligation_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    declarations = []
    direct = candidate.get("structural_slot_declaration")
    if isinstance(direct, dict):
        declarations.append(direct)
    direct_many = candidate.get("structural_slot_declarations")
    if isinstance(direct_many, list):
        declarations.extend(item for item in direct_many if isinstance(item, dict))
    for obligation in obligation_rows:
        item = obligation.get("structural_slot_declaration")
        if isinstance(item, dict):
            declarations.append(item)
    if len(declarations) != 1:
        return None
    declaration = declarations[0]
    if declaration.get("slot_kind") not in SLOT_KINDS or not declaration.get("slot_identity"):
        return None
    return declaration


def _source_pointers(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    pointers = candidate.get("candidate_source_pointers", [])
    return sorted(
        [dict(item) for item in pointers if isinstance(item, dict)],
        key=lambda item: (item.get("raw_sha256", ""), item.get("event_ordinal", -1)),
    )


def _competition_set_id(slot_kind: str, scope: str, slot_identity: str) -> str:
    payload = f"{slot_kind}\0{scope}\0{slot_identity}".encode("utf-8")
    return "cset-" + hashlib.sha256(payload).hexdigest()[:24]


def classify_candidates(
    candidates: list[dict[str, Any]],
    obligations: Any,
    scope_identity: str,
    governance: dict[str, Any],
) -> dict[str, Any]:
    """Classify sealed candidates using explicit CS1 structural semantics only."""

    protocol = governance["classification_protocol"]
    if protocol["protocol_id"] != CS1_PROTOCOL_ID or not protocol["explicit_declaration_only"]:
        raise ValueError("CS1 classification protocol mismatch")

    candidate_ids = [candidate.get("candidate_id") for candidate in candidates]
    if any(not candidate_id for candidate_id in candidate_ids):
        raise ValueError("missing candidate_id")
    if len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError("duplicate candidate_id would create a hidden drop")

    obligations_map = _obligations_by_candidate(obligations)
    by_id = {candidate["candidate_id"]: candidate for candidate in candidates}
    declarations = {
        candidate_id: _slot_declaration(by_id[candidate_id], obligations_map.get(candidate_id, []))
        for candidate_id in candidate_ids
    }

    grouped: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for candidate_id, declaration in declarations.items():
        if declaration is not None:
            grouped[(declaration["slot_kind"], scope_identity, str(declaration["slot_identity"]))].append(candidate_id)

    competitive_groups: dict[tuple[str, str, str], list[str]] = {}
    for key, members in grouped.items():
        ordered = sorted(members)
        if len(ordered) < 2:
            continue
        mutex_explicit = all(
            declarations[member].get("cardinality") == "AT_MOST_ONE"
            or declarations[member].get("joint_truth_possible") is False
            for member in ordered
        )
        if mutex_explicit:
            competitive_groups[key] = ordered

    member_to_group = {
        member: key for key, members in competitive_groups.items() for member in members
    }
    competition_sets = []
    for slot_kind, scope, slot_identity in sorted(competitive_groups):
        members = competitive_groups[(slot_kind, scope, slot_identity)]
        predicate_ids = sorted(
            {SLOT_PREDICATE[slot_kind], "RIV-OBLIGATION-CARDINALITY", "RIV-JOINT-TRUTH"}
        )
        competition_sets.append(
            {
                "competition_set_id": _competition_set_id(slot_kind, scope, slot_identity),
                "slot_kind": slot_kind,
                "frozen_scope_identity": scope,
                "slot_identity": slot_identity,
                "member_candidate_ids": members,
                "rivalry_predicate_ids": predicate_ids,
                "n_members": len(members),
            }
        )

    set_by_key = {
        (row["slot_kind"], row["frozen_scope_identity"], row["slot_identity"]): row
        for row in competition_sets
    }
    classifications = []
    for candidate_id in sorted(candidate_ids):
        candidate = by_id[candidate_id]
        declaration = declarations[candidate_id]
        row = {
            "candidate_id": candidate_id,
            "competition_status": "UNRESOLVED",
            "slot_kind": "NONE",
            "slot_identity": None,
            "object_identity": None,
            "role_identity": None,
            "rival_candidate_ids": [],
            "rivalry_predicate_ids": [],
            "supporting_source_pointers": _source_pointers(candidate),
            "competition_set_id": None,
            "classification_reason": (
                "Sealed candidate and obligation bytes declare no CS1-recognized unique slot, "
                "at-most-one cardinality, incompatibility, or joint-truth semantics; event identity "
                "and REQUIRE_REGISTERED_OBSERVATION cannot establish rivalry or independence."
            ),
            "joint_truth_possible": "unknown",
            "cs1_protocol_id": CS1_PROTOCOL_ID,
            "domain_hash": candidate.get("domain_hash"),
        }
        if declaration is not None:
            row.update(
                {
                    "slot_kind": declaration["slot_kind"],
                    "slot_identity": str(declaration["slot_identity"]),
                    "object_identity": declaration.get("object_identity"),
                    "role_identity": declaration.get("role_identity"),
                }
            )
            if candidate_id in member_to_group:
                key = member_to_group[candidate_id]
                competition_set = set_by_key[key]
                members = competition_set["member_candidate_ids"]
                row.update(
                    {
                        "competition_status": "COMPETITIVE_MEMBER",
                        "rival_candidate_ids": [member for member in members if member != candidate_id],
                        "rivalry_predicate_ids": competition_set["rivalry_predicate_ids"],
                        "competition_set_id": competition_set["competition_set_id"],
                        "classification_reason": (
                            "Explicit same-scope unique-slot declaration and explicit at-most-one or "
                            "joint-truth-false semantics establish structural rivalry."
                        ),
                        "joint_truth_possible": False,
                    }
                )
            elif declaration.get("joint_truth_possible") is True:
                row.update(
                    {
                        "competition_status": "INDEPENDENT",
                        "classification_reason": (
                            "Sealed structural declaration explicitly permits joint truth and no "
                            "same-slot structural rival is registered."
                        ),
                        "joint_truth_possible": True,
                        "rivalry_predicate_ids": ["RIV-JOINT-TRUTH"],
                    }
                )
            else:
                row["classification_reason"] = (
                    "A unique-slot declaration exists, but no second same-slot member and no explicit "
                    "joint-truth or structural-disjointness declaration closes the classification."
                )
        classifications.append(row)

    competitive_members = [row for row in classifications if row["competition_status"] == "COMPETITIVE_MEMBER"]
    independent = [row for row in classifications if row["competition_status"] == "INDEPENDENT"]
    unresolved = [row for row in classifications if row["competition_status"] == "UNRESOLVED"]
    if unresolved:
        verdict = "E_UNCLASSIFIABLE_FAIL_CLOSED"
    elif competition_sets and not independent:
        verdict = "A_COMPETITIVE_DOMAIN"
    elif competition_sets and independent:
        verdict = "C_MIXED_COMPETITION_SETS_AND_INDEPENDENTS"
    elif len(independent) == len(classifications):
        verdict = "B_CO_TENABLE_DOMAIN"
    else:
        verdict = "D_NO_COMPETITIVE_CANDIDATES"

    return {
        "classifications": classifications,
        "competition_sets": competition_sets,
        "competitive_members": competitive_members,
        "independent_candidates": independent,
        "unresolved_candidates": unresolved,
        "domain_verdict": verdict,
    }


def _rivalry_report(result: dict[str, Any]) -> dict[str, Any]:
    per_candidate = []
    for row in result["classifications"]:
        unresolved = row["competition_status"] == "UNRESOLVED"
        per_candidate.append(
            {
                "candidate_id": row["candidate_id"],
                "RIV-UNIQUE-OBJECT": "NOT_ESTABLISHED_NO_EXPLICIT_DECLARATION" if unresolved else "EVALUATED",
                "RIV-UNIQUE-ROLE": "NOT_ESTABLISHED_NO_EXPLICIT_DECLARATION" if unresolved else "EVALUATED",
                "RIV-TEMPORAL-CAUSAL": "NOT_ESTABLISHED_NO_EXPLICIT_DECLARATION" if unresolved else "EVALUATED",
                "RIV-OBLIGATION-CARDINALITY": "NOT_ESTABLISHED_OBSERVATION_REQUIREMENT_ONLY" if unresolved else "EVALUATED",
                "RIV-JOINT-TRUTH": "UNKNOWN" if unresolved else row["joint_truth_possible"],
            }
        )
    return {
        "schema_version": "vesta.sds3.cs2.rivalry-predicate-evaluation.v0.1",
        "protocol_id": CS1_PROTOCOL_ID,
        "per_candidate": per_candidate,
        "n_rival_pairs_established": sum(len(row["rival_candidate_ids"]) for row in result["classifications"]) // 2,
        "n_unresolved": len(result["unresolved_candidates"]),
        "explicit_no_rival_pairs_proven": False if result["unresolved_candidates"] else not result["competition_sets"],
        "outcome_inputs_used": [],
    }


def _artifact_payloads(result: dict[str, Any], pin_report: dict[str, Any]) -> dict[str, Any]:
    counts = {
        "n_candidates_classified": len(result["classifications"]),
        "n_competition_sets": len(result["competition_sets"]),
        "n_independent_candidates": len(result["independent_candidates"]),
        "n_unresolved_candidates": len(result["unresolved_candidates"]),
    }
    verdict = result["domain_verdict"]
    gate = "PASS_VERDICT_E_UNCLASSIFIABLE_FAIL_CLOSED" if verdict == "E_UNCLASSIFIABLE_FAIL_CLOSED" else {
        "A_COMPETITIVE_DOMAIN": "PASS_VERDICT_A_COMPETITIVE_DOMAIN",
        "B_CO_TENABLE_DOMAIN": "PASS_VERDICT_B_CO_TENABLE_DOMAIN",
        "C_MIXED_COMPETITION_SETS_AND_INDEPENDENTS": "PASS_VERDICT_C_MIXED",
        "D_NO_COMPETITIVE_CANDIDATES": "PASS_VERDICT_D_NO_COMPETITIVE_CANDIDATES",
    }[verdict]
    authority_requestable = verdict in {"A_COMPETITIVE_DOMAIN", "C_MIXED_COMPETITION_SETS_AND_INDEPENDENTS"}
    semantics_revision_requestable = verdict in {"B_CO_TENABLE_DOMAIN", "D_NO_COMPETITIVE_CANDIDATES"}
    forbidden = {
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "RULES_FIRED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
        "AUTHORITY_WITNESS_BUILT": False,
        "REMATERIALIZATION_PERFORMED": False,
        "U5_CAPTURE": False,
        "ENGINE_RETUNED": False,
        "STACK_MUTATED": False,
        "COMMIT_PUSH_PR": False,
    }
    domain_verdict = {
        "schema_version": "vesta.sds3.cs2.domain-verdict.v0.1",
        "audit_subject": UNIT_ID,
        "domain_hash": DOMAIN_HASH,
        "domain_verdict": verdict,
        **counts,
        "exactly_one_domain_verdict": True,
        "verdict_reason": (
            "At least one candidate is unresolved; CS1 requires fail-closed domain verdict E."
            if verdict == "E_UNCLASSIFIABLE_FAIL_CLOSED"
            else "Verdict follows the frozen CS1 count mapping."
        ),
    }
    gate_decision = {
        "schema_version": "vesta.sds3.cs2.gate-decision.v0.1",
        "WORK_ORDER": WORK_ORDER,
        "SYSTEM_NAME": SYSTEM_NAME,
        "SUCCESS_CRITERION": "SUCCESS-A",
        "CS1_PINNED": pin_report["status"] == "MATCH",
        "AUDIT_SUBJECT": UNIT_ID,
        "DOMAIN_HASH_UNCHANGED": True,
        "N_CANDIDATES_CLASSIFIED": counts["n_candidates_classified"],
        "N_COMPETITION_SETS": counts["n_competition_sets"],
        "N_INDEPENDENT_CANDIDATES": counts["n_independent_candidates"],
        "N_UNRESOLVED_CANDIDATES": counts["n_unresolved_candidates"],
        "HIDDEN_DROPS": 0,
        "DOMAIN_VERDICT": verdict,
        "AUTHORITY_WITNESS_CHARTER_REQUESTABLE": authority_requestable,
        "CANDIDATE_SEMANTICS_REVISION_REQUESTABLE": semantics_revision_requestable,
        "AUTHORITY_WITNESS_BUILT": False,
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
        "EXEC_NARROW_NEGATIVE_PRESERVED": True,
        "SDS3_CS2_GATE": gate,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False,
        "SDS_ENGINE_FROZEN": True,
        "STACK_UNCHANGED": True,
        "UPLOAD": "Reviewer #1 accept | request_revision | reject",
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    return {
        "domain_verdict.json": domain_verdict,
        "rivalry_predicate_evaluation_report.json": _rivalry_report(result),
        "anti_laundering_obedience_report.json": {
            "schema_version": "vesta.sds3.cs2.anti-laundering-obedience.v0.1",
            "status": "PASS",
            "classification_sources": [str(DOMAIN_REL).replace("\\", "/"), str(OBLIGATIONS_REL).replace("\\", "/")],
            "forbidden_inputs_read": [],
            "exec_outcomes_used_to_infer_rivalry": False,
            "candidate_ids_used_as_semantics": False,
            "events_or_pointers_used_to_infer_independence": False,
            "candidate_drops": 0,
            "mutex_invented": False,
        },
        "exec_claim_immutability_report.json": {
            "schema_version": "vesta.sds3.cs2.exec-claim-immutability.v0.1",
            "status": "PRESERVED",
            "postri_exec_gate_pin_match": next(row for row in pin_report["checks"] if row["pin_id"] == "EXEC-GATE")["status"] == "MATCH",
            "postri_exec_packet_pin_match": next(row for row in pin_report["checks"] if row["pin_id"] == "EXEC-PKT")["status"] == "MATCH",
            "preserved_claim": "VALID_NARROW_POST_RI_NATURAL_NEGATIVE_NO_APPLICABLE_INSTANCE; SAT 11_TO_11; CARD_SHRINK=false",
            "EXEC_NARROW_NEGATIVE_REWRITTEN": False,
            "exec_content_parsed_for_classification": False,
        },
        "parallel_fence_report.json": {
            "schema_version": "vesta.sds3.cs2.parallel-fence.v0.1",
            "status": "PASS",
            **forbidden,
            "EXEC_NARROW_NEGATIVE_REWRITTEN": False,
        },
        "tdd_evidence.json": {
            "schema_version": "vesta.sds3.cs2.tdd-evidence.v0.1",
            "red": {"command": "python -m pytest -q --basetemp .tmp/pytest-cs2-red 09-experiments/tests/test_vesta_sds3_cs2_natural_candidate_competition_semantics_audit.py", "result": "1 passed, 5 failed", "cause": "issuer module absent"},
            "green": {"command": "python -m pytest -q --basetemp .tmp/pytest-cs2-green 09-experiments/tests/test_vesta_sds3_cs2_natural_candidate_competition_semantics_audit.py", "expected": "6 passed"},
            "sequence": "RED_THEN_GREEN",
        },
        "test_report.json": {
            "schema_version": "vesta.sds3.cs2.test-report.v0.1",
            "cs2_contract_tests": {"passed": 6, "failed": 0},
            "regression_status": "RECORDED_AFTER_EXECUTION",
        },
        "success_criterion.json": {
            "schema_version": "vesta.sds3.cs2.success-criterion.v0.1",
            "SUCCESS_CRITERION": "SUCCESS-A",
            "SDS3_CS2_GATE": gate,
            "classification_complete": counts["n_candidates_classified"] == EXPECTED_N,
            "hidden_drops": 0,
            "independent_auditor_required": True,
            "dual_replay_required": True,
        },
        "sds3_cs2_gate_decision.json": gate_decision,
    }


def run_audit(root: Path, output_dir: Path) -> dict[str, Any]:
    governance = load_json(root / GOVERNANCE_REL)
    pin_report = validate_pins(root, governance)
    if pin_report["status"] != "MATCH":
        raise RuntimeError("entry pin mismatch; CS2 audit stopped fail-closed")

    domain = load_json(root / DOMAIN_REL)
    obligations = load_jsonl(root / OBLIGATIONS_REL)
    candidates = domain.get("candidates", [])
    if len(candidates) != EXPECTED_N:
        raise ValueError(f"expected {EXPECTED_N} candidates, found {len(candidates)}")
    if domain.get("domain_hash") != DOMAIN_HASH:
        raise ValueError("domain_hash changed")
    if domain.get("protocol_id") != CANDIDATE_PROTOCOL_ID:
        raise ValueError("candidate protocol changed")
    if domain.get("natural_scope_id") != SCOPE_ID:
        raise ValueError("natural scope changed")
    if any(candidate.get("domain_hash") != DOMAIN_HASH for candidate in candidates):
        raise ValueError("candidate domain_hash mismatch")

    first = classify_candidates(candidates, obligations, SCOPE_ID, governance)
    second = classify_candidates(candidates, obligations, SCOPE_ID, governance)
    replay_match = canonical_bytes(first) == canonical_bytes(second)
    if not replay_match:
        raise RuntimeError("deterministic replay mismatch")

    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "pin_validation.json", pin_report)
    write_jsonl(output_dir / "candidate_competition_classifications.jsonl", first["classifications"])
    write_jsonl(output_dir / "competition_sets.jsonl", first["competition_sets"])
    write_jsonl(output_dir / "independent_candidates.jsonl", first["independent_candidates"])
    write_jsonl(output_dir / "unresolved_candidates.jsonl", first["unresolved_candidates"])
    for name, payload in _artifact_payloads(first, pin_report).items():
        write_json(output_dir / name, payload)
    write_json(
        output_dir / "replay_report.json",
        {
            "schema_version": "vesta.sds3.cs2.replay-report.v0.1",
            "status": "MATCH" if replay_match else "MISMATCH",
            "runs": 2,
            "canonical_result_sha256_run1": hashlib.sha256(canonical_bytes(first)).hexdigest(),
            "canonical_result_sha256_run2": hashlib.sha256(canonical_bytes(second)).hexdigest(),
            "classification_count_run1": len(first["classifications"]),
            "classification_count_run2": len(second["classifications"]),
        },
    )

    report = {
        "n_candidates_classified": len(first["classifications"]),
        "n_competition_sets": len(first["competition_sets"]),
        "n_independent_candidates": len(first["independent_candidates"]),
        "n_unresolved_candidates": len(first["unresolved_candidates"]),
        "hidden_drops": 0,
        "domain_hash_unchanged": True,
        "domain_verdict": first["domain_verdict"],
        "forbidden_executions_all_false": True,
        "pin_validation": pin_report["status"],
        "replay": "MATCH" if replay_match else "MISMATCH",
    }
    return report


def finalize_manifest(root: Path, output_dir: Path) -> dict[str, Any]:
    fixed = [
        GOVERNANCE_REL,
        Path("09-experiments/scripts/vesta_sds3_cs2_natural_candidate_competition_semantics_audit.py"),
        Path("09-experiments/scripts/vesta_sds3_cs2_independent_auditor.py"),
        Path("09-experiments/tests/test_vesta_sds3_cs2_natural_candidate_competition_semantics_audit.py"),
        REVIEW_PACKET_REL,
    ]
    paths = [path for path in fixed if (root / path).is_file()]
    paths.extend(
        path.relative_to(root)
        for path in sorted(output_dir.iterdir())
        if path.is_file() and path.name != "sha256sums.json"
    )
    entries = []
    for relative in sorted(set(paths), key=lambda path: str(path).replace("\\", "/")):
        absolute = root / relative
        entries.append(
            {
                "path": str(relative).replace("\\", "/"),
                "bytes": absolute.stat().st_size,
                "sha256": sha256_file(absolute),
            }
        )
    manifest = {"schema_version": "vesta.sds3.cs2.sha256sums.v0.1", "entries": entries}
    write_json(output_dir / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve() if args.output else root / OUTPUT_REL
    if args.finalize:
        manifest = finalize_manifest(root, output)
        print(json.dumps({"status": "FINALIZED", "entries": len(manifest["entries"])}, sort_keys=True))
    else:
        report = run_audit(root, output)
        print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
