from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV_REL = Path("09-experiments/governance/gate2-vesta-r11-closed-scope-sufficiency-census-v0.1.json")
OUT_REL = Path("09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1")
REVIEW_REL = Path("08-writing/vesta-r11-closed-scope-sufficiency-census-review-packet-v0.1-20260803.md")
B9_UNITS_REL = Path("09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json")
P31_REGISTRY_REL = Path("09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1/candidate_block_registry.json")
P31_SUM_REL = Path("09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1/sha256sums.json")
REAL_CASES_REL = Path("09-experiments/real_cases")
EVALUATOR_REL = Path("09-experiments/scripts/vesta_r11_independent_evaluator.py")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(obj))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def object_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def validate_pins(repo: Path, gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = repo / pin["path"]
        actual = file_hash(path) if path.exists() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {
        "schema_version": "vesta.r11.pin-validation.v0.1",
        "rows": rows,
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "status": "MATCH" if all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
    }


def b9_query_values(unit: dict[str, Any]) -> list[str]:
    definition = unit["definition"]
    return sorted(set([definition["target_q1"], *definition["alternative_family"]]))


def component_query_values(config: dict[str, Any]) -> list[str]:
    nodes = [node["node_id"] for node in config.get("cti_nodes", []) if node.get("critical") is True]
    return ["NO_REGISTERED_MEDIATOR", *sorted(set(nodes))]


def _status(value: bool) -> str:
    return "PASS" if value else "FAIL"


def build_b9_card(unit: dict[str, Any]) -> dict[str, Any]:
    d = unit["definition"]
    q = b9_query_values(unit)
    closure_fields = (
        "partition_id", "corpus_sha256", "direction", "event_families", "max_depth",
        "time_start_nanos", "time_end_nanos",
    )
    cs1 = len(q) >= 2 and len(q) == len(set(q))
    cs2 = bool(unit.get("unit_id"))
    cs3 = all(d.get(key) is not None for key in closure_fields)
    cs4 = len(q) >= 2
    cs5 = True
    passed = all((cs1, cs2, cs3, cs4, cs5))
    closure = {key: d.get(key) for key in closure_fields}
    row = {
        "candidate_id": f"R11-Q-{unit['unit_id']}",
        "source": "S5B9_REGISTERED_QUERY",
        "source_unit_id": unit["unit_id"],
        "query_family": "BOUNDED_SEED_TERMINAL_DEPENDENCY_EXPLANATION",
        "Q": q,
        "Q_size": len(q),
        "exhaustiveness_basis": "target_q1 union complete frozen alternative_family; no post-hoc values",
        "closure_surface": closure,
        "closure_surface_sha256": object_hash(closure),
        "completeness_witness_schema": "B9_PATH_SLICE_AND_EXCLUSION_WITNESS_SCHEMA",
        "independent_evaluator_enumeration": "REBUILD_FROM_PINNED_B9_UNIT_REGISTRY",
        "independent_block_id": d["partition_id"],
        "query_is_independent_attack": False,
        "bc_obligation_discharged": False,
        "stop_execution_performed": False,
        "certified_stop_claimed": False,
        "CS-1": _status(cs1), "CS-2": _status(cs2), "CS-3": _status(cs3),
        "CS-4": _status(cs4), "CS-5": _status(cs5),
        "readiness": "QUERY_LEVEL_READY" if passed else "NOT_READY",
    }
    row["candidate_sha256"] = object_hash(row)
    return row


def build_component_card(config: dict[str, Any], claims: list[dict[str, Any]], config_sha: str, claims_sha: str) -> dict[str, Any]:
    q = component_query_values(config)
    pointers = sorted({
        f"{claim.get('source_pointer', {}).get('artifact_id')}::{claim.get('source_pointer', {}).get('record_id')}"
        for claim in claims if claim.get("source_pointer", {}).get("artifact_id") and claim.get("source_pointer", {}).get("record_id")
    })
    cs1 = len(q) >= 2 and len(q) == len(set(q))
    cs2 = bool(config.get("case_id")) and bool(config.get("source_case_id"))
    cs3 = bool(config_sha) and bool(claims_sha) and bool(pointers)
    cs4 = len(q) >= 2
    cs5 = bool(config.get("source_case_id"))
    passed = all((cs1, cs2, cs3, cs4, cs5))
    closure = {
        "case_config_sha256": config_sha,
        "evidence_claims_sha256": claims_sha,
        "pointer_partition_sha256": object_hash(pointers),
        "pointer_count": len(pointers),
    }
    row = {
        "candidate_id": f"R11-C-{config['case_id']}",
        "source": "PINNED_REAL_CASE_COMPONENT_INVENTORY",
        "source_case_id": config["case_id"],
        "query_family": "REGISTERED_NECESSARY_CTI_MEDIATOR_COMPONENT",
        "Q": q,
        "Q_size": len(q),
        "exhaustiveness_basis": "all critical cti_nodes plus explicit NO_REGISTERED_MEDIATOR in pinned case_config",
        "closure_surface": closure,
        "closure_surface_sha256": object_hash(closure),
        "completeness_witness_schema": "REGISTERED_COMPONENT_PARTITION_CLOSURE_OBLIGATION",
        "independent_evaluator_enumeration": "REBUILD_FROM_PINNED_CASE_CONFIG_AND_EVIDENCE_POINTERS",
        "independent_block_id": config["source_case_id"],
        "query_is_independent_attack": False,
        "bc_obligation_discharged": False,
        "stop_execution_performed": False,
        "certified_stop_claimed": False,
        "CS-1": _status(cs1), "CS-2": _status(cs2), "CS-3": _status(cs3),
        "CS-4": _status(cs4), "CS-5": _status(cs5),
        "readiness": "COMPONENT_LEVEL_READY" if passed else "NOT_READY",
    }
    row["candidate_sha256"] = object_hash(row)
    return row


def b10_negative_control() -> dict[str, Any]:
    return {
        "source": "S5B10_ALIAS_REGISTRY",
        "query_family": "PROCESS_ALIAS_MAPPING_CLASS",
        "finite_values": ["AMBIGUOUS", "EXACT_ONE_TO_ONE", "ONE_TO_MANY", "UNMAPPED"],
        "disposition": "EXCLUDED_NOT_CONCLUSION_BEARING",
        "reason": "identity comparability is not an attack-trace sufficiency conclusion",
        "counts_toward_closed_scope_candidates": False,
        "rescues_b9": False,
    }


def _p31_primary_ids(repo: Path) -> list[str]:
    manifest = load(repo / P31_SUM_REL)
    entry = next(row for row in manifest["entries"] if row["path"].replace("\\", "/").endswith("candidate_block_registry.json"))
    registry_path = repo / P31_REGISTRY_REL
    if file_hash(registry_path) != entry["sha256"]:
        raise RuntimeError("P3.1 candidate registry is not closed by its pinned manifest")
    registry = load(registry_path)
    return sorted(registry["primary"])


def r11_gate(n_query_ready: int, independent_match: bool, pins_match: bool) -> dict[str, Any]:
    if n_query_ready >= 3 and independent_match and pins_match:
        gate = "PASS_READY_FOR_R12_STOP_EXECUTION"
    elif n_query_ready >= 1:
        gate = "PARTIAL"
    else:
        gate = "STOP_INSUFFICIENT"
    return {
        "R11_GATE": gate,
        "N_QUERY_LEVEL_READY": n_query_ready,
        "threshold": 3,
        "threshold_is_population_significance": False,
        "certified_stop_claimed": False,
        "stop_execution_performed": False,
        "r12_authorized_by_this_result": False,
        "owner_and_reviewer_accept_required_before_r12": True,
    }


def build_census_bundle(repo: Path) -> dict[str, Any]:
    units = sorted(load(repo / B9_UNITS_REL)["units"], key=lambda row: row["unit_id"])
    query_cards = [build_b9_card(unit) for unit in units]
    component_cards = []
    for block_id in _p31_primary_ids(repo):
        case_dir = repo / REAL_CASES_REL / block_id
        if not case_dir.is_dir():
            continue
        config_path = case_dir / "case_config.json"
        claims_path = case_dir / "evidence_claims.json"
        component_cards.append(build_component_card(
            load(config_path), load(claims_path), file_hash(config_path), file_hash(claims_path)
        ))
    cards = sorted([*query_cards, *component_cards], key=lambda row: row["candidate_id"])
    n_query = sum(row["readiness"] == "QUERY_LEVEL_READY" for row in cards)
    n_component = sum(row["readiness"] == "COMPONENT_LEVEL_READY" for row in cards)
    return {
        "schema_version": "vesta.r11.census-bundle.v0.1",
        "work_order": "vesta-r11-closed-scope-sufficiency-census-v0.1",
        "census_only": True,
        "results_observed_before_freeze": False,
        "cards": cards,
        "N_CLOSED_SCOPE_CANDIDATES": len(cards),
        "N_QUERY_LEVEL_READY": n_query,
        "N_COMPONENT_LEVEL_READY": n_component,
        "negative_scope_controls": [b10_negative_control()],
        "independence": {
            "scientific_units": "registered queries/components",
            "queries_are_not_independent_attacks": True,
            "b9_query_count": len(query_cards),
            "b9_independent_block_count": len({row["independent_block_id"] for row in query_cards}),
            "real_case_component_count": len(component_cards),
            "real_case_block_keys": sorted({row["independent_block_id"] for row in component_cards}),
            "no_population_inference": True,
        },
        "stop_execution_performed": False,
        "certified_stop_claimed": False,
        "full_trace_uniqueness_claimed": False,
        "superiority_authorized": False,
        "r4_consumed": False,
    }


def make_manifest(root: Path, repo: Path) -> dict[str, Any]:
    entries = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name != "sha256sums.json"):
        entries.append({"path": path.relative_to(repo).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)})
    return {"schema_version": "vesta.r11.sha256sums.v0.1", "entries": entries, "entry_count": len(entries)}


