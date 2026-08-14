from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mu1-matched-upstream-evidence-surface-freeze-v0.1"
CUT_ID = "ORTHRUS_ATTACK_RECONSTRUCTION_ENTRY"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")


PINS: dict[str, tuple[str, str]] = {
    "NV3_REVIEW": ("08-writing/vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-matched-comparison-after-np4-review-packet-v0.1-20260811.md", "ea4822377ba7350e160c6b8e6b7f3f8326d16a020b9ef913022bc3601d8986bb"),
    "NV3_GATE": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/vesta_pids_nv3_gate_decision.json", "e24ba134f175980bcbd203c9ba42603d7cd7376bddddeff617df3c2c9cf7bb3d"),
    "NV3_SUMS": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/sha256sums.json", "22adfad975d27235a5bcd7da2b636b9a5c5625a08a637e5b47f72efeccad3bc0"),
    "NV3_GT_LEDGER": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/gt_available_vs_consumed_report.json", "cbdace899c29ab86a8e465a727e23f83a1fea096eb54d8c9ea801a302022ba64"),
    "NP4_GATE": ("09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1/vesta_pids_np4_gate_decision.json", "b00f27531e894f3a980d3a42b28b58bc61be5743fef3773ebecc67f2aadfe49b"),
    "OP1_GATE": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json", "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236"),
    "OP1_PARITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json", "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14"),
    "OP1_VISIBILITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json", "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "TO1_GATE": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/vesta_pids_to1_gate_decision.json", "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13"),
    "TO1_ADAPTER": ("09-experiments/results/VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_QUALIFICATION_v0.1/track_o_cadets_e3_natural_adapter_executable_attestation.json", "20d263ab67c4c313d436c50be7a70dd038daef251a676876e0a834f786764e59"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected,
                     "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"n_pins": len(rows), "n_mismatch": mismatch, "rows": rows,
            "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def freeze(repo: Path, result: Path, orthrus: Path) -> None:
    result.mkdir(parents=True, exist_ok=True)
    forbidden = ["orthrus_reconstruction_entry_object_census.json", "common_upstream_evidence_surface_contract.json"]
    if any((result / name).exists() for name in forbidden):
        raise SystemExit("CENSUS_OR_MAPPING_EXISTS_BEFORE_PLAN_FREEZE")
    pins = validate_pins(repo)
    write_json(result / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("MU1_ENTRY_PIN_MISMATCH")
    nv3 = load(repo / PINS["NV3_GATE"][0])
    preserve = {
        "work_order": WORK_ORDER,
        "nv3_gate": nv3["vesta_pids_nv3_gate"],
        "nv3_success_criterion": nv3["success_criterion"],
        "nv3_gt_privilege_effect": nv3["gt_privilege_effect"],
        "nv3_vesta_mechanism_effect": nv3["vesta_mechanism_effect"],
        "nv3_superiority_authorized": nv3["superiority_authorized"],
        "experiment_a_rewritten": False,
        "status": "PRESERVED",
    }
    cut_plan = {
        "work_order": WORK_ORDER,
        "candidate_cut_id": CUT_ID,
        "source_proof_steps": [
            "trace src/orthrus.py to attack_reconstruction.tracing.main",
            "trace tracing.main call into depimpact.main(evaluation_results,tw_to_time,cfg)",
            "trace get_tasks field reads and POI/traversal controls",
            "trace labelling.get_ground_truth and get_new_stats as GT/evaluator reads",
        ],
        "artifact_proof_steps": [
            "open exactly one sealed NP4 results.pth for key/type census",
            "open referenced sealed per-window graphs for schema-only census",
            "inspect sealed detailed CSV for POI/time-window alignment fields",
        ],
        "no_new_training": True,
        "no_tracing_main_invocation": True,
        "no_track_o_runtime": True,
        "no_paired_evaluator": True,
        "frozen_before_mapping": True,
        "status": "FROZEN",
    }
    classification = {
        "work_order": WORK_ORDER,
        "classes": ["UPSTREAM_EVIDENCE", "RECONSTRUCTION_INTERNAL", "GT_EVALUATOR", "FORBIDDEN_TO_VESTA_REASONING"],
        "rules": {
            "UPSTREAM_EVIDENCE": "pre-reconstruction detector/graph/provenance fact that controls POI selection, scores, or legal traversal without GT semantics",
            "RECONSTRUCTION_INTERNAL": "state created after the cut by tracing/depimpact and not part of shared input",
            "GT_EVALUATOR": "ground-truth identity, derived truth label, or post-trace scoring/visualization state",
            "FORBIDDEN_TO_VESTA_REASONING": "GT/evaluator object or representation that must not enter VESTA reasoning even if present at the native call boundary",
        },
        "precedence": ["GT_EVALUATOR", "FORBIDDEN_TO_VESTA_REASONING", "UPSTREAM_EVIDENCE", "RECONSTRUCTION_INTERNAL"],
        "gt_presence_does_not_imply_evidence": True,
        "silent_drop_or_coercion": "FORBIDDEN",
        "frozen_before_mapping": True,
        "status": "FROZEN",
    }
    blind = {
        "work_order": WORK_ORDER,
        "nv3_scores_known_as_historical_upstream": True,
        "mu1_downstream_scores_observed": False,
        "mapping_selected_from_pinned_source_and_native_objects": True,
        "mapping_selected_to_favor_downstream_result": False,
        "n_orthrus_reconstruction_reruns": 0,
        "n_track_o_downstream_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "status": "PASS",
    }
    for name, value in (("nv3_experiment_a_preservation.json", preserve),
                        ("cut_identification_plan.json", cut_plan),
                        ("object_classification_plan.json", classification),
                        ("outcome_blind_attestation.json", blind)):
        write_json(result / name, value)
    write_json(result / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha_file(result / name)} for name in (
            "nv3_experiment_a_preservation.json", "cut_identification_plan.json",
            "object_classification_plan.json", "outcome_blind_attestation.json")],
        "entry_pin_validation_sha256": sha_file(result / "entry_pin_validation.json"),
        "orthrus_head": _git(orthrus, "rev-parse", "HEAD"),
        "status": "FROZEN",
    })


