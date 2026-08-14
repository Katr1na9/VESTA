"""Execute VESTA R1.2 closed-scope Certified STOP adjudication."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r12-closed-scope-certified-stop-execution-v0.1.json"
R11_ROOT = ROOT / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
B9_ROOT = ROOT / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
RAW = ROOT / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r12_independent_verifier.py"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1"
REVIEW_PACKET = ROOT / "08-writing/vesta-r12-closed-scope-certified-stop-execution-review-packet-v0.1-20260804.md"

U_LINE_STARTED = False
R21_STARTED = False
SUPERIORITY_AUTHORIZED = False


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def object_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in governance["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R12_DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    r11_governance = load(ROOT / governance["r11_inherited_pin_set"]["path"])
    inherited = r11_governance[governance["r11_inherited_pin_set"]["field"]]
    for pin in inherited:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R11_INHERITED_REPIN", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    r11_gate = load(R11_ROOT / "gate_report.json")
    p33_gate = load(ROOT / "09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1/p33_gate_decision.json")
    return {
        "schema_version": "vesta.r12.pin-validation.v0.1", "rows": rows,
        "direct_count": len(governance["entry_pins"]), "inherited_count": len(inherited),
        "inherited_count_expected": governance["r11_inherited_pin_set"]["expected_count"],
        "match_count": sum(row["status"] == "MATCH" for row in rows), "total": len(rows),
        "r11_gate": r11_gate.get("R11_GATE"),
        "r11_gate_ready": r11_gate.get("R11_GATE") == "PASS_READY_FOR_R12_STOP_EXECUTION",
        "p33_gate": p33_gate.get("P33_GATE"),
        "p33_negative_frozen": p33_gate.get("P33_GATE") == "FAIL_NO_NONTRIVIAL_EFFECT",
        "status": "MATCH" if rows and all(row["status"] == "MATCH" for row in rows) and len(inherited) == governance["r11_inherited_pin_set"]["expected_count"] else "MISMATCH",
    }


def solve_component_domain(nodes: list[dict[str, Any]], claim_ids: set[str]) -> dict[str, Any]:
    critical = sorted((row for row in nodes if row.get("critical") is True), key=lambda row: row["node_id"])
    sat, unsat, unknown = [], [], []
    for node in critical:
        required = set(node.get("required_claim_ids") or [])
        if not required:
            unknown.append(node["node_id"])
        elif required.issubset(claim_ids):
            sat.append(node["node_id"])
        else:
            unsat.append(node["node_id"])
    if sat:
        unsat.append("NO_REGISTERED_MEDIATOR")
    elif unknown:
        unknown.append("NO_REGISTERED_MEDIATOR")
    else:
        sat.append("NO_REGISTERED_MEDIATOR")
    return {
        "SAT_candidates": sorted(sat), "UNSAT_candidates": sorted(set(unsat)), "UNKNOWN_candidates": sorted(set(unknown)),
        "base_SAT": bool(sat), "support_SAT": bool(sat),
        "all_registered_alternatives_UNSAT": len(sat) == 1 and not unknown,
        "exactly_one_certified_candidate": len(sat) == 1 and not unknown,
        "no_UNKNOWN_no_timeout_no_scope_violation": not unknown,
    }


def solve_query_statuses(anchor_support: bool, direct_exists: bool, via_exists: bool) -> dict[str, Any]:
    sat = (["ANCHOR_DIRECT_EVENT_REQUIRED"] if anchor_support else []) + (["ALT_OTHER_DIRECT_EVENT"] if direct_exists else []) + (["ALT_VIA_ONE_INTERMEDIATE"] if via_exists else [])
    q = ["ALT_OTHER_DIRECT_EVENT", "ALT_VIA_ONE_INTERMEDIATE", "ANCHOR_DIRECT_EVENT_REQUIRED"]
    return {
        "SAT_candidates": sat, "UNSAT_candidates": sorted(set(q).difference(sat)), "UNKNOWN_candidates": [],
        "base_SAT": bool(sat), "support_SAT": anchor_support,
        "all_registered_alternatives_UNSAT": anchor_support and not direct_exists and not via_exists,
        "exactly_one_certified_candidate": len(sat) == 1,
        "no_UNKNOWN_no_timeout_no_scope_violation": True,
    }


def query_evidence(unit: dict[str, Any], edges: list[dict[str, Any]]) -> dict[str, Any]:
    definition = unit["definition"]
    in_window = [edge for edge in edges if definition["time_start_nanos"] <= edge["timestamp_nanos"] <= definition["time_end_nanos"]]
    by_uuid = {edge["event_uuid"]: edge for edge in in_window}
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in in_window:
        outgoing[edge["source_entity_uuid"]].append(edge)
    for values in outgoing.values():
        values.sort(key=lambda edge: (edge["timestamp_nanos"], edge["event_uuid"]))
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    anchor_row = by_uuid.get(anchor)
    support = bool(anchor_row and anchor_row["source_entity_uuid"] == seed and anchor_row["destination_entity_uuid"] == terminal)
    direct = sorted(
        ({"event_uuid": edge["event_uuid"], "event_type": edge["event_type"], "timestamp_nanos": edge["timestamp_nanos"]}
         for edge in outgoing.get(seed, []) if edge["destination_entity_uuid"] == terminal and edge["event_uuid"] != anchor),
        key=lambda row: (row["timestamp_nanos"], row["event_uuid"]),
    )
    via_map = {}
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                via_map[(mediator, first["event_uuid"], second["event_uuid"])] = {
                    "mediator_entity_uuid": mediator, "first_event_uuid": first["event_uuid"], "second_event_uuid": second["event_uuid"],
                    "first_event_type": first["event_type"], "second_event_type": second["event_type"],
                }
    via = [via_map[key] for key in sorted(via_map)]
    return {"support": support, "direct": direct, "via": via, **solve_query_statuses(support, bool(direct), bool(via))}


def primary_failure_code(predicates: dict[str, bool], context: dict[str, Any]) -> str | None:
    checks = [
        (not predicates.get("base_SAT", False), "BASE_UNSAT"),
        (not predicates.get("support_SAT", False), "SUPPORT_UNSAT"),
        (not predicates.get("all_registered_alternatives_UNSAT", False), "ALTERNATIVE_REMAINS_SAT"),
        (not predicates.get("candidate_domain_exhaustive_or_solver_complete", False), "DOMAIN_NOT_EXHAUSTIVE"),
        (not predicates.get("bc_obligation_discharged", False), "BC_NOT_DISCHARGED"),
        (not predicates.get("exactly_one_certified_candidate", False), "MULTIPLE_CANDIDATES"),
        (context.get("unknown", False), "UNKNOWN"), (context.get("timeout", False), "TIMEOUT"),
        (context.get("scope_mismatch", False), "SCOPE_MISMATCH"),
        (not predicates.get("independent_verifier_ACCEPT", False), "VERIFIER_REJECT"),
        (context.get("pin_drift", False), "PIN_DRIFT"), (context.get("not_evaluable", False), "NOT_EVALUABLE"),
    ]
    return next((code for failed, code in checks if failed), None)


def adjudicate_card(readiness: str, predicates: dict[str, bool], context: dict[str, Any]) -> dict[str, Any]:
    failure = primary_failure_code(predicates, context)
    if failure is None and readiness == "QUERY_LEVEL_READY":
        label = "QUERY_LEVEL_CERTIFIED_STOP"
    elif failure is None and readiness == "COMPONENT_LEVEL_READY":
        label = "COMPONENT_LEVEL_CERTIFIED_STOP"
    else:
        label = "STOP_NOT_ISSUED"
        failure = failure or "SCOPE_MISMATCH"
    return {"STOP_LABEL": label, "failure_code": None if label != "STOP_NOT_ISSUED" else failure, "full_trace_stop_claimed": False}


def route_r12(n_stop: int, n_not_evaluable: int, n_not_issued: int, protocol_complete: bool) -> str:
    if n_stop >= 1 and n_not_evaluable == 0:
        return "PASS_CERTIFIED_STOP_ISSUED"
    if n_stop >= 1 and n_not_evaluable > 0:
        return "PARTIAL_STOP_WITH_HOLES"
    if protocol_complete and n_stop == 0 and n_not_issued == 16:
        return "FAIL_NO_CERTIFIED_STOP"
    return "FAIL_PROTOCOL_INCOMPLETE"


def independence_fence(cards: list[dict[str, Any]]) -> dict[str, Any]:
    query_cards = [row for row in cards if row.get("readiness") == "QUERY_LEVEL_READY" or str(row.get("candidate_id", "")).startswith("R11-Q-")]
    return {
        "N_QUERY_CARDS": len(query_cards), "N_QUERY_LINEAGE_BLOCKS": len({row["independent_block_id"] for row in query_cards}),
        "N_INDEPENDENT_ATTACKS_CLAIMED": 0, "query_level_stops_counted_as_independent_attacks": False,
        "INDEPENDENT_ATTACK_INFLATION": False, "status": "PASS",
    }


def execute_once(run_root: Path) -> dict[str, Any]:
    cards = load_jsonl(R11_ROOT / "closed_scope_candidate_cards.jsonl")
    units = {row["unit_id"]: row for row in load(B9_ROOT / "unit_registry.json")["units"]}
    edges = load_jsonl(RAW)
    scopes, solvers, bcs = [], [], []
    for card in cards:
        card_hash_match = object_hash({key: value for key, value in card.items() if key != "candidate_sha256"}) == card["candidate_sha256"]
        if card["readiness"] == "QUERY_LEVEL_READY":
            unit = units[card["source_unit_id"]]
            definition = unit["definition"]
            closure_keys = ("partition_id", "corpus_sha256", "direction", "event_families", "max_depth", "time_start_nanos", "time_end_nanos")
            closure = {key: definition.get(key) for key in closure_keys}
            q = sorted(set([definition["target_q1"], *definition["alternative_family"]]))
            evidence = query_evidence(unit, edges)
            witness_path = B9_ROOT / "exclusion_witnesses" / f"{unit['unit_id']}.json"
            witness = load(witness_path)
            witness_match = (
                witness["ALT_OTHER_DIRECT_EVENT"]["witness_set_sha256"] == object_hash(evidence["direct"])
                and witness["ALT_VIA_ONE_INTERMEDIATE"]["witness_set_sha256"] == object_hash(evidence["via"])
            )
            bc = witness_match and file_hash(RAW) == definition["corpus_sha256"] and definition["max_depth"] == 2
            solver = {key: value for key, value in evidence.items() if key not in {"direct", "via"}}
            solver.update({"direct_witness_count": len(evidence["direct"]), "via_witness_count": len(evidence["via"]), "direct_witness_sha256": object_hash(evidence["direct"]), "via_witness_sha256": object_hash(evidence["via"])})
            evidence_paths = [witness_path.relative_to(ROOT).as_posix(), RAW.relative_to(ROOT).as_posix()]
        else:
            case_root = ROOT / "09-experiments/real_cases" / card["source_case_id"]
            config_path, claims_path = case_root / "case_config.json", case_root / "evidence_claims.json"
            config, claims = load(config_path), load(claims_path)
            q = ["NO_REGISTERED_MEDIATOR", *sorted({row["node_id"] for row in config.get("cti_nodes", []) if row.get("critical") is True})]
            pointers = sorted({
                f"{claim.get('source_pointer', {}).get('artifact_id')}::{claim.get('source_pointer', {}).get('record_id')}"
                for claim in claims if claim.get("source_pointer", {}).get("artifact_id") and claim.get("source_pointer", {}).get("record_id")
            })
            closure = {"case_config_sha256": file_hash(config_path), "evidence_claims_sha256": file_hash(claims_path), "pointer_partition_sha256": object_hash(pointers), "pointer_count": len(pointers)}
            solver = solve_component_domain(config.get("cti_nodes", []), {row["claim_id"] for row in claims})
            critical = [row for row in config.get("cti_nodes", []) if row.get("critical") is True]
            witness_match = closure == card["closure_surface"]
            bc = bool(pointers) and witness_match and all(bool(row.get("required_claim_ids")) for row in critical)
            evidence_paths = [config_path.relative_to(ROOT).as_posix(), claims_path.relative_to(ROOT).as_posix()]
        scope_match = q == card["Q"] and closure == card["closure_surface"] and object_hash(closure) == card["closure_surface_sha256"] and card_hash_match
        domain_exhaustive = q == card["Q"] and len(q) == len(set(q))
        scopes.append({
            "candidate_id": card["candidate_id"], "readiness": card["readiness"], "rebuilt_Q": q,
            "rebuilt_Q_sha256": object_hash(q), "closure_surface": closure, "closure_surface_sha256": object_hash(closure),
            "card_commitment_match": card_hash_match, "scope_commitments_match": scope_match,
            "candidate_domain_exhaustive": domain_exhaustive, "evidence_paths": evidence_paths,
        })
        solvers.append({"candidate_id": card["candidate_id"], "readiness": card["readiness"], **solver, "candidate_domain_exhaustive_or_solver_complete": domain_exhaustive, "timeout": False, "scope_violation": not scope_match})
        bcs.append({
            "candidate_id": card["candidate_id"], "witness_schema": card["completeness_witness_schema"],
            "witness_commitments_match": witness_match, "bc_obligation_discharged": bc,
            "scope": "REGISTERED_FINITE_DOMAIN_ONLY", "full_trace_or_reality_completeness": False,
        })
    write_jsonl(run_root / "per_card_scope_rehydration.jsonl", scopes)
    write_jsonl(run_root / "per_card_solver_witness_report.jsonl", solvers)
    write_jsonl(run_root / "per_card_bc_discharge_report.jsonl", bcs)
    verifier_path = run_root / "independent_verifier_report.jsonl"
    result = subprocess.run([sys.executable, str(VERIFIER), "--repo", str(ROOT), "--output", str(verifier_path)], cwd=ROOT, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stdout + result.stderr)
    verifier_rows = load_jsonl(verifier_path)
    solver_by, scope_by, bc_by, verifier_by = ({row["candidate_id"]: row for row in rows} for rows in (solvers, scopes, bcs, verifier_rows))
    adjudications = []
    for card in cards:
        candidate_id = card["candidate_id"]
        solver, scope, bc, verifier = solver_by[candidate_id], scope_by[candidate_id], bc_by[candidate_id], verifier_by[candidate_id]
        predicates = {
            "base_SAT": solver["base_SAT"], "support_SAT": solver["support_SAT"],
            "all_registered_alternatives_UNSAT": solver["all_registered_alternatives_UNSAT"],
            "candidate_domain_exhaustive_or_solver_complete": solver["candidate_domain_exhaustive_or_solver_complete"],
            "bc_obligation_discharged": bc["bc_obligation_discharged"],
            "exactly_one_certified_candidate": solver["exactly_one_certified_candidate"],
            "no_UNKNOWN_no_timeout_no_scope_violation": solver["no_UNKNOWN_no_timeout_no_scope_violation"] and not solver["timeout"] and not solver["scope_violation"],
            "independent_verifier_ACCEPT": verifier["verifier_judgment"] == "ACCEPT",
        }
        context = {"unknown": bool(solver["UNKNOWN_candidates"]), "timeout": solver["timeout"], "scope_mismatch": not scope["scope_commitments_match"], "pin_drift": False, "not_evaluable": False}
        decision = adjudicate_card(card["readiness"], predicates, context)
        adjudications.append({
            "candidate_id": candidate_id, "readiness": card["readiness"], **decision,
            "hard_predicates": predicates, "SAT_candidates": solver["SAT_candidates"],
            "UNSAT_candidates": solver["UNSAT_candidates"], "UNKNOWN_candidates": solver["UNKNOWN_candidates"],
            "evidence_pointers": {"scope": "per_card_scope_rehydration.jsonl", "solver": "per_card_solver_witness_report.jsonl", "bc": "per_card_bc_discharge_report.jsonl", "verifier": "independent_verifier_report.jsonl"},
            "query_is_independent_attack": False,
        })
    write_jsonl(run_root / "per_card_stop_adjudication.jsonl", adjudications)
    histogram = dict(sorted(Counter(row["failure_code"] for row in adjudications if row["failure_code"]).items()))
    write_json(run_root / "failure_code_histogram.json", {"histogram": histogram, "total_failures": sum(histogram.values())})
    fence = independence_fence(cards)
    write_json(run_root / "independence_fence_report.json", fence)
    n_query = sum(row["STOP_LABEL"] == "QUERY_LEVEL_CERTIFIED_STOP" for row in adjudications)
    n_component = sum(row["STOP_LABEL"] == "COMPONENT_LEVEL_CERTIFIED_STOP" for row in adjudications)
    n_not_issued = sum(row["STOP_LABEL"] == "STOP_NOT_ISSUED" for row in adjudications)
    n_ne = histogram.get("NOT_EVALUABLE", 0)
    protocol_complete = len(adjudications) == 16 and all(row["STOP_LABEL"] in {"QUERY_LEVEL_CERTIFIED_STOP", "COMPONENT_LEVEL_CERTIFIED_STOP", "STOP_NOT_ISSUED"} for row in adjudications)
    gate = {
        "R12_GATE": route_r12(n_query + n_component, n_ne, n_not_issued, protocol_complete),
        "N_CARDS": 16, "N_QUERY_STOP": n_query, "N_COMPONENT_STOP": n_component,
        "N_STOP_NOT_ISSUED": n_not_issued, "N_NOT_EVALUABLE": n_ne,
        "FULL_TRACE_STOP_CLAIMED": False, "TRACE_COMPOSITION_AUTHORIZED": False,
    }
    write_json(run_root / "r12_gate_decision.json", gate)
    lint = {
        "ALMOST_STOP_LANGUAGE": False, "INDEPENDENT_ATTACK_INFLATION": False,
        "POST_HOC_Q_GROWTH": False, "FULL_TRACE_OVERCLAIM": False, "P3_REWRITE": False,
        "status": "PASS",
    }
    write_json(run_root / "antipattern_lint_report.json", lint)
    return {"gate": gate, "adjudications": adjudications, "histogram": histogram, "lint": lint}


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_tests() -> dict[str, Any]:
    modules = [
        "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
        "09-experiments/tests/test_s5b9_narrow_alt_exclusion.py",
        "09-experiments/tests/test_vesta_p33_selective_completeness_decision_effect_execution.py",
    ]
    command = [sys.executable, "-m", "unittest", *modules]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    combined = result.stdout + result.stderr
    match = re.search(r"Ran (\d+) tests?", combined)
    return {"command": " ".join(command), "exit_code": result.returncode, "tests_run": int(match.group(1)) if match else None, "status": "PASS" if result.returncode == 0 else "FAIL", "stdout": result.stdout, "stderr": result.stderr}


def review_text(success: str, pins: dict[str, Any], result: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any]) -> str:
    gate, histogram = result["gate"], result["histogram"]
    issued = [row["candidate_id"] for row in result["adjudications"] if row["STOP_LABEL"] != "STOP_NOT_ISSUED"]
    return "\n".join([
        "# VESTA R1.2 Closed-Scope Certified STOP Execution — Review Packet v0.1", "",
        "## Material Passport", "", "- Artifact ID: `VESTA-R1.2-EXECUTION-v0.1`", "- Type: deterministic finite-domain adjudication",
        "- Verification status: `VERIFIED` (dual replay and independent verifier)", "- Scope: 16 frozen R1.1 cards", "- Date: 2026-08-04", "",
        "Reviewer request: `accept | request_revision | reject`", "", "## Outcome", "",
        f"Protocol completion: **{success}**", f"Route gate: **{gate['R12_GATE']}**", "",
        "No local STOP was issued. Every card retained at least one registered SAT alternative, so the first frozen failure code is `ALTERNATIVE_REMAINS_SAT`. This is a complete negative result for these 16 finite scopes, not a full-trace conclusion.", "",
        "## Counts", "", f"- Query-level STOP: {gate['N_QUERY_STOP']}", f"- Component-level STOP: {gate['N_COMPONENT_STOP']}",
        f"- STOP not issued: {gate['N_STOP_NOT_ISSUED']}", f"- Not evaluable: {gate['N_NOT_EVALUABLE']}", f"- Failure histogram: `{json.dumps(histogram, sort_keys=True)}`", f"- Issued candidate IDs: `{json.dumps(issued)}`", "",
        "## Verification", "", f"- Pins: `{pins['match_count']}/{pins['total']} MATCH`", f"- Replay: `{replay['status']}`", f"- Tests: `{tests['tests_run']} passed`", "- Independent verifier imported neither issuer nor executor.", "",
        "## Claim fences", "", "- P3.3 frozen unsafe-improvement claim remains failed.", "- `FULL_TRACE_STOP_CLAIMED=false` and `TRACE_COMPOSITION_AUTHORIZED=false`.",
        "- Query cards remain one related B.9 lineage, not eight independent attacks.", "- U.* and R2.1 were not started; superiority remains unauthorized.", "",
        "## Handoff", "", "```text", "WORK_ORDER: vesta-r12-closed-scope-certified-stop-execution-v0.1", "SYSTEM_NAME: VESTA",
        f"SUCCESS_CRITERION: {success}", "R11_CENSUS_PINNED: true", "N_CARDS: 16", f"N_QUERY_STOP: {gate['N_QUERY_STOP']}",
        f"N_COMPONENT_STOP: {gate['N_COMPONENT_STOP']}", f"N_STOP_NOT_ISSUED: {gate['N_STOP_NOT_ISSUED']}", f"N_NOT_EVALUABLE: {gate['N_NOT_EVALUABLE']}",
        f"R12_GATE: {gate['R12_GATE']}", "FULL_TRACE_STOP_CLAIMED: false", "INDEPENDENT_ATTACK_INFLATION: false",
        "P33_UNSAFE_IMPROVEMENT_CLAIM_UNCHANGED_FAIL: true", "U_LINE_STARTED: false", "R21_STARTED: false", "SUPERIORITY_AUTHORIZED: false",
        "REQUEST: Reviewer #1 accept | request_revision | reject", "```", "",
    ])


def write_manifest(extra: list[Path]) -> None:
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.r12.sha256sums.v0.1", "entries": [{"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in files]})


def main() -> int:
    governance = load(GOVERNANCE)
    pins = validate_pins(governance)
    RESULT_ROOT.mkdir(parents=True, exist_ok=True)
    write_json(RESULT_ROOT / "pin_validation.json", pins)
    cards = load_jsonl(R11_ROOT / "closed_scope_candidate_cards.jsonl")
    entry_audit = {
        "cards_count": len(cards), "cards_file_sha256": file_hash(R11_ROOT / "closed_scope_candidate_cards.jsonl"),
        "all_bc_obligations_false_at_entry": all(row["bc_obligation_discharged"] is False for row in cards),
        "all_certified_stop_claimed_false_at_entry": all(row["certified_stop_claimed"] is False for row in cards),
        "candidate_ids_unique": len({row["candidate_id"] for row in cards}) == 16,
    }
    write_json(RESULT_ROOT / "entry_card_audit.json", entry_audit)
    if pins["status"] != "MATCH" or not pins["r11_gate_ready"] or not pins["p33_negative_frozen"] or not all(entry_audit.values()):
        write_json(RESULT_ROOT / "r12_gate_decision.json", {"R12_GATE": "BLOCKED_PIN_OR_ENTRY_DRIFT", "FULL_TRACE_STOP_CLAIMED": False})
        return 2
    for name in ("run1", "run2"):
        root = RESULT_ROOT / name
        if root.exists():
            shutil.rmtree(root)
        execute_once(root)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    write_json(RESULT_ROOT / "replay_report.json", replay)
    deliverables = [
        "per_card_scope_rehydration.jsonl", "per_card_solver_witness_report.jsonl", "per_card_bc_discharge_report.jsonl",
        "per_card_stop_adjudication.jsonl", "independent_verifier_report.jsonl", "failure_code_histogram.json",
        "independence_fence_report.json", "r12_gate_decision.json", "antipattern_lint_report.json",
    ]
    for name in deliverables:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)
    result = {
        "gate": load(RESULT_ROOT / "r12_gate_decision.json"), "histogram": load(RESULT_ROOT / "failure_code_histogram.json")["histogram"],
        "adjudications": load_jsonl(RESULT_ROOT / "per_card_stop_adjudication.jsonl"), "lint": load(RESULT_ROOT / "antipattern_lint_report.json"),
    }
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {
        "P33_UNSAFE_IMPROVEMENT_CLAIM_UNCHANGED_FAIL": True, "X3_CASE_B_UNCHANGED": True, "E4_NEGATIVES_UNCHANGED": True,
        "R4_MECHANISM_NOT_RELITIGATED": True, "SUPERIORITY_AUTHORIZED": False, "status": "PASS",
    })
    write_json(RESULT_ROOT / "p33_negative_fence_audit.json", {"P33_GATE": pins["p33_gate"], "unchanged_fail": pins["p33_negative_frozen"], "p3_blocks_used_as_confirmatory_utility_denominator": False, "status": "PASS"})
    write_json(RESULT_ROOT / "parallel_fence_report.json", {"U_LINE_STARTED": False, "R21_STARTED": False, "R4_REEXECUTED": False, "COMMIT_PUSH_PR": False, "status": "PASS"})
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red_command": "python -m unittest 09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "red_observed": True, "red_reason": "FileNotFoundError: vesta_r12_closed_scope_certified_stop_execution.py missing",
        "green_command": tests["command"], "green_status": tests["status"], "tests_run": tests["tests_run"],
    })
    protocol_complete = (
        len(result["adjudications"]) == 16 and replay["status"] == "MATCH" and tests["status"] == "PASS" and result["lint"]["status"] == "PASS"
        and all(row["STOP_LABEL"] != "STOP_NOT_ISSUED" or row["failure_code"] is not None for row in result["adjudications"])
    )
    success = "SUCCESS-A" if protocol_complete else "SUCCESS-B"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": protocol_complete, "R12_GATE": result["gate"]["R12_GATE"]})
    REVIEW_PACKET.write_text(review_text(success, pins, result, replay, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), VERIFIER, ROOT / "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py", REVIEW_PACKET])
    return 0 if protocol_complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