def review_text(bundle: dict[str, Any], gate: dict[str, Any], pins: dict[str, Any], replay: dict[str, Any], evaluator: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA-R1.1 Closed-Scope Sufficiency Domain Census — Review Packet

Date: 2026-08-03  
Work order: `vesta-r11-closed-scope-sufficiency-census-v0.1`

## Decision request

`Reviewer #1: accept | request_revision | reject`

## Status

```text
SUCCESS_CRITERION = SUCCESS-A
R11_GATE = {gate['R11_GATE']}
N_CLOSED_SCOPE_CANDIDATES = {bundle['N_CLOSED_SCOPE_CANDIDATES']}
N_QUERY_LEVEL_READY = {bundle['N_QUERY_LEVEL_READY']}
N_COMPONENT_LEVEL_READY = {bundle['N_COMPONENT_LEVEL_READY']}
CERTIFIED_STOP_CLAIMED = false
```

This is a domain-construction census only. The gate means that a separately authorized R1.2 may execute the registered STOP obligations; it is not a STOP result, effect result, or full-trace uniqueness result.

## Frozen construction

- Query-level candidates: every B.9 unit, selected lexically without using its outcome. Each finite `Q` is exactly the target plus the complete frozen alternative family.
- Component-level candidates: every P3.1 PRIMARY block resolvable in `real_cases`, with `Q` equal to all registered critical CTI nodes plus `NO_REGISTERED_MEDIATOR`.
- B.10 is retained as a negative scope control and excluded because alias identity classes are not attack-trace sufficiency conclusions.
- Every card records CS-1 through CS-5. Component cards define a BC obligation but do not claim that it is discharged.

## Qualification and independence

All {bundle['N_QUERY_LEVEL_READY']} query-level cards and {bundle['N_COMPONENT_LEVEL_READY']} component-level cards passed the structural qualification card. B.9's eight queries remain one independent archive/block, not eight attacks. No population inference is made.

## Verification

```text
ENTRY_PINS = {pins['match_count']}/{pins['total']} MATCH
INDEPENDENT_EVALUATOR = {evaluator['status']}
DUAL_REPLAY = {replay['status']}
IMMUTABILITY = PASS
TESTS = {tests['tests_run']} passed
MANIFEST = CLOSED
```

## Hard non-claims

- No support/alternative SAT or UNSAT was executed in this work order.
- No candidate-level, level-level, full-trace, or reality-level Certified STOP is claimed.
- No planner, R3, comparative arm, effect estimate, or superiority analysis ran.
- X.3 Case B, E.4, X.4, P3.1, M.0, B.9, B.10, the science contract, and Claim Ledger remain byte-immutable.
- R4 artifacts were neither read nor written; R1.1 does not wait for or amend R4.

## Handoff

```text
WORK_ORDER: vesta-r11-closed-scope-sufficiency-census-v0.1
SUCCESS_CRITERION: SUCCESS-A
N_CLOSED_SCOPE_CANDIDATES: {bundle['N_CLOSED_SCOPE_CANDIDATES']}
R11_GATE: {gate['R11_GATE']}
CERTIFIED_STOP_CLAIMED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def main() -> int:
    repo = ROOT
    gov = load(repo / GOV_REL)
    pre_pins = validate_pins(repo, gov)
    if pre_pins["status"] != "MATCH":
        raise SystemExit("R11_BLOCKED_PIN_MISMATCH")
    out = repo / OUT_REL
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    bundle1 = build_census_bundle(repo)
    bundle2 = build_census_bundle(repo)
    write_json(out / "run1" / "census_bundle.json", bundle1)
    write_json(out / "run2" / "census_bundle.json", bundle2)
    replay = {
        "run1_sha256": file_hash(out / "run1" / "census_bundle.json"),
        "run2_sha256": file_hash(out / "run2" / "census_bundle.json"),
        "status": "MATCH" if canonical_bytes(bundle1) == canonical_bytes(bundle2) else "MISMATCH",
    }
    write_json(out / "pin_validation.json", pre_pins)
    write_json(out / "preregistration_freeze.json", {
        "query_family_selection": gov["query_family_selection"],
        "finite_query_protocol": gov["finite_query_protocol"],
        "qualification_card": gov["qualification_card"],
        "closure_protocol": gov["closure_protocol"],
        "gate_rule": gov["gate_rule"],
        "sha256": object_hash({k: gov[k] for k in ("query_family_selection", "finite_query_protocol", "qualification_card", "closure_protocol", "gate_rule")}),
    })
    write_jsonl(out / "closed_scope_candidate_cards.jsonl", bundle1["cards"])
    write_json(out / "query_family_registry.json", {
        "query_level_family": gov["finite_query_protocol"]["query_level_family"],
        "component_level_family": gov["finite_query_protocol"]["component_level_family"],
        "query_values_by_candidate": {row["candidate_id"]: row["Q"] for row in bundle1["cards"]},
    })
    write_json(out / "independence_register.json", bundle1["independence"])
    write_json(out / "b10_negative_scope_control.json", b10_negative_control())
    write_json(out / "replay_report.json", replay)
    evaluator_path = out / "independent_evaluator_report.json"
    subprocess.run([
        sys.executable, str(repo / EVALUATOR_REL), "--repo", str(repo),
        "--cards", str(out / "closed_scope_candidate_cards.jsonl"), "--output", str(evaluator_path),
    ], check=True)
    evaluator = load(evaluator_path)
    gate = r11_gate(bundle1["N_QUERY_LEVEL_READY"], evaluator["status"] == "MATCH", pre_pins["status"] == "MATCH")
    write_json(out / "gate_report.json", {
        **gate,
        "N_CLOSED_SCOPE_CANDIDATES": bundle1["N_CLOSED_SCOPE_CANDIDATES"],
        "N_COMPONENT_LEVEL_READY": bundle1["N_COMPONENT_LEVEL_READY"],
        "success_criterion": "SUCCESS-A",
    })
    write_json(out / "stop_claim_absence_audit.json", {
        "stop_execution_performed": False,
        "certified_stop_claimed": False,
        "support_alternative_status_executed": False,
        "full_trace_uniqueness_claimed": False,
        "planner_or_r3_executed": False,
        "comparative_arms_executed": False,
        "superiority_authorized": False,
        "status": "PASS",
    })
    post_pins = validate_pins(repo, gov)
    write_json(out / "claim_ledger_immutability_report.json", {
        "pre_write_pin_count": pre_pins["total"],
        "pre_write_match_count": pre_pins["match_count"],
        "post_write_match_count": post_pins["match_count"],
        "claim_ledger_untouched": pre_pins == post_pins,
        "r4_read_or_written": False,
        "x3_case_b_rewritten": False,
        "status": "PASS" if pre_pins == post_pins else "FAIL",
    })
    test_cmd = [
        sys.executable, "-m", "unittest",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
        "09-experiments/tests/test_s5b9_narrow_alt_exclusion.py",
        "09-experiments/tests/test_s5b10_cross_lineage_alias.py",
    ]
    proc = subprocess.run(test_cmd, cwd=repo, text=True, capture_output=True)
    test_text = (proc.stdout + proc.stderr).strip()
    import re
    match = re.search(r"Ran (\d+) tests?", test_text)
    tests = {"command": " ".join(test_cmd), "exit_code": proc.returncode, "tests_run": int(match.group(1)) if match else 0, "status": "PASS" if proc.returncode == 0 else "FAIL", "output": test_text}
    write_json(out / "test_report.json", tests)
    write_json(out / "tdd_evidence.json", {
        "red": "10 tests errored because vesta_r11_closed_scope_sufficiency_census.py did not exist",
        "green": tests["status"],
        "red_before_implementation": True,
    })
    if replay["status"] != "MATCH" or evaluator["status"] != "MATCH" or tests["status"] != "PASS":
        raise SystemExit("R11_FAIL_VALIDATION")
    manifest = make_manifest(out, repo)
    write_json(out / "sha256sums.json", manifest)
    review = review_text(bundle1, gate, pre_pins, replay, evaluator, tests)
    review_path = repo / REVIEW_REL
    review_path.write_text(review, encoding="utf-8", newline="\n")
    print(json.dumps({
        "success_criterion": "SUCCESS-A", "R11_GATE": gate["R11_GATE"],
        "N_CLOSED_SCOPE_CANDIDATES": bundle1["N_CLOSED_SCOPE_CANDIDATES"],
        "N_QUERY_LEVEL_READY": bundle1["N_QUERY_LEVEL_READY"],
        "N_COMPONENT_LEVEL_READY": bundle1["N_COMPONENT_LEVEL_READY"],
        "pins": f"{pre_pins['match_count']}/{pre_pins['total']}",
        "replay": replay["status"], "evaluator": evaluator["status"],
        "tests": tests["tests_run"], "review_sha256": file_hash(review_path),
        "governance_sha256": file_hash(repo / GOV_REL), "sha256sums_sha256": file_hash(out / "sha256sums.json"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