def _git(path: Path, *args: str) -> str:
    import subprocess
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, check=True).stdout.strip()


def function_index(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    return [{"name": node.name, "line_start": node.lineno, "line_end": node.end_lineno}
            for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


def census(repo: Path, result: Path, orthrus: Path) -> None:
    manifest = load(result / "phase0_freeze_manifest.json")
    if manifest.get("status") != "FROZEN":
        raise SystemExit("PLAN_NOT_FROZEN")
    np4 = repo / "09-experiments/results/VESTA_PIDS_NP4_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_V0_3_AND_NG1_GT_v0.1"
    artifact_manifest = load(np4 / "post_run_artifact_manifest.json")
    results_rows = [row for row in artifact_manifest["files"] if row.get("is_results_pth")]
    detailed_rows = [row for row in artifact_manifest["files"] if row["path"].endswith("_detailed.csv")]
    if len(results_rows) != 1 or len(detailed_rows) != 1:
        raise SystemExit("SEALED_ARTIFACT_SHAPE_MISMATCH")
    results_path = orthrus / "artifacts" / results_rows[0]["path"]
    detailed_path = orthrus / "artifacts" / detailed_rows[0]["path"]

    import torch
    raw = torch.load(results_path, map_location="cpu")
    if not isinstance(raw, dict):
        raise SystemExit("RESULTS_NOT_MAPPING")
    result_fields: dict[str, set[str]] = {}
    graph_rows = []
    for tw, info_value in raw.items():
        info = dict(info_value)
        result_fields[str(tw)] = set(info)
        graph_path = Path(str(info["graph_dir"]))
        if not graph_path.is_absolute():
            graph_path = orthrus / graph_path
        graph = torch.load(graph_path, map_location="cpu")
        node_attr_keys = sorted({key for _, data in graph.nodes(data=True) for key in data})
        edge_attr_keys = sorted({key for *_, data in graph.edges(data=True, keys=True) for key in data})
        graph_rows.append({"time_window": int(tw), "graph_path": str(graph_path.relative_to(orthrus)).replace("\\", "/"),
                           "graph_sha256": sha_file(graph_path), "node_count": graph.number_of_nodes(),
                           "edge_count": graph.number_of_edges(), "node_attribute_keys": node_attr_keys,
                           "edge_attribute_keys": edge_attr_keys})
    with detailed_path.open("r", encoding="utf-8", newline="") as stream:
        detailed = list(csv.reader(stream))
    source_files = {
        "orthrus_entry": orthrus / "src/orthrus.py",
        "tracing_main": orthrus / "src/attack_reconstruction/tracing.py",
        "depimpact": orthrus / "src/attack_reconstruction/depimpact.py",
        "labelling": orthrus / "src/attack_reconstruction/labelling.py",
    }
    source_index = {name: {"path": str(path.relative_to(orthrus)).replace("\\", "/"),
                           "sha256": sha_file(path), "functions": function_index(path)}
                    for name, path in source_files.items() if path.is_file()}
    write_json(result / "source_function_index.json", source_index)
    write_json(result / "sealed_artifact_schema_census.json", {
        "results_pth": {"path": results_rows[0]["path"], "sha256": sha_file(results_path),
                        "mapping_entries": len(raw), "field_sets": sorted({tuple(sorted(v)) for v in result_fields.values()})},
        "referenced_graphs": graph_rows,
        "detailed_csv": {"path": detailed_rows[0]["path"], "sha256": sha_file(detailed_path),
                         "rows": len(detailed), "row_lengths": [len(row) for row in detailed]},
        "loader_only": True, "tracing_main_invoked": False, "status": "COMPLETE",
    })


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("freeze", "census"):
        child = sub.add_parser(name)
        child.add_argument("--repo-root", required=True, type=Path)
        child.add_argument("--result-root", required=True, type=Path)
        child.add_argument("--orthrus-root", required=True, type=Path)
    args = parser.parse_args()
    repo, result, orthrus = args.repo_root.resolve(), args.result_root.resolve(), args.orthrus_root.resolve()
    if args.command == "freeze":
        freeze(repo, result, orthrus)
    else:
        census(repo, result, orthrus)
    print(json.dumps({"command": args.command, "status": "PASS"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
