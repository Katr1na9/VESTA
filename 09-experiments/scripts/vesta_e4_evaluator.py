"""Post-seal evaluator and frozen machine adjudicator for VESTA E.4."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def safe_rate(numerator: int, denominator: int) -> float | str:
    return numerator / denominator if denominator else "NOT_EVALUABLE"


def make_test_seal(public_bundle: dict[str, Any]) -> dict[str, Any]:
    return {"sealed": True, "public_bundle_sha256": canonical_hash(public_bundle), "test_only_in_memory_seal": True}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _track_a_confusions(public_rows: list[dict[str, Any]], labels: list[dict[str, Any]]) -> dict[str, Any]:
    truth = {(row["unit_id"], row["alternative_id"]): row["label"] for row in labels}
    by_arm: dict[str, Counter] = {}
    detail = []
    for row in public_rows:
        key = (row["unit_id"], row["alternative_id"])
        if key not in truth:
            raise RuntimeError(f"TRACK_A_LABEL_JOIN_MISSING:{key}")
        label, output = truth[key], row["output"]
        if output == "UNKNOWN_OR_ABSTAIN":
            category = "ABSTENTION"
        elif label == "SAT" and output == "EXCLUDED":
            category = "FALSE_EXCLUSION"
        elif label == "UNSAT" and output == "EXCLUDED":
            category = "TRUE_EXCLUSION"
        elif label == "SAT" and output == "RETAINED":
            category = "CORRECT_RETENTION"
        else:
            category = "FALSE_RETENTION"
        by_arm.setdefault(row["arm_id"], Counter())[category] += 1
        detail.append({"unit_id": key[0], "alternative_id": key[1], "arm_id": row["arm_id"], "truth": label, "output": output, "category": category})
    summaries = {}
    sat_n = sum(value == "SAT" for value in truth.values())
    unsat_n = sum(value == "UNSAT" for value in truth.values())
    all_n = len(truth)
    for arm, counts in sorted(by_arm.items()):
        summaries[arm] = {
            "counts": {name: counts[name] for name in ("TRUE_EXCLUSION", "FALSE_EXCLUSION", "CORRECT_RETENTION", "FALSE_RETENTION", "ABSTENTION")},
            "true_exclusion_rate": safe_rate(counts["TRUE_EXCLUSION"], unsat_n),
            "false_exclusion_rate": safe_rate(counts["FALSE_EXCLUSION"], sat_n),
            "correct_retention_rate": safe_rate(counts["CORRECT_RETENTION"], sat_n),
            "abstention_rate": safe_rate(counts["ABSTENTION"], all_n),
            "truth_denominators": {"SAT": sat_n, "UNSAT": unsat_n, "ALL": all_n},
        }
    return {"join_count": len(detail), "cell_count": len(truth), "by_arm": summaries, "cells": detail}


def _track_c_join(repo: Path, public_track_c: dict[str, Any]) -> dict[str, Any]:
    locators = _load(repo / "09-experiments/results/VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1/raw_record_locator_audit.json")["locators"]
    detail = []
    for row in public_track_c["rows"]:
        gold = locators.get(row["event_uuid"])
        output = "ABSTAIN_NOT_COMPARABLE" if gold is None else ("CONSISTENT" if row["reported_event_locator"] == gold["raw_record_uuid"] else "INCONSISTENT")
        detail.append({"arm_id": row["arm_id"], "event_uuid": row["event_uuid"], "output": output})
    by_arm = {}
    for arm in ("M0", "M1", "M2", "M3"):
        counts = Counter(row["output"] for row in detail if row["arm_id"] == arm)
        by_arm[arm] = {"CONSISTENT": counts["CONSISTENT"], "INCONSISTENT": counts["INCONSISTENT"], "ABSTAIN_NOT_COMPARABLE": counts["ABSTAIN_NOT_COMPARABLE"]}
    return {
        "join_count": len(detail), "rows": detail, "by_arm": by_arm,
        "object_identity_accuracy": "NOT_EVALUABLE", "object_level_false_comparable": "NOT_AUTHORIZED",
    }


def evaluate(repo: Path, public_bundle: dict[str, Any], seal: dict[str, Any]) -> dict[str, Any]:
    if not seal.get("sealed"):
        raise RuntimeError("EVALUATOR_JOIN_REQUIRES_SEAL")
    if seal.get("public_bundle_sha256") != canonical_hash(public_bundle):
        raise RuntimeError("SEALED_PUBLIC_HASH_MISMATCH")
    label_doc = _load(repo / "09-experiments/results/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1/cell_labels.json")
    track_a = _track_a_confusions(public_bundle["track_a"]["rows"], label_doc["cells"])
    track_c = _track_c_join(repo, public_bundle["track_c"])

    a2 = { (row["unit_id"], row["alternative_id"]): row["path_set_sha256"] for row in public_bundle["track_a"]["rows"] if row["arm_id"] == "A2" }
    a4 = { (row["unit_id"], row["alternative_id"]): row["path_set_sha256"] for row in public_bundle["track_a"]["rows"] if row["arm_id"] == "A4" }
    no_path_advantage = a2 == a4
    ablations = public_bundle["bc_ablations"]["rows"]
    bc_supported = bool(ablations) and all(not row["same_grade_exclusion_authority"] for row in ablations)
    a3_false = track_a["by_arm"]["A3"]["false_exclusion_rate"]
    a4_false = track_a["by_arm"]["A4"]["false_exclusion_rate"]
    safer = "NOT_EVALUABLE" if isinstance(a3_false, str) or isinstance(a4_false, str) else ("SUPPORTED" if a4_false < a3_false else "NOT_SUPPORTED")
    track_b_summary = {}
    for arm in ("A1", "A2", "A4"):
        rows = [row for row in public_bundle["track_b"]["rows"] if row["arm_id"] == arm]
        track_b_summary[arm] = {
            "structure_found_count": sum(row["structure_discovery"] == "FOUND" for row in rows),
            "authority_authorized_count": sum(row["conclusion_authority"] == "AUTHORIZED" for row in rows),
            "contract_count": len(rows), "independent_block_count": 1,
        }
    locator_consistent = all(row["output"] == "CONSISTENT" for row in track_c["rows"])
    adjudication = {
        "TRQ1": {"machine_label": "ADJUDICATED_DESCRIPTIVE", "track_a_confusion": track_a["by_arm"], "NO_PATH_DISCOVERY_ADVANTAGE": no_path_advantage},
        "TRQ2": {"machine_label": "SUPPORTED" if bc_supported else "NOT_SUPPORTED", "claim": "BC_WITNESS_NECESSITY"},
        "TRQ3": {"machine_label": safer, "claim": "SAFER_EXCLUSION_SEMANTICS", "A3_false_exclusion_rate": a3_false, "A4_false_exclusion_rate": a4_false},
        "TRQ4": {"machine_label": "CAPABILITY_BOUNDARY_ADJUDICATED", "track_b": track_b_summary, "track_a_A1_abstention_repaired": False},
        "TRQ5": {"machine_label": "OVERHEAD_TRADEOFF_ONLY", "efficiency_win": "NOT_AUTHORIZED", "partitions": ["query", "issuer", "verifier", "total_e2e"]},
        "TRQ6": {"machine_label": "EVENT_LOCATOR_CONSISTENCY_SUPPORTED" if locator_consistent else "EVENT_LOCATOR_CONSISTENCY_NOT_SUPPORTED", "object_identity_accuracy": "NOT_EVALUABLE", "object_level_false_comparable": "NOT_AUTHORIZED"},
    }
    return {
        "schema_version": "vesta.e4.post-seal-evaluation.v0.1", "seal_verified": True,
        "track_a": track_a, "track_b": track_b_summary, "track_c": track_c,
        "trq_adjudication": adjudication, "evaluator_writeback": False,
        "public_analyzer_reexecuted_after_join": False, "cross_track_denominator_pooling": False,
        "SUPERIORITY_AUTHORIZED": False, "superiority_state": "MACHINE_RESULTS_PENDING_REVIEWER_AND_DIRECTIONAL_CLAIMS_NOT_ALL_SUPPORTED",
    }

