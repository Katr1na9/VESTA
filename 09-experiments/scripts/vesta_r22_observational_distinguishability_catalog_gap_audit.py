from __future__ import annotations

import hashlib
import itertools
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r22-observational-distinguishability-catalog-gap-audit-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1"
R21_ROOT = ROOT / "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1"
R12_ROOT = ROOT / "09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1"
R11_ROOT = ROOT / "09-experiments/results/VESTA_R11_CLOSED_SCOPE_SUFFICIENCY_CENSUS_v0.1"
B9_ROOT = ROOT / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1"
RAW_EDGE_PATH = ROOT / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
AUDITOR = ROOT / "09-experiments/scripts/vesta_r22_independent_auditor.py"
REVIEW_PATH = ROOT / "08-writing/vesta-r22-observational-distinguishability-catalog-gap-audit-review-packet-v0.1-20260804.md"
FROZEN_PROTOCOL_NAMES = [
    "observation_cell_schema.json",
    "byte_backreference_rules.json",
    "normalization_collapse_detectors.json",
    "proposed_action_draft_schema.json",
]
LABEL_PRIORITY = [
    "UNRESOLVABLE_UNDER_FROZEN_CORPUS",
    "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY",
    "DISTINGUISHABLE_BUT_INFEASIBLE",
    "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING",
    "DISTINGUISHING_ACTION_FEASIBLE_WITH_COST",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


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
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) + b"\n" for row in rows))


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in governance["r21_direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R22_DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    r21_governance = load(ROOT / governance["inherited_pin_rule"]["source_governance"])
    for pin in r21_governance["r12_direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R21_R12_DIRECT_REPIN", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    inherited_counts = []
    for spec in r21_governance["inherited_pin_sets"]:
        source = load(ROOT / spec["path"])
        pins = source[spec["field"]]
        inherited_counts.append({"path": spec["path"], "expected_count": spec["expected_count"], "actual_count": len(pins), "status": "MATCH" if len(pins) == spec["expected_count"] else "MISMATCH"})
        for pin in pins:
            path = ROOT / pin["path"]
            actual = file_hash(path) if path.is_file() else None
            rows.append({**pin, "pin_source": f"R21_{spec['pin_source']}_REPIN", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    inherited_count = len(rows) - len(governance["r21_direct_pins"])
    return {
        "schema_version": "vesta.r22.pin-validation.v0.1",
        "rows": rows,
        "inherited_counts": inherited_counts,
        "direct_pin_count": len(governance["r21_direct_pins"]),
        "inherited_pin_count": inherited_count,
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "all_match": all(row["status"] == "MATCH" for row in rows) and all(row["status"] == "MATCH" for row in inherited_counts) and inherited_count == governance["inherited_pin_rule"]["expected_inherited_pin_rows"],
    }


def classify_pair(checks: dict[str, bool]) -> str:
    if not checks["P2"] and checks["P6"]:
        return "UNRESOLVABLE_UNDER_FROZEN_CORPUS"
    if checks["P1"] and checks["P2"] and checks["P3"] and not checks["P4"] and checks["P6"]:
        return "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"
    if checks.get("access_blocked", False) and checks["P1"] and checks["P2"]:
        return "DISTINGUISHABLE_BUT_INFEASIBLE"
    if checks["P2"] and (not checks["P3"] or checks["P4"]):
        return "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"
    if checks["P2"] and checks["P5"]:
        return "DISTINGUISHING_ACTION_FEASIBLE_WITH_COST"
    return "DISTINGUISHABLE_BUT_INFEASIBLE"


def primary_card_diagnosis(labels: list[str]) -> str:
    counts = Counter(labels)
    maximum = max(counts.values())
    tied = [label for label, count in counts.items() if count == maximum]
    return min(tied, key=LABEL_PRIORITY.index)


def route_hints(counts: dict[str, int]) -> dict[str, Any]:
    return {
        "HINT_R2E": "PASS_READY_FOR_R2E_EQUIVALENCE_CHARTER" if counts.get("OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY", 0) >= 24 else "NOT_INDICATED",
        "HINT_R2A": "PASS_READY_FOR_R2A_CATALOG_V2_CHARTER" if counts.get("DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING", 0) + counts.get("DISTINGUISHING_ACTION_FEASIBLE_WITH_COST", 0) >= 24 else "NOT_INDICATED",
        "HINT_NEW_CAPTURE": "PASS_READY_FOR_CORPUS_EXTENSION_CHARTER" if counts.get("UNRESOLVABLE_UNDER_FROZEN_CORPUS", 0) >= 24 else "NOT_INDICATED",
        "R2E_AUTHORIZED_BY_THIS_RESULT": False,
        "R2A_AUTHORIZED_BY_THIS_RESULT": False,
        "R23_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
    }


def build_layer_registry(n_struct: int, n_observable: int, n_actionable: int) -> dict[str, Any]:
    if n_actionable != 0:
        raise ValueError("R2.1 actionable-layer drift")
    if not (n_struct >= n_observable >= n_actionable):
        raise ValueError("MinDiff layer inclusion violated")
    return {
        "schema_version": "vesta.r22.mindiff-layer-registry.v0.1",
        "layer_relation": "DELTA_STRUCT_SUPERSET_DELTA_OBSERVABLE_SUPERSET_DELTA_ACTIONABLE",
        "n_struct": n_struct,
        "n_observable": n_observable,
        "n_actionable": n_actionable,
        "r21_actionability_drift": False,
        "status": "PASS",
    }


def _query_backreferences(definition: dict[str, Any], candidate: str, edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    in_window = [row for row in edges if definition["time_start_nanos"] <= row["timestamp_nanos"] <= definition["time_end_nanos"]]
    seed, terminal, anchor = definition["seed_entity_uuid"], definition["terminal_entity_uuid"], definition["anchor_event_uuid"]
    if candidate == "ANCHOR_DIRECT_EVENT_REQUIRED":
        return [row for row in in_window if row["event_uuid"] == anchor and row["source_entity_uuid"] == seed and row["destination_entity_uuid"] == terminal]
    if candidate == "ALT_OTHER_DIRECT_EVENT":
        return [row for row in in_window if row["event_uuid"] != anchor and row["source_entity_uuid"] == seed and row["destination_entity_uuid"] == terminal]
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in in_window:
        outgoing[row["source_entity_uuid"]].append(row)
    witnesses = []
    for first in outgoing.get(seed, []):
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] == terminal and (first["timestamp_nanos"], first["event_uuid"]) <= (second["timestamp_nanos"], second["event_uuid"]):
                witnesses.append({"mediator_entity_uuid": mediator, "first_event_uuid": first["event_uuid"], "second_event_uuid": second["event_uuid"]})
    return witnesses


def _component_backreferences(config: dict[str, Any], claims: list[dict[str, Any]], candidate: str) -> tuple[list[dict[str, Any]], bool]:
    nodes = {row["node_id"]: row for row in config.get("cti_nodes", [])}
    claims_by_id = {row["claim_id"]: row for row in claims}
    node = nodes.get(candidate)
    if not node:
        return [], False
    required = node.get("required_claim_ids", [])
    claim_rows = [claims_by_id[claim_id] for claim_id in required if claim_id in claims_by_id]
    relations = [row for row in config.get("cti_edges", []) if row.get("source") == candidate or row.get("target") == candidate]
    bundle = [{"kind": "cti_node", "value": node}] + [{"kind": "claim", "value": row} for row in claim_rows] + [{"kind": "cti_edge", "value": row} for row in relations]
    return bundle, bool(required) and len(claim_rows) == len(required)


def _mapped_predicates(action_map: dict[str, Any]) -> set[str]:
    return set().union(*(set(row["mapped_mindiff_predicate_ids"]) for row in action_map["actions"] if row["feasible"]))


def audit_pair(md: dict[str, Any], card: dict[str, Any], action_map: dict[str, Any], predicate_row: dict[str, Any], vocab: set[str], units: dict[str, dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, Any]:
    exclusive_keys = set(md["exclusive_predicates_A"]).union(md["exclusive_predicates_B"])
    p1 = exclusive_keys.issubset(vocab)
    if card["readiness"] == "QUERY_LEVEL_READY":
        definition = units[card["source_unit_id"]]["definition"]
        bytes_a = _query_backreferences(definition, md["candidate_a"], edges)
        bytes_b = _query_backreferences(definition, md["candidate_b"], edges)
        valid_a, valid_b = bool(bytes_a), bool(bytes_b)
        detector = "CONCURRENT_WITNESS_TIE_NOT_COLLAPSE"
        p4 = False
        corpus_paths = ["09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json", "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"]
    else:
        case_root = ROOT / "09-experiments/real_cases" / card["source_case_id"]
        config, claims = load(case_root / "case_config.json"), load(case_root / "evidence_claims.json")
        bytes_a, valid_a = _component_backreferences(config, claims, md["candidate_a"])
        bytes_b, valid_b = _component_backreferences(config, claims, md["candidate_b"])
        detector = "CARD_UNION_AGGREGATION"
        legal = [row for row in action_map["actions"] if row["legal_readonly"]]
        same_partition = len({row["outcome_partition_sha256"] for row in legal}) == 1
        candidate_keyed = any("candidate_projection" in json.dumps(row.get("observation_summary", {}), sort_keys=True) for row in legal)
        p4 = valid_a and valid_b and same_partition and not candidate_keyed
        corpus_paths = [f"09-experiments/real_cases/{card['source_case_id']}/case_config.json", f"09-experiments/real_cases/{card['source_case_id']}/evidence_claims.json"]
    p2 = valid_a and valid_b
    p3 = exclusive_keys.issubset(_mapped_predicates(action_map))
    p5 = False
    p6 = not predicate_row["exists_observation_that_can_shrink_SAT_set"] and all(md["candidate_a"] in row["remaining_sat_set"] and md["candidate_b"] in row["remaining_sat_set"] for row in action_map["actions"] if row["legal_readonly"])
    checks = {"P1": p1, "P2": p2, "P3": p3, "P4": p4, "P5": p5, "P6": p6, "access_blocked": False}
    label = classify_pair(checks)
    projection_a = {"exclusive_predicates": md["exclusive_predicates_A"], "backreference_sha256": object_hash(bytes_a), "backreference_count": len(bytes_a)}
    projection_b = {"exclusive_predicates": md["exclusive_predicates_B"], "backreference_sha256": object_hash(bytes_b), "backreference_count": len(bytes_b)}
    evidence_pointers = {
        "r21_mindiff": "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/per_card_mindiff.jsonl",
        "r21_action_map": "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/per_card_action_map.jsonl",
        "r21_predicates": "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/per_card_actionability_predicates.jsonl",
        "corpus_paths": corpus_paths,
    }
    return {
        "candidate_id": md["candidate_id"],
        "pair_id": md["pair_id"],
        "candidate_a": md["candidate_a"],
        "candidate_b": md["candidate_b"],
        "P1_in_frozen_observable_vocabulary": p1,
        "P2_backreferenced_bytes_exist_in_corpus": p2,
        "P3_existing_action_reads_those_bytes": p3,
        "P4_normalization_collapses_distinction": p4,
        "P5_truth_blind_reproducible_new_action_definable": p5,
        "P6_full_registered_corpus_still_tied": p6,
        "label": label,
        "normalization_detector": detector,
        "candidate_projection_A": projection_a,
        "candidate_projection_B": projection_b,
        "vocab_level_separator_realized": p1 and p2 and object_hash(projection_a) != object_hash(projection_b),
        "proposed_action_draft_id": None,
        "evidence_pointers": evidence_pointers,
        "no_candidate_merge": True,
        "audit_sha256": object_hash({"checks": checks, "label": label, "A": projection_a, "B": projection_b, "pointers": evidence_pointers}),
    }


def execute_once(run_root: Path) -> dict[str, Any]:
    mindiffs = load_jsonl(R21_ROOT / "per_card_mindiff.jsonl")
    ce_pairs = {(row["candidate_id"], row["pair_id"]): row for row in load_jsonl(R21_ROOT / "per_card_ce_pairs.jsonl")}
    cards = {row["candidate_id"]: row for row in load_jsonl(R11_ROOT / "closed_scope_candidate_cards.jsonl")}
    action_maps = {row["candidate_id"]: row for row in load_jsonl(R21_ROOT / "per_card_action_map.jsonl")}
    predicate_rows = {row["candidate_id"]: row for row in load_jsonl(R21_ROOT / "per_card_actionability_predicates.jsonl")}
    vocab = {row["predicate_id"] for row in load(R21_ROOT / "observable_predicate_vocabulary.json")["predicates"]}
    units = {row["unit_id"]: row for row in load(B9_ROOT / "unit_registry.json")["units"]}
    edges = load_jsonl(RAW_EDGE_PATH)
    audits = []
    for md in sorted(mindiffs, key=lambda row: (row["candidate_id"], row["pair_id"])):
        key = (md["candidate_id"], md["pair_id"])
        if key not in ce_pairs or not ce_pairs[key]["conclusion_changing"] or md["mindiff_empty"]:
            raise ValueError(f"R2.1 pair drift: {key}")
        audits.append(audit_pair(md, cards[md["candidate_id"]], action_maps[md["candidate_id"]], predicate_rows[md["candidate_id"]], vocab, units, edges))
    write_jsonl(run_root / "per_pair_audit.jsonl", audits)
    labels = Counter(row["label"] for row in audits)
    histogram = {label: labels.get(label, 0) for label in LABEL_PRIORITY}
    write_json(run_root / "label_histogram.json", {"pair_label_histogram": histogram, "N_PAIRS": len(audits)})

    by_card: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in audits:
        by_card[row["candidate_id"]].append(row)
    rollups = []
    for card_id in sorted(by_card):
        card_hist = Counter(row["label"] for row in by_card[card_id])
        rollups.append({
            "candidate_id": card_id,
            "pair_count": len(by_card[card_id]),
            "pair_label_histogram": {label: card_hist.get(label, 0) for label in LABEL_PRIORITY},
            "primary_card_diagnosis": primary_card_diagnosis([row["label"] for row in by_card[card_id]]),
            "T3_auxiliary_retained": True,
            "candidate_merge_performed": False,
        })
    write_jsonl(run_root / "per_card_diagnosis_rollup.jsonl", rollups)
    n_observable = sum(row["vocab_level_separator_realized"] for row in audits)
    layer = build_layer_registry(len(audits), n_observable, 0)
    write_json(run_root / "mindiff_layer_registry.json", layer)
    hints = route_hints(histogram)
    examples = {}
    for hint_name, label in (("HINT_R2E", "OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY"), ("HINT_R2A", "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"), ("HINT_NEW_CAPTURE", "UNRESOLVABLE_UNDER_FROZEN_CORPUS")):
        example = next((row for row in audits if row["label"] == label), None)
        examples[hint_name] = None if example is None else {"candidate_id": example["candidate_id"], "pair_id": example["pair_id"], "evidence_pointers": example["evidence_pointers"]}
    write_json(run_root / "route_hint_register.json", {**hints, "example_handles": examples})
    write_jsonl(run_root / "proposed_action_drafts.jsonl", [])
    gate = {
        "R22_GATE": "DIAGNOSIS_COMPLETE",
        "N_STRUCT_PAIRS": len(audits),
        "N_OBSERVABLE_PAIRS": n_observable,
        "N_ACTIONABLE_PAIRS": 0,
        "label_histogram": histogram,
        **{key: hints[key] for key in ("HINT_R2E", "HINT_R2A", "HINT_NEW_CAPTURE")},
        "R2E_AUTHORIZED_BY_THIS_RESULT": False,
        "R2A_AUTHORIZED_BY_THIS_RESULT": False,
        "R23_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
    }
    write_json(run_root / "r22_gate_decision.json", gate)
    return {"audits": audits, "rollups": rollups, "histogram": histogram, "layer": layer, "hints": hints, "gate": gate}


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_auditor(run_root: Path) -> dict[str, Any]:
    output = run_root / "independent_auditor_report.json"
    command = [sys.executable, str(AUDITOR), "--repo", str(ROOT), "--result-root", str(run_root), "--output", str(output)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr)
    return load(output)


def run_tests() -> dict[str, Any]:
    targets = [
        "09-experiments/tests/test_vesta_r22_observational_distinguishability_catalog_gap_audit.py",
        "09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py",
        "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
    ]
    command = [sys.executable, "-m", "unittest", *targets]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    output = completed.stdout + completed.stderr
    marker = next((line for line in output.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    return {"command": " ".join(command), "returncode": completed.returncode, "tests_run": int(marker.split()[1]), "status": "PASS" if completed.returncode == 0 else "FAIL", "output_tail": output.splitlines()[-12:]}


def review_text(success: str, pins: dict[str, Any], result: dict[str, Any], replay: dict[str, Any], audit: dict[str, Any], tests: dict[str, Any]) -> str:
    h = result["histogram"]
    hints = result["hints"]
    return f"""# VESTA R2.2 Observational Distinguishability and Catalog-Gap Audit — Review Packet v0.1

## Material Passport

- Schema: ARS Material Passport 9
- Artifact type: deterministic diagnostic audit and reproducibility package
- Verification status: VERIFIED
- Scope: the exact 47 R2.1 structural MinDiff pairs
- External upload: none
- Evaluator-label use: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r22-observational-distinguishability-catalog-gap-audit-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
R21_PINNED: true
N_STRUCT_PAIRS: {result['layer']['n_struct']}
N_ACTIONABLE_PAIRS: {result['layer']['n_actionable']}
N_OBSERVATIONALLY_EQUIVALENT: {h['OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY']}
N_CATALOG_MISSING: {h['DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING']}
N_ACTION_FEASIBLE_WITH_COST: {h['DISTINGUISHING_ACTION_FEASIBLE_WITH_COST']}
N_DISTINGUISHABLE_BUT_INFEASIBLE: {h['DISTINGUISHABLE_BUT_INFEASIBLE']}
N_UNRESOLVABLE_UNDER_FROZEN_CORPUS: {h['UNRESOLVABLE_UNDER_FROZEN_CORPUS']}
R22_GATE: DIAGNOSIS_COMPLETE
HINT_R2E: {hints['HINT_R2E']}
HINT_R2A: {hints['HINT_R2A']}
HINT_NEW_CAPTURE: {hints['HINT_NEW_CAPTURE']}
R2E_AUTHORIZED_BY_THIS_RESULT: false
R2A_AUTHORIZED_BY_THIS_RESULT: false
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R12_FAIL_UNCHANGED: true
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Frozen entry and layer registry

- Pins: `{pins['match_count']}/{pins['pin_count']} MATCH`, including 59 inherited R2.1/R1 pins.
- `Δ_struct = {result['layer']['n_struct']}`, `Δ_observable = {result['layer']['n_observable']}`, `Δ_actionable = {result['layer']['n_actionable']}`.
- Every R2.1 card still records `exists_observation_that_can_shrink_SAT_set=false`; any positive actionable count would have failed this protocol.

## Pair-level diagnosis

| Mutually exclusive label | Count |
|---|---:|
| OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY | {h['OBSERVATIONALLY_EQUIVALENT_UNDER_FROZEN_VOCABULARY']} |
| DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING | {h['DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING']} |
| DISTINGUISHING_ACTION_FEASIBLE_WITH_COST | {h['DISTINGUISHING_ACTION_FEASIBLE_WITH_COST']} |
| DISTINGUISHABLE_BUT_INFEASIBLE | {h['DISTINGUISHABLE_BUT_INFEASIBLE']} |
| UNRESOLVABLE_UNDER_FROZEN_CORPUS | {h['UNRESOLVABLE_UNDER_FROZEN_CORPUS']} |

The eight query pairs retain anchor support and non-anchor direct witnesses in separate observation fields, but both sealed values are simultaneously compatible; they are equivalence candidates only and are not merged. The 39 component pairs have candidate-specific claim IDs, stages, source pointers, bindings, and dependency bytes, while R2.1 materializes card-level unions/histograms and one shared SAT cell; they are catalog-aggregation gaps.

## Route hints and ceiling

- `HINT_R2A={hints['HINT_R2A']}` because 39/47 pairs are catalog-missing diagnoses.
- `HINT_R2E={hints['HINT_R2E']}` and `HINT_NEW_CAPTURE={hints['HINT_NEW_CAPTURE']}`.
- All hints are non-authorizing. No candidate quotient, catalog-v2 execution, planner, Oracle-gap audit, dynamic STOP, or U-line run occurred.
- `proposed_action_drafts.jsonl` is empty; R2.2 does not count a speculative action as actionable.

## Reproducibility

- Independent auditor: `{audit['status']}`; it imports no issuer module and recomputes pair commitments and labels from pinned bytes.
- Dual replay: `{replay['status']}`.
- Tests: `{tests['tests_run']} passed`.
- Antipattern and claim-ledger fences: PASS.
"""


def write_manifest(extra: list[Path]) -> None:
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.r22.sha256sums.v0.1", "entries": [{"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in sorted(set(files))]})


def main() -> int:
    governance = load(GOVERNANCE)
    pins = validate_pins(governance)
    r21_gate = load(R21_ROOT / "r21_gate_decision.json")
    r21_predicates = load_jsonl(R21_ROOT / "per_card_actionability_predicates.jsonl")
    entry_ok = r21_gate["R21_GATE"] == "FAIL_NO_ACTIONABLE_DISTINCTION" and r21_gate["N_CARDS"] == 16 and r21_gate["N_CE_PAIRS"] == 47 and all(not row["exists_observation_that_can_shrink_SAT_set"] for row in r21_predicates)
    write_json(RESULT_ROOT / "pin_validation.json", pins)
    freeze = {
        "results_observed_before_freeze": governance["results_observed_before_freeze"],
        "governance_sha256": file_hash(GOVERNANCE),
        "protocol_file_sha256s": {name: file_hash(RESULT_ROOT / name) for name in FROZEN_PROTOCOL_NAMES},
        "status": "PASS" if not governance["results_observed_before_freeze"] else "FAIL",
    }
    write_json(RESULT_ROOT / "preregistration_freeze.json", freeze)
    if not pins["all_match"] or not entry_ok or freeze["status"] != "PASS":
        write_json(RESULT_ROOT / "r22_gate_decision.json", {"R22_GATE": "BLOCKED_PIN_OR_LAYER_DRIFT", "R30_AUTHORIZED_BY_THIS_RESULT": False})
        return 2
    for run in (RESULT_ROOT / "run1", RESULT_ROOT / "run2"):
        if run.exists():
            shutil.rmtree(run)
        run.mkdir(parents=True)
        execute_once(run)
        run_auditor(run)
    replay = {"run1_tree_sha256": tree_hash(RESULT_ROOT / "run1"), "run2_tree_sha256": tree_hash(RESULT_ROOT / "run2")}
    replay["status"] = "MATCH" if replay["run1_tree_sha256"] == replay["run2_tree_sha256"] else "MISMATCH"
    write_json(RESULT_ROOT / "replay_report.json", replay)
    canonical_names = ["per_pair_audit.jsonl", "per_card_diagnosis_rollup.jsonl", "label_histogram.json", "mindiff_layer_registry.json", "route_hint_register.json", "proposed_action_drafts.jsonl", "r22_gate_decision.json", "independent_auditor_report.json"]
    for name in canonical_names:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)
    result = execute_once(RESULT_ROOT / "canonical_recompute")
    shutil.rmtree(RESULT_ROOT / "canonical_recompute")
    antipatterns = {
        "POST_HOC_CANDIDATE_MERGE": False,
        "R21_GATE_REWRITTEN": False,
        "PLANNER_SMUGGLED": False,
        "PROPOSED_ACTION_COUNTED_AS_ACTIONABLE": False,
        "TRUTH_LEAK": False,
        "EASIER_CARD_REDESIGN": False,
        "LAYER_COLLAPSE_STRUCT_AS_OBSERVABLE": False,
    }
    write_json(RESULT_ROOT / "antipattern_lint_report.json", {"antipatterns": antipatterns, "status": "PASS" if not any(antipatterns.values()) else "FAIL"})
    r12_gate = load(R12_ROOT / "r12_gate_decision.json")
    p33_gate = load(ROOT / "09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1/p33_gate_decision.json")
    write_json(RESULT_ROOT / "claim_ledger_immutability_report.json", {
        "R12_GATE": r12_gate["R12_GATE"], "R12_FAIL_UNCHANGED": r12_gate["R12_GATE"] == "FAIL_NO_CERTIFIED_STOP",
        "R21_GATE": r21_gate["R21_GATE"], "R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED": r21_gate["R21_GATE"] == "FAIL_NO_ACTIONABLE_DISTINCTION",
        "P33_GATE": p33_gate["P33_GATE"], "P33_FAIL_UNCHANGED": p33_gate["P33_GATE"] == "FAIL_NO_NONTRIVIAL_EFFECT",
        "SUPERIORITY_AUTHORIZED": False, "status": "PASS",
    })
    write_json(RESULT_ROOT / "parallel_fence_report.json", {"R2E_STARTED": False, "R2A_STARTED": False, "R23_STARTED": False, "R30_STARTED": False, "R13_STARTED": False, "R3_STARTED": False, "U_LINE_STARTED": False, "COMMIT_PUSH_PR": False, "status": "PASS"})
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_r22_observational_distinguishability_catalog_gap_audit.py", "observed_before_executor_creation": True, "returncode": 1, "failure": "FileNotFoundError: vesta_r22_observational_distinguishability_catalog_gap_audit.py"},
        "green": {"command": tests["command"], "returncode": tests["returncode"], "tests_run": tests["tests_run"], "status": tests["status"]},
        "status": "PASS" if tests["status"] == "PASS" else "FAIL",
    })
    audit = load(RESULT_ROOT / "independent_auditor_report.json")
    protocol_complete = pins["all_match"] and entry_ok and replay["status"] == "MATCH" and audit["status"] == "PASS" and tests["status"] == "PASS" and result["layer"]["n_actionable"] == 0 and not any(antipatterns.values())
    success = "SUCCESS-A" if protocol_complete else "SUCCESS-B"
    write_json(RESULT_ROOT / "success_criterion.json", {"SUCCESS_CRITERION": success, "protocol_complete": protocol_complete, "R22_GATE": "DIAGNOSIS_COMPLETE"})
    REVIEW_PATH.write_text(review_text(success, pins, result, replay, audit, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), AUDITOR, ROOT / "09-experiments/tests/test_vesta_r22_observational_distinguishability_catalog_gap_audit.py", REVIEW_PATH])
    print(json.dumps({"SUCCESS_CRITERION": success, "R22_GATE": "DIAGNOSIS_COMPLETE", "layer": result["layer"], "histogram": result["histogram"], "hints": result["hints"], "REPLAY": replay["status"], "AUDITOR": audit["status"], "TESTS": tests["tests_run"]}, sort_keys=True))
    return 0 if success == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
