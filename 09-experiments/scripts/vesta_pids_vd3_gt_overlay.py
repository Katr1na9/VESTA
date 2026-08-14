from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping


WORK_ORDER = "vesta-pids-vd3-mb3-qs1-zero-hit-answer-space-vs-declaration-surface-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD3_MB3_QS1_ZERO_HIT_ANSWER_SPACE_VS_DECLARATION_SURFACE_DIAGNOSIS_v0.1"
MB3_SNAPSHOT = "09-experiments/results/VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1/evaluator_ground_truth_snapshot.json"
MB3_SNAPSHOT_SHA = "b219817d54069331d42285498da66cfa71f6ffe483ae37dcaa0df53a0d510d8a"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def jsonl(rows: Iterable[Mapping[str, Any]]) -> bytes:
    return b"".join(canonical(dict(row)) for row in rows)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical(value))


def verify_gt_blind_seal(repo: Path, out: Path) -> dict[str, Any]:
    manifest_path = out / "gt_blind_funnel_classification_seal_manifest.json"
    manifest = load(manifest_path)
    rows = []
    for source in manifest["rows"]:
        path = out / source["path"]
        actual = sha(path) if path.is_file() else None
        rows.append({"path": source["path"], "expected_sha256": source["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == source["sha256"] else "MISMATCH"})
    source_path = repo / manifest["entry_a_source_path"]
    source_actual = sha(source_path) if source_path.is_file() else None
    source_match = source_actual == manifest["entry_a_source_sha256"]
    mismatch = sum(row["status"] != "MATCH" for row in rows) + (not source_match)
    return {
        "work_order": WORK_ORDER, "manifest_sha256": sha(manifest_path), "n_artifacts": len(rows),
        "rows": rows, "entry_a_source_expected_sha256": manifest["entry_a_source_sha256"],
        "entry_a_source_actual_sha256": source_actual,
        "entry_a_source_status": "MATCH" if source_match else "MISMATCH",
        "n_mismatch": int(mismatch), "status": "MATCH" if mismatch == 0 else "MISMATCH",
    }


def run_overlay(repo: Path, out: Path) -> None:
    output_names = (
        "gt_overlay_declaration_answer_projection_table.jsonl",
        "gt_overlay_why_zero_hit_report.json",
        "overlay_input_seal_verification.json",
        "post_overlay_seal_preservation.json",
    )
    if any((out / name).exists() for name in output_names):
        raise SystemExit("ENTRY_B_ALREADY_MATERIALIZED")
    seal = verify_gt_blind_seal(repo, out)
    write(out / "overlay_input_seal_verification.json", seal)
    if seal["status"] != "MATCH":
        raise SystemExit("BLOCKED_GT_BLIND_SEAL_MISMATCH")
    snapshot_path = repo / MB3_SNAPSHOT
    if sha(snapshot_path) != MB3_SNAPSHOT_SHA:
        raise SystemExit("BLOCKED_DIAGNOSTIC_GT_PIN_MISMATCH")
    snapshot = load(snapshot_path)
    truth = {str(value).lower() for value in snapshot["gt_node_uuids"]}
    delta = load(out / "declaration_vs_answer_vs_projection_delta.json")
    classification = load(out / "vd3_bottleneck_classification.json")
    stage = delta["stage_sets"]
    d = set(stage["D_declaration_nodes"])
    h = set(stage["H_hypothesis_answer_nodes"])
    w = set(stage["W_winner_answer_nodes"])
    p = set(stage["P_final_projection_nodes"])
    rows = []
    for node in sorted(d):
        rows.append({
            "work_order": WORK_ORDER, "canonical_entity_uuid": node, "in_declaration": True,
            "in_hypothesis_answers": node in h, "in_winners": node in w,
            "in_final_projection": node in p, "in_mb3_predicted_set": node in p,
            "in_diagnostic_gt_node_set": node in truth,
            "classification_sha256": sha(out / "vd3_bottleneck_classification.json"),
        })
    (out / "gt_overlay_declaration_answer_projection_table.jsonl").write_bytes(jsonl(rows))
    predicted_hits = p & truth
    declaration_hits = d & truth
    report = {
        "work_order": WORK_ORDER, "overlay_role": "POST_SEAL_EXPLANATORY_ONLY",
        "diagnostic_gt_source": MB3_SNAPSHOT, "diagnostic_gt_source_sha256": sha(snapshot_path),
        "n_gt_nodes": len(truth), "n_declaration_nodes": len(d), "n_hypothesis_answer_nodes": len(h),
        "n_winner_answer_nodes": len(w), "n_final_projection_nodes": len(p),
        "declaration_gt_intersection": sorted(declaration_hits),
        "final_projection_gt_intersection": sorted(predicted_hits),
        "n_final_projection_gt_hits": len(predicted_hits),
        "zero_hit_explanation_clauses": [
            {"clause": "SEALED_ARM_V_PREDICTED_SET_EQUALS_FINAL_PROJECTION_SET", "value": True},
            {"clause": "FINAL_PROJECTION_REMAINS_WITHIN_CANONICAL_ROUTE_ENDPOINT_ANSWER_SPACE", "value": p <= h},
            {"clause": "FINAL_PROJECTION_INTERSECTION_DIAGNOSTIC_GT_IS_EMPTY", "value": not predicted_hits},
            {"clause": "ZERO_NODE_PRECISION_RECALL_FOLLOWS_FROM_EMPTY_PREDICTED_TRUTH_INTERSECTION", "value": not predicted_hits and bool(p) and bool(truth)},
        ],
        "sealed_bottleneck_classification": classification["bottleneck_classification"],
        "classification_revised_by_overlay": False, "funnel_rules_revised_by_overlay": False,
        "answer_or_projection_rules_rewritten": False, "surface_expanded": False,
        "fix_authorized_by_this_result": False, "superiority_authorized": False,
        "status": "ZERO_HIT_EXPLAINED" if not predicted_hits else "NONZERO_HIT_OBSERVED",
    }
    write(out / "gt_overlay_why_zero_hit_report.json", report)
    after = verify_gt_blind_seal(repo, out)
    write(out / "post_overlay_seal_preservation.json", {
        "work_order": WORK_ORDER, "pre_overlay_manifest_sha256": seal["manifest_sha256"],
        "n_artifacts": after["n_artifacts"], "n_mismatch": after["n_mismatch"],
        "classification_revised": False, "funnel_artifacts_modified": after["status"] != "MATCH",
        "status": "MATCH" if after["status"] == "MATCH" else "MISMATCH",
    })
    if after["status"] != "MATCH":
        raise SystemExit("BLOCKED_OVERLAY_MUTATED_GT_BLIND_ARTIFACT")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    run_overlay(repo, out)
    print(json.dumps({"work_order": WORK_ORDER, "entry": "B", "status": "COMPLETE"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
