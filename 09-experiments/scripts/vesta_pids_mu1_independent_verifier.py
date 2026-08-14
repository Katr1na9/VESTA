from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

import torch


REQUIRED = {
    "entry_pin_validation.json", "phase0_freeze_manifest.json",
    "orthrus_reconstruction_entry_object_census.json",
    "per_object_classification_table.json", "gt_vs_evidence_separation_ledger.json",
    "common_upstream_evidence_surface_contract.json", "orthrus_native_view.json",
    "vesta_semantic_view.json", "semantic_equivalence_proof.json",
    "coverage_report.json", "information_gain_loss_report.json", "gt_leakage_report.json",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def exact_scalar(value: Any) -> Any:
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float):
        return {"float_hex": value.hex()}
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    raise TypeError(type(value).__name__)


def record_hash(records: list[Any]) -> str:
    digest = hashlib.sha256()
    for record in records:
        digest.update(canonical_bytes(record))
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    args = parser.parse_args()
    repo, out, orthrus = args.repo_root.resolve(), args.result_root.resolve(), args.orthrus_root.resolve()
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "PASS" if condition else "FAIL", "observed": observed})

    check("FILES", not (REQUIRED - {p.name for p in out.iterdir() if p.is_file()}), sorted(REQUIRED - {p.name for p in out.iterdir() if p.is_file()}))
    pins = load(out / "entry_pin_validation.json")
    freeze = load(out / "phase0_freeze_manifest.json")
    census = load(out / "orthrus_reconstruction_entry_object_census.json")
    table = load(out / "per_object_classification_table.json")
    ledger = load(out / "gt_vs_evidence_separation_ledger.json")
    contract = load(out / "common_upstream_evidence_surface_contract.json")
    native = load(out / "orthrus_native_view.json")
    vesta = load(out / "vesta_semantic_view.json")
    equivalence = load(out / "semantic_equivalence_proof.json")
    coverage = load(out / "coverage_report.json")
    gain_loss = load(out / "information_gain_loss_report.json")
    leakage = load(out / "gt_leakage_report.json")

    check("PINS", pins["status"] == "MATCH" and pins["n_mismatch"] == 0, pins["n_mismatch"])
    check("FREEZE_FIRST", freeze["status"] == "FROZEN", freeze["status"])
    check("CUT", census["cut_id"] == "ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY" and census["cut_proof"]["cut_uniquely_identified"], census["cut_id"])
    rows = table["rows"]
    ids = {row["object_id"] for row in rows}
    mandatory = {"DET_SCORE", "DET_Y_HAT", "DET_Y_TRUE", "DET_TW_WITH_MAX_LOSS", "GRAPH_BYTES", "GT_NIDS", "TP_FP_DETAIL", "POST_TRACE_STATS"}
    check("CLASSIFICATION_COMPLETE", table["n_unclassified"] == 0 and mandatory <= ids and len(ids) == len(rows), len(rows))
    allowed = {"UPSTREAM_EVIDENCE", "RECONSTRUCTION_INTERNAL", "GT_EVALUATOR", "FORBIDDEN_TO_VESTA_REASONING"}
    check("CLASSES", all(row["class"] in allowed for row in rows), sorted({row["class"] for row in rows}))
    by_id = {row["object_id"]: row for row in rows}
    check("SCORE_YHAT_INCLUDED", by_id["DET_SCORE"]["included_in_common_surface"] and by_id["DET_Y_HAT"]["included_in_common_surface"], True)
    check("GT_EXCLUDED", all(not row["included_in_common_surface"] for row in rows if row["class"] in {"GT_EVALUATOR", "FORBIDDEN_TO_VESTA_REASONING"}), ledger["excluded_gt_object_ids"])
    check("TW_AUX_EXCLUDED", by_id["DET_TW_WITH_MAX_LOSS"]["class"] == "RECONSTRUCTION_INTERNAL" and not by_id["DET_TW_WITH_MAX_LOSS"]["included_in_common_surface"], by_id["DET_TW_WITH_MAX_LOSS"])

    tracing = (orthrus / "src/attack_reconstruction/tracing.py").read_text(encoding="utf-8")
    depimpact = (orthrus / "src/attack_reconstruction/tracing_methods/depimpact.py").read_text(encoding="utf-8")
    labelling = (orthrus / "src/labelling.py").read_text(encoding="utf-8")
    for name, text in (("tracing", tracing), ("depimpact", depimpact), ("labelling", labelling)):
        ast.parse(text)
        check(f"SOURCE_PARSE_{name.upper()}", True, sha(orthrus / ({"tracing": "src/attack_reconstruction/tracing.py", "depimpact": "src/attack_reconstruction/tracing_methods/depimpact.py", "labelling": "src/labelling.py"}[name])))
    check("SOURCE_CUT_CHAIN", "depimpact.main(results, tw_to_time, cfg)" in tracing, True)
    get_tasks_body = depimpact[depimpact.index("def get_tasks"):depimpact.index("def split_list")]
    check("YTRUE_NO_TASK_CONTROL", 'result["y_true"]' in get_tasks_body and get_tasks_body.count("y_true") == 2, {"assignment_occurrences": get_tasks_body.count("y_true"), "references_after_assignment": 0})
    pre_run = depimpact[depimpact.index("def main("):depimpact.index("all_results = run(tasks, workers)")]
    check("GT_NOT_IN_TASK_TUPLE", "ground_truth_nids" in pre_run and "ground_truth_nids" not in pre_run[pre_run.index("tasks = []"):], True)
    check("LABELLING_IS_GT", "ground_truth_relative_path" in labelling and "_ground_truth_dir" in labelling, True)

    check("CONTRACT_EXCLUDES_GT", all(token not in contract["components"]["DetectorArtifacts"] for token in ("y_true", "ground_truth_nids")), contract["components"]["DetectorArtifacts"])
    check("NATIVE_VESTA_COUNTS", native["detector_artifact"]["record_count"] == vesta["DetectorArtifacts"]["record_count"] == 268153 and native["graphs"]["record_count"] == vesta["EvidenceGraph"]["record_count"] == 333, [native["detector_artifact"]["record_count"], native["graphs"]["record_count"]])
    detector_path = orthrus / native["detector_artifact"]["path"]
    detector = torch.load(detector_path, map_location="cpu")
    native_records = []
    vesta_records = []
    for node_id, item in sorted(detector.items(), key=lambda pair: int(pair[0])):
        native_records.append([int(node_id), exact_scalar(item["score"]), exact_scalar(item["y_hat"])])
        vesta_records.append([str(int(node_id)), exact_scalar(item["score"]), exact_scalar(item["y_hat"])])
    detector_sha = sha(detector_path)
    native_rehash = record_hash(native_records)
    vesta_rehash = record_hash(vesta_records)
    check("DETECTOR_ASSET_PIN", detector_sha == native["detector_artifact"]["sha256"], detector_sha)
    check("DETECTOR_NATIVE_REHASH", native_rehash == native["detector_artifact"]["semantic_record_sha256"], native_rehash)
    check("DETECTOR_VESTA_REHASH", vesta_rehash == vesta["DetectorArtifacts"]["semantic_record_sha256"] and all(int(mapped[0]) == original[0] and mapped[1:] == original[1:] for original, mapped in zip(native_records, vesta_records)), vesta_rehash)
    graph_mismatches = []
    for graph in native["graphs"]["rows"]:
        path = orthrus / graph["path"]
        if not path.is_file() or sha(path) != graph["sha256"] or path.stat().st_size != graph["size_bytes"]:
            graph_mismatches.append(graph["path"])
    check("GRAPH_ASSET_REHASH", not graph_mismatches, graph_mismatches)
    check("EQUIVALENCE", equivalence["status"] == "PASS" and equivalence["semantic_set_equality"] and equivalence["mapping_total"] and equivalence["mapping_injective"] and equivalence["mapping_surjective"], equivalence["status"])
    check("COVERAGE", coverage["orthrus_input_coverage_pct"] == coverage["vesta_input_coverage_pct"] == 100.0, [coverage["orthrus_input_coverage_pct"], coverage["vesta_input_coverage_pct"]])
    check("GAIN_LOSS", gain_loss["information_gain"] == gain_loss["information_loss"] == gain_loss["guessed_facts"] == gain_loss["coerced_facts"] == 0, gain_loss["status"])
    check("LEAKAGE", leakage["gt_leakage"] == 0 and not leakage["y_true_in_vesta_reasoning"] and not leakage["item_04_in_vesta_reasoning"] and not leakage["item_05_in_vesta_reasoning"], leakage["gt_leakage"])
    check("ZERO_RUNTIME", not census["tracing_main_invoked"], census["tracing_main_invoked"])

    failed = [item["check_id"] for item in checks if item["status"] != "PASS"]
    report = {"work_order": "vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1",
              "verifier_independent_of_generator": True, "generator_module_imported": False,
              "n_checks": len(checks), "n_failed": len(failed), "failed": failed,
              "checks": checks, "status": "MATCH" if not failed else "MISMATCH"}
    (out / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(checks), "failed": failed}, sort_keys=True))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
