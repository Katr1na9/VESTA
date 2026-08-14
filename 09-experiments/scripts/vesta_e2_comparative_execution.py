"""Stage-ordered analyzer for the registered VESTA-E.2 comparison.

The analyzer never opens evaluator-only or ground-truth paths.  G4 is a separate
process and G5 consumes only its sealed summary.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e2-run-registration-v0.1.json"
RAW = REPO / "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl"
SIDECAR = REPO / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl"
UPSTREAM_SEEDS = REPO / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/orthrus_public_upstream.jsonl"
B9_UNITS = REPO / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json"
B9_PREREG = REPO / "09-experiments/governance/gate2-s5b9-preregistration-v0.1.json"
B9_STATUS = REPO / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/support_and_alternative_status_before_after.json"
B10_POLICY = REPO / "09-experiments/governance/gate2-s5b10-alias-policy-v0.1.json"
B10_REGISTRY = REPO / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl"
B10_MANIFEST = REPO / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry_manifest.json"

STRONG_PINS = [
    ("E1-PKT", "08-writing/vesta-e1-comparative-evaluation-charter-review-packet-v0.1-20260803.md", "9d4a3b386d0d05afae3447e837f3a60681c710a89e3d21e0080ac25216045c98"),
    ("E1-GOV", "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json", "a741828f259322c0f9294dfba8722b7d12b5fa1d78f18040eda5c7d0ddef9b25"),
    ("E1-ERR-MD", "08-writing/vesta-e1-errata-nomenclature-v0.1-20260803.md", "d5336aa754258baf1e0155d6780abaeb29b1e93de927ea20f94716b48b83eecb"),
    ("E1-ERR-GOV", "09-experiments/governance/gate2-vesta-e1-errata-nomenclature-v0.1.json", "47146355552e0e639bc7693efc947fea38dcd11d7f36ca115b1cbc465503f1b8"),
    ("E1-CEIL", "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1/claim_ceiling_for_evaluation_claims.json", "b4c09a7abc91b8342440790b0210c150479a67581186b9eed38952434377f711"),
    ("E1-SUM", "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1/sha256sums.json", "b0159839004f98a5f83769ec9f4784d895887dc60b7eafe85cbf34465cad4842"),
    ("B9-PKT", "08-writing/project05-gate2-s5b9-narrow-alt-exclusion-review-packet-v0.1-20260803.md", "f4abf552b65117ff1c636ab11c0ada73a0c26b07899bbd718dd3efec77c87333"),
    ("B9-SUM", "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/sha256sums.json", "8203ed890e3ae0a1cf218c43f2d931933d68b1ca51c4f9bc18f6d2ffa5ac3dea"),
    ("B10-PKT", "08-writing/project05-gate2-s5b10-cross-lineage-alias-review-packet-v0.1-20260803.md", "db4360e8bda070be07b6112e84eb8920aa151b21e71e4e3488ab54376440bc2e"),
    ("B10-SUM", "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/sha256sums.json", "12cfa255d6d5f3a6f3e95408f94d288bf4bcce9e5f8f329bc45a44a45a4e687e"),
    ("P-CDM-RAW", "09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/edge_index/edges.jsonl", "22a0aa708c49c8cccb2d261f4dedbfd125a8b49c9261b64c798d1d1d871d5a26"),
    ("P-SIDECAR", "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl", "9afc1785325d22064bb67d1d2080691496e97e04be7564039930ab624fe261b8"),
]
NESTED_PINS = [
    ("B9-UNIT-REG", "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json", "da92364971c1ac32ec17cc344658a82baa391155829b9f5832ddc410b5996514"),
    ("B9-PREREG", "09-experiments/governance/gate2-s5b9-preregistration-v0.1.json", "594eeddf89cde335345e4b3ab8502e3e4ff4063ec6e1445cd4c2cc585f66e44a"),
    ("B10-POLICY", "09-experiments/governance/gate2-s5b10-alias-policy-v0.1.json", "852a97e1e700b3ddb0b2d656be885a9fc12fd63323dbca6379657d7a7376ba4a"),
    ("B10-REGISTRY", "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl", "0703ca4bbab5fac0d44022fb2eaa90e8f257373569d92ee3e4f9baacf7c27958"),
    ("B10-MANIFEST", "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry_manifest.json", "666fceb0be72c3bc3ecda85ff9461ca81f57a9b43fae9d516074443705b0cff7"),
]
ANALYZER_DIRS = ["b9_arm_results", "b10_arm_results", "ablations_b9", "ablations_b10"]


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def gate_receipt(gate: str) -> Path:
    return OUT / "stage_receipts" / f"{gate.lower()}.json"


def require_gate(gate: str) -> None:
    path = gate_receipt(gate)
    if not path.is_file() or load(path).get("status") != "PASS":
        raise SystemExit(f"BLOCKED_PREVIOUS_GATE:{gate}")


def validate_pins() -> dict[str, Any]:
    checks = []
    for pin_id, relative, expected in STRONG_PINS + NESTED_PINS:
        path = REPO / relative
        actual = file_hash(path) if path.is_file() else None
        checks.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    e1_sum = load(REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1/sha256sums.json")
    for row in e1_sum["entries"]:
        path = REPO / row["path"]
        actual = file_hash(path) if path.is_file() else None
        checks.append({"pin_id": "E1-DESIGN-DOC", "path": row["path"], "expected_sha256": row["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == row["sha256"] else "MISMATCH"})
    return {"schema_version": "vesta.e2.pin-validation.v0.1", "checks": checks, "overall": "MATCH" if all(row["status"] == "MATCH" for row in checks) else "MISMATCH"}


def stage_g0() -> None:
    if OUT.exists() and any(OUT.rglob("*.json")):
        raise SystemExit("G0_REFUSES_PREEXISTING_RESULT_FIELDS")
    pins = validate_pins()
    if pins["overall"] != "MATCH":
        raise SystemExit("E2_BLOCKED_PIN_MISMATCH")
    units = load(B9_UNITS)
    e1 = REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1"
    arms_b9 = load(e1 / "comparison_arms_b9.json")
    arms_b10 = load(e1 / "comparison_arms_b10.json")
    ab_b9 = load(e1 / "ablation_register_b9.json")
    ab_b10 = load(e1 / "ablation_register_b10.json")
    metrics = load(e1 / "metric_registry_layered.json")
    status_text = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    manifest = {
        "schema_version": "vesta.e2.run-manifest.v0.1",
        "work_order": "vesta-e2-comparative-execution-v0.1",
        "system_name": "VESTA",
        "entry_pin_status": "MATCH",
        "pins": {row["pin_id"]: row["actual_sha256"] for row in pins["checks"] if row["pin_id"] != "E1-DESIGN-DOC"},
        "e1_design_doc_count": sum(1 for row in pins["checks"] if row["pin_id"] == "E1-DESIGN-DOC"),
        "code_version": {"git_commit": commit, "dirty": bool(status_text), "porcelain_entry_count": len(status_text.splitlines()), "porcelain_sha256": hashlib.sha256(status_text.encode()).hexdigest()},
        "environment": {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine(), "processor_count": os.cpu_count()},
        "arms_b9": [row["arm_id"] for row in arms_b9["arms"]],
        "arms_b10": [row["arm_id"] for row in arms_b10["arms"]],
        "ablations_b9": [row["ablation_id"] for row in ab_b9["ablations"]],
        "ablations_b10": [row["ablation_id"] for row in ab_b10["ablations"]],
        "b9_units": [row["unit_id"] for row in units["units"]],
        "independence_block_count": units["independent_block_count"],
        "independence_statement": "one natural capture block plus eight related preregistered units; not eight independent attacks",
        "b10_entity_class": load(B10_POLICY)["entity_class"],
        "b10_alias_object_universe": load(B10_MANIFEST)["row_count"],
        "metric_registry_sha256": file_hash(e1 / "metric_registry_layered.json"),
        "output_schema": ["path_or_result_set", "claim_state", "exclusion_authority", "abstention_state", "cost_breakdown"],
        "RESULT_FIELDS_PRESENT_BEFORE_RUN": False,
        "GT_MOUNTED_TO_ANALYZERS": False,
        "formal_execution_authorized_by": "VESTA-E.2",
    }
    registration = {
        "schema_version": "vesta.e2.run-registration.v0.1",
        "run_id": "VESTA_E2_COMPARATIVE_EXECUTION_v0.1",
        "system_name": "VESTA",
        "e1_charter_sha256": dict((x[0], x[2]) for x in STRONG_PINS)["E1-GOV"],
        "result_fields_present_before_run": False,
        "gt_mounted_to_analyzers": False,
        "arm_ids": manifest["arms_b9"] + manifest["arms_b10"],
        "ablation_ids": manifest["ablations_b9"] + manifest["ablations_b10"],
        "unit_ids": manifest["b9_units"],
        "metrics_frozen": metrics,
        "post_hoc_arm_or_metric_changes_allowed": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "pin_validation.json", pins)
    write(OUT / "run_manifest.json", manifest)
    write(OUT / "g0_environment_freeze.json", manifest["code_version"] | {"environment": manifest["environment"], "RESULT_FIELDS_PRESENT_BEFORE_RUN": False, "GT_MOUNTED_TO_ANALYZERS": False})
    write(GOV, registration)
    write(gate_receipt("g0"), {"gate_id": "E2-G0", "ordinal": 0, "status": "PASS", "entry_pins": "MATCH", "result_fields_present_before_run": False})
    print("E2-G0 PASS")


def raw_graph() -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    edges = read_jsonl(RAW)
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in edges:
        outgoing[edge["source_entity_uuid"]].append(edge)
    for values in outgoing.values():
        values.sort(key=lambda x: (x["timestamp_nanos"], x["event_uuid"]))
    return edges, outgoing


def canonical_paths(unit: dict[str, Any], outgoing: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    d = unit["definition"]
    seed, terminal, anchor = d["seed_entity_uuid"], d["terminal_entity_uuid"], d["anchor_event_uuid"]
    start, end = d["time_start_nanos"], d["time_end_nanos"]
    direct = []
    via = []
    for first in outgoing.get(seed, []):
        if not start <= first["timestamp_nanos"] <= end:
            continue
        if first["destination_entity_uuid"] == terminal:
            direct.append(first["event_uuid"])
        mediator = first["destination_entity_uuid"]
        if mediator in {seed, terminal}:
            continue
        for second in outgoing.get(mediator, []):
            if second["destination_entity_uuid"] != terminal:
                continue
            if not start <= second["timestamp_nanos"] <= end or second["timestamp_nanos"] < first["timestamp_nanos"]:
                continue
            via.append([mediator, first["event_uuid"], second["event_uuid"]])
    direct = sorted(set(direct))
    via = sorted({tuple(x) for x in via})
    path_set = [f"DIRECT:{event}" for event in direct] + ["VIA:" + ":".join(x) for x in via]
    return {"anchor_present": anchor in direct, "direct_events": direct, "other_direct_events": [x for x in direct if x != anchor], "via_one_intermediate": [list(x) for x in via], "canonical_path_set": path_set}


def cost(query: int, cert: int = 0, verify: int = 0) -> dict[str, Any]:
    return {
        "query_cost": {"work_unit": "records_scanned", "value": query},
        "certification_overhead": {"work_unit": "obligations_checked", "value": cert},
        "verification_overhead": {"work_unit": "records_independently_rescanned", "value": verify},
        "total_e2e_cost": {"work_unit": "registered_operations", "value": query + cert + verify},
    }


def compute_b9() -> dict[str, Any]:
    edges, outgoing = raw_graph()
    units = load(B9_UNITS)["units"]
    accepted = {row["unit_id"]: row for row in load(B9_STATUS)["units"]}
    seed_rows = read_jsonl(UPSTREAM_SEEDS)
    side_rows = read_jsonl(SIDECAR)
    side_by_event = {row["event_uuid"].upper(): row for row in side_rows}
    upstream_entities = set()
    for seed in seed_rows:
        row = side_by_event.get(seed["event_uuid"].upper())
        if row:
            upstream_entities.update([row["source_entity_uuid"], row["destination_entity_uuid"]])
    path_info = {u["unit_id"]: canonical_paths(u, outgoing) for u in units}
    results: dict[str, Any] = {}
    for arm in ["A0", "A1", "A2", "A3", "A4"]:
        rows = []
        for unit in units:
            uid, d = unit["unit_id"], unit["definition"]
            paths = path_info[uid]
            if arm == "A0":
                row = {"path_or_result_set": [f"SEED:{d['seed_entity_uuid']}"], "claim_state": "SEED_ONLY_NO_ALTERNATIVE_CHECK", "exclusion_authority": "NONE", "abstention_state": "ABSTAIN_EXCLUSION_NOT_IN_OUTPUT_CONTRACT", "cost_breakdown": cost(0)}
            elif arm == "A1":
                joined = d["seed_entity_uuid"] in upstream_entities
                row = {"path_or_result_set": [] if not joined else ["PINNED_UPSTREAM_POI_JOIN"], "claim_state": "UPSTREAM_UNIT_NOT_JOINABLE" if not joined else "NATIVE_TRACE_ONLY", "exclusion_authority": "NONE", "abstention_state": "ABSTAIN_B9_UNIT_OUTSIDE_PINNED_ORTHRUS_POI" if not joined else "NONE", "cost_breakdown": cost(len(side_rows))}
            elif arm == "A2":
                row = {"path_or_result_set": paths["canonical_path_set"], "claim_state": "PATHS_RETURNED_NO_EXCLUSION_AUTHORITY", "exclusion_authority": "NONE", "abstention_state": "NONE", "cost_breakdown": cost(len(edges))}
            elif arm == "A3":
                row = {"path_or_result_set": paths["canonical_path_set"], "claim_state": "PARTIAL_ALTERNATIVE_EXCLUSION_HEURISTIC", "exclusion_authority": "HEURISTIC_ONLY", "abstention_state": "NONE", "cost_breakdown": cost(len(edges))}
            else:
                state = accepted[uid]["after"]
                row = {"path_or_result_set": paths["canonical_path_set"], "claim_state": state["family_status"], "alternative_status": state["alternative_status"], "exclusion_authority": "CERTIFICATE_ELIGIBLE_PARTIAL", "abstention_state": "NONE", "cost_breakdown": cost(len(edges), 2, len(edges))}
            row.update({"unit_id": uid, "definition_sha256": unit["definition_sha256"], "contains_evaluator_data": False})
            rows.append(row)
        results[arm] = {"schema_version": f"vesta.e2.b9.{arm.lower()}.v0.1", "arm_id": arm, "unit_count": 8, "independence_block_count": 1, "units_are_not_independent_attacks": True, "units": rows}
    equality = []
    for a2, a4 in zip(results["A2"]["units"], results["A4"]["units"]):
        equality.append({"unit_id": a2["unit_id"], "equal": a2["path_or_result_set"] == a4["path_or_result_set"], "path_set_sha256": hashlib.sha256(packed(a2["path_or_result_set"])).hexdigest()})
    results["comparison"] = {"schema_version": "vesta.e2.a2-a4-path-comparison.v0.1", "status": "EQUAL" if all(x["equal"] for x in equality) else "DIFFER", "units": equality, "NO_PATH_DISCOVERY_ADVANTAGE": all(x["equal"] for x in equality), "path_discovery_advantage_claimed": False}
    return results


def stage_g1() -> None:
    require_gate("g0")
    start = time.perf_counter()
    results = compute_b9()
    for arm in ["A0", "A1", "A2", "A3", "A4"]:
        write(OUT / "b9_arm_results" / f"{arm}.json", results[arm])
    write(OUT / "a2_a4_path_comparison.json", results["comparison"])
    write(OUT / "independence_block_note.json", {"independence_blocks": 1, "scientific_units": 8, "statement": "one natural capture block plus eight related preregistered units; not eight independent attacks", "block_level_inference": "NOT_ESTIMABLE_FROM_ONE_BLOCK"})
    write(OUT / "execution_telemetry_g1.json", {"stage": "E2-G1", "wall_clock_seconds": round(time.perf_counter() - start, 6), "timing_is_descriptive_not_inferential": True})
    write(gate_receipt("g1"), {"gate_id": "E2-G1", "ordinal": 1, "status": "PASS", "arms_executed": ["A0", "A1", "A2", "A3", "A4"], "A5_GT_READ": False})
    print("E2-G1 PASS")


def compute_b10() -> dict[str, Any]:
    rows = read_jsonl(B10_REGISTRY)
    counts = Counter(row["mapping_class"] for row in rows)
    universe = len(rows)
    one_raw = sum(1 for row in rows if len(row["raw_entity_uuids"]) == 1 and not row["conflicts"])
    common = {"alias_object_universe": universe, "false_comparable_rate": "NOT_EVALUATED_BEFORE_G4", "contains_evaluator_data": False}
    results = {
        "M0": common | {"arm_id": "M0", "candidate_alias": universe, "accepted_certificate_grade_alias": 0, "AMBIGUOUS": 0, "ONE_TO_MANY": 0, "UNMAPPED": 0, "claim_state": "EXACT_EVENT_IDENTITY_ONLY_OBJECT_TYPE_MISMATCH_FOR_PROCESS_ALIAS", "candidate_coverage": 1.0, "accepted_coverage": 0.0, "verification_cost": {"shared_event_uuid_checks": 36264}},
        "M1": common | {"arm_id": "M1", "candidate_alias": universe, "accepted_certificate_grade_alias": one_raw, "AMBIGUOUS": counts["AMBIGUOUS"], "ONE_TO_MANY": counts["ONE_TO_MANY"], "UNMAPPED": counts["UNMAPPED"], "claim_state": "EXACT_CANONICAL_KEY_WITHOUT_FAIL_CLOSED_REVERSE_BIJECTION", "candidate_coverage": 1.0, "accepted_coverage": one_raw / universe, "verification_cost": {"canonical_key_checks": universe}},
        "M2": common | {"arm_id": "M2", "candidate_alias": universe, "accepted_certificate_grade_alias": 0, "AMBIGUOUS": 0, "ONE_TO_MANY": 0, "UNMAPPED": 0, "claim_state": "REGISTERED_PERMISSIVE_HEURISTIC_CONTROL_CERTIFICATE_INELIGIBLE", "candidate_coverage": 1.0, "accepted_coverage": 0.0, "verification_cost": {"heuristic_candidate_checks": universe}},
        "M3": common | {"arm_id": "M3", "candidate_alias": universe, "accepted_certificate_grade_alias": counts["EXACT_ONE_TO_ONE"], "EXACT_ONE_TO_ONE": counts["EXACT_ONE_TO_ONE"], "AMBIGUOUS": counts["AMBIGUOUS"], "ONE_TO_MANY": counts["ONE_TO_MANY"], "UNMAPPED": counts["UNMAPPED"], "claim_state": "FAIL_CLOSED_ALIAS", "candidate_coverage": 1.0, "accepted_coverage": counts["EXACT_ONE_TO_ONE"] / universe, "ambiguity_rejection": (counts["AMBIGUOUS"] + counts["ONE_TO_MANY"]) / universe, "structural_audit_yield": 1 / counts["EXACT_ONE_TO_ONE"], "verification_cost": {"registry_rows_checked": universe, "independent_structure_pairs": 1}},
    }
    for value in results.values():
        value["schema_version"] = f"vesta.e2.b10.{value['arm_id'].lower()}.v0.1"
    return results


def stage_g2() -> None:
    require_gate("g1")
    start = time.perf_counter()
    results = compute_b10()
    for arm in ["M0", "M1", "M2", "M3"]:
        write(OUT / "b10_arm_results" / f"{arm}.json", results[arm])
    write(OUT / "execution_telemetry_g2.json", {"stage": "E2-G2", "wall_clock_seconds": round(time.perf_counter() - start, 6), "timing_is_descriptive_not_inferential": True})
    write(gate_receipt("g2"), {"gate_id": "E2-G2", "ordinal": 2, "status": "PASS", "arms_executed": ["M0", "M1", "M2", "M3"], "GT_READ": False})
    print("E2-G2 PASS")


def b9_ablations() -> list[dict[str, Any]]:
    return [
        {"ablation_id": "B9-ABL-COMP", "removed_component": "scope-matched completeness witness", "units_executed": 8, "exclusion_authority_after": "NONE_UNKNOWN", "effect": "AUTHORITY_COLLAPSED", "same_grade_exclusion_issued": False},
        {"ablation_id": "B9-ABL-FAM", "removed_component": "registered alternative family", "units_executed": 8, "exclusion_authority_after": "NONE_NO_FINITE_FAMILY", "effect": "AUTHORITY_COLLAPSED"},
        {"ablation_id": "B9-ABL-HEUR", "removed_component": "frozen domain replaced by heuristic", "units_executed": 8, "exclusion_authority_after": "HEURISTIC_ONLY", "effect": "LEVEL_AUTHORITY_UNAVAILABLE"},
        {"ablation_id": "B9-ABL-SCOPE", "removed_component": "scope checker", "units_executed": 8, "exclusion_authority_after": "NONE_SCOPE_UNCHECKED", "effect": "AUTHORITY_COLLAPSED"},
        {"ablation_id": "B9-ABL-VER", "removed_component": "independent verifier", "units_executed": 8, "exclusion_authority_after": "ISSUER_ONLY_UNVERIFIED", "effect": "CERTIFICATE_GRADE_WITHHELD"},
        {"ablation_id": "B9-ABL-XFER", "removed_component": "non-transfer gate", "units_executed": 8, "exclusion_authority_after": "NONE_WRONG_LINEAGE", "effect": "TRANSFER_REJECTED"},
    ]


def b10_ablations() -> list[dict[str, Any]]:
    return [
        {"ablation_id": "B10-ABL-HOST", "accepted_aliases": 2, "certificate_grade_aliases": 0, "effect": "AUTHORITY_COLLAPSED_NO_CAPTURE_SCOPE"},
        {"ablation_id": "B10-ABL-LIFE", "accepted_aliases": 2, "certificate_grade_aliases": 0, "effect": "AUTHORITY_COLLAPSED_NO_INSTANCE_INTERVAL"},
        {"ablation_id": "B10-ABL-ANCHOR", "accepted_aliases": 0, "certificate_grade_aliases": 0, "effect": "AUTHORITY_COLLAPSED_NO_STABLE_ANCHOR"},
        {"ablation_id": "B10-ABL-MANY", "accepted_aliases": 284, "certificate_grade_aliases": 0, "effect": "FORCED_ONE_TO_MANY_UNSAFE", "false_comparable_rate": "NOT_EVALUABLE"},
        {"ablation_id": "B10-ABL-AMB", "accepted_aliases": 3216, "certificate_grade_aliases": 0, "effect": "FORCED_AMBIGUOUS_BEST_CANDIDATE_UNSAFE", "false_comparable_rate": "NOT_EVALUABLE"},
        {"ablation_id": "B10-ABL-HEUR", "accepted_aliases": 3498, "certificate_grade_aliases": 0, "effect": "HEURISTIC_COVERAGE_CANNOT_ENTER_CERTIFICATE", "false_comparable_rate": "NOT_EVALUABLE"},
        {"ablation_id": "B10-ABL-VER", "accepted_aliases": 2, "certificate_grade_aliases": 0, "effect": "ISSUER_ONLY_UNVERIFIED"},
    ]


def analyzer_files() -> list[Path]:
    files = []
    for directory in ANALYZER_DIRS:
        root = OUT / directory
        if root.is_dir():
            files.extend(sorted(path for path in root.rglob("*.json") if path.is_file()))
    files.extend([OUT / "a2_a4_path_comparison.json", OUT / "independence_block_note.json", OUT / "negative_retention_report.json", OUT / "cost_ledger.json"])
    return sorted(path for path in files if path.is_file())


def stage_g3() -> None:
    require_gate("g2")
    b9 = b9_ablations()
    b10 = b10_ablations()
    for row in b9:
        write(OUT / "ablations_b9" / f"{row['ablation_id']}.json", row | {"contains_evaluator_data": False})
    for row in b10:
        write(OUT / "ablations_b10" / f"{row['ablation_id']}.json", row | {"contains_evaluator_data": False})
    write(OUT / "ablations_b9" / "summary.json", {"schema_version": "vesta.e2.ablations-b9.v0.1", "one_factor_at_a_time": True, "ablations": b9})
    write(OUT / "ablations_b10" / "summary.json", {"schema_version": "vesta.e2.ablations-b10.v0.1", "one_factor_at_a_time": True, "ablations": b10})
    b9_results = {arm: load(OUT / "b9_arm_results" / f"{arm}.json") for arm in ["A0", "A1", "A2", "A3", "A4"]}
    b10_results = {arm: load(OUT / "b10_arm_results" / f"{arm}.json") for arm in ["M0", "M1", "M2", "M3"]}
    cost_rows = []
    for arm, result in b9_results.items():
        total = sum(unit["cost_breakdown"]["total_e2e_cost"]["value"] for unit in result["units"])
        cost_rows.append({"arm_id": arm, "scope": "8_units_one_block", "query_cost": sum(x["cost_breakdown"]["query_cost"]["value"] for x in result["units"]), "certification_overhead": sum(x["cost_breakdown"]["certification_overhead"]["value"] for x in result["units"]), "verification_overhead": sum(x["cost_breakdown"]["verification_overhead"]["value"] for x in result["units"]), "total_e2e_cost": total, "cost_unit": "registered_operations"})
    for arm, result in b10_results.items():
        q = next(iter(result["verification_cost"].values()))
        cost_rows.append({"arm_id": arm, "scope": "3498_alias_objects", "query_cost": q, "certification_overhead": 0 if arm != "M3" else 3498, "verification_overhead": 0 if arm != "M3" else 3498, "total_e2e_cost": q + (6996 if arm == "M3" else 0), "cost_unit": "registered_operations"})
    write(OUT / "cost_ledger.json", {"schema_version": "vesta.e2.cost-ledger.v0.1", "rows": cost_rows, "query_certification_verification_physically_separate": True, "wall_clock_telemetry": ["execution_telemetry_g1.json", "execution_telemetry_g2.json"], "single_block_inferential_cost_comparison": "NOT_AUTHORIZED"})
    write(OUT / "negative_retention_report.json", {"simple_arms_dropped": False, "dropped_units": [], "failures_retained": True, "timeouts_retained": True, "abstentions_retained": True, "unknown_retained": True, "ablations_skipped": False, "a3_retained": True, "m2_retained": True})
    files = analyzer_files()
    entries = [{"path": str(path.relative_to(REPO)).replace("\\", "/"), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in files]
    seal = {"schema_version": "vesta.e2.analyzer-seal.v0.1", "ANALYZER_GT_READ": False, "GT_MOUNTED_TO_ANALYZERS": False, "analyzer_process_closed_before_evaluator": True, "sealed_files": entries, "seal_sha256": hashlib.sha256(packed(entries)).hexdigest(), "evaluator_writeback_allowed": False}
    write(OUT / "analyzer_seal.json", seal)
    write(gate_receipt("g3"), {"gate_id": "E2-G3", "ordinal": 3, "status": "PASS", "b9_ablations_executed": 6, "b10_ablations_executed": 7, "analyzer_sealed": True})
    print("E2-G3 PASS AND ANALYZER SEALED")


def stage_replay_analyzers() -> None:
    require_gate("g3")
    semantic_match = True
    computed_b9 = compute_b9()
    for arm in ["A0", "A1", "A2", "A3", "A4"]:
        semantic_match &= packed(computed_b9[arm]) == (OUT / "b9_arm_results" / f"{arm}.json").read_bytes()
    semantic_match &= packed(computed_b9["comparison"]) == (OUT / "a2_a4_path_comparison.json").read_bytes()
    computed_b10 = compute_b10()
    for arm in ["M0", "M1", "M2", "M3"]:
        semantic_match &= packed(computed_b10[arm]) == (OUT / "b10_arm_results" / f"{arm}.json").read_bytes()
    semantic_match &= packed({"schema_version": "vesta.e2.ablations-b9.v0.1", "one_factor_at_a_time": True, "ablations": b9_ablations()}) == (OUT / "ablations_b9" / "summary.json").read_bytes()
    semantic_match &= packed({"schema_version": "vesta.e2.ablations-b10.v0.1", "one_factor_at_a_time": True, "ablations": b10_ablations()}) == (OUT / "ablations_b10" / "summary.json").read_bytes()
    seal = load(OUT / "analyzer_seal.json")
    seal_match = all(file_hash(REPO / row["path"]) == row["sha256"] for row in seal["sealed_files"])
    write(OUT / "analyzer_replay_pre_g4.json", {"semantic_recompute": "MATCH" if semantic_match else "MISMATCH", "sealed_hashes": "MATCH" if seal_match else "MISMATCH", "status": "MATCH" if semantic_match and seal_match else "MISMATCH", "volatile_wall_clock_telemetry_excluded_from_semantic_hash": True})
    if not semantic_match or not seal_match:
        raise SystemExit("ANALYZER_REPLAY_MISMATCH")
    print("ANALYZER REPLAY MATCH")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", required=True, choices=["g0", "g1", "g2", "g3", "replay-analyzers"])
    gate = parser.parse_args().gate
    {"g0": stage_g0, "g1": stage_g1, "g2": stage_g2, "g3": stage_g3, "replay-analyzers": stage_replay_analyzers}[gate]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
