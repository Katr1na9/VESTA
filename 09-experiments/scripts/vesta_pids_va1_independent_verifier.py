from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def pois(path: Path) -> set[str]:
    result: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"node_id", "score_hex", "y_hat"}:
                raise RuntimeError("PROJECTION_SCHEMA")
            if row["y_hat"] == 1:
                result.add(str(row["node_id"]))
    return result


def source_candidates(repo: Path, manifest: dict[str, Any], poi_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    import torch

    root = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    by_poi: dict[str, dict[str, list[dict[str, Any]]]] = {p: defaultdict(list) for p in PARTITIONS}
    for item in manifest["rows"]:
        partition = item["partition"]
        graph_path = root / item["path"]
        if sha(graph_path) != item["sha256"]:
            raise RuntimeError("GRAPH_SHA")
        graph = torch.load(graph_path, map_location="cpu")
        for src, dst, _key, data in graph.edges(keys=True, data=True):
            if str(dst) in poi_ids:
                by_poi[partition][str(dst)].append({
                    "src": str(src), "dst": str(dst), "event_uuid": str(data["event_uuid"]).lower(),
                    "event_type": str(data["label"]), "timestamp_nanos": int(data["time"]),
                    "graph_sha256": item["sha256"], "time_window": int(item["time_window"]),
                })
    result: dict[str, list[dict[str, Any]]] = {}
    for partition in PARTITIONS:
        eligible = []
        for focal, rows in by_poi[partition].items():
            unique = {(r["timestamp_nanos"], r["event_uuid"], int(r["src"]), int(r["dst"])): r for r in rows}
            ordered = [unique[key] for key in sorted(unique)]
            if len(ordered) >= 2:
                eligible.append((int(focal), ordered[:8]))
        result[partition] = min(eligible, key=lambda value: value[0])[1] if eligible else []
    return result


def normalized(run: dict[str, Any]) -> bytes:
    value = {key: item for key, item in run.items() if key not in {"run_id", "run_sha256"}}
    return canonical(value)


def forbidden_keys(value: Any, path: str = "$") -> list[str]:
    terms = ("y_true", "item_04", "item_05", "tw_with_max_loss", "gt_node_earliest_loss", "evaluator_ground_truth")
    hits: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            if any(term in str(key).lower() for term in terms):
                hits.append(child)
            hits.extend(forbidden_keys(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            hits.extend(forbidden_keys(item, f"{path}[{index}]"))
    return hits


def verify(repo: Path, out: Path) -> dict[str, Any]:
    run_a, run_b = load(out / "activation_run_a.json"), load(out / "activation_run_b.json")
    manifest = load(repo / "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1/shared_mu1_graph_manifest.json")
    projection = repo / "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1/shared_mu1_detector_projection.jsonl"
    replay = source_candidates(repo, manifest, pois(projection))
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any = None) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    check("DUAL_GENERATION", normalized(run_a) == normalized(run_b))
    check("ENTRY_PINS", load(out / "entry_pin_validation.json")["status"] == "MATCH")
    check("PHASE0", load(out / "phase0_freeze_manifest.json")["status"] == "FROZEN_PASS")
    check("NO_FORBIDDEN_KEYS_A", forbidden_keys(run_a) == [], forbidden_keys(run_a))
    check("NO_FORBIDDEN_KEYS_B", forbidden_keys(run_b) == [], forbidden_keys(run_b))
    check("GT_ZERO", run_a["fences"]["gt_reasoning_consumption"] == 0)
    check("NO_COMPARISON", run_a["fences"]["orthrus_vs_full_vesta_comparison_executed"] is False)
    check("NO_POI_EXPANSION", run_a["fences"]["poi_radius_expanded_to_chase_gt"] is False)
    check("MU1R_POST_REASONING", run_a["fences"]["mu1r_loaded_after_mechanism_reasoning"] is True)
    check("BINDING_PIN", sha(repo / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl") == BINDING_SHA)
    for partition in PARTITIONS:
        part = run_a["partitions"][partition]
        check(f"{partition}_SOURCE_REPLAY", canonical(replay[partition]) == canonical(part["raw_edge_candidates"]))
        check(f"{partition}_SLOT_VALID", len(part["slots"]) == 1 and part["slots"][0]["slot_status"] == "VALID_SLOT")
        check(f"{partition}_AUTHORITY_VALID", part["slots"][0]["cardinality_authority_valid"] is True)
        check(f"{partition}_HYP_COMPLETE", len(part["hypotheses"]) >= 2 and all(h["completeness_status"] == "COMPLETE" and not h["diagnostics"] for h in part["hypotheses"]))
        check(f"{partition}_PAIRWISE_EXCLUSIVE", bool(part["relations"]) and all(r["primary_relation"] == "COMPETING_EXCLUSIVE" for r in part["relations"]))
        check(f"{partition}_SET_FORMED", len([s for s in part["competition_sets"] if s["formation_status"] == "FORMED"]) == 1)
        check(f"{partition}_RESOLVED", part["resolved_hypothesis_id"] is not None)
        projection_row = run_a["projected_outputs"].get(partition, {})
        check(f"{partition}_PROJECTION_STAGE", projection_row.get("projection_stage") == "POST_HT2_RESOLUTION")
        check(f"{partition}_EVENT_IDENTITY", projection_row.get("canonical_event_uuid") in {e["event_uuid"] for e in replay[partition]})
    participation = run_a["participation"]
    for key in ("evidencegraph_bound", "investigation_slots_invoked", "hypothesis_objects_created", "pairwise_classification_invoked", "ht2_invoked", "natural_competition_logic_invoked", "uncertainty_resolution_invoked"):
        check("PARTICIPATION_" + key.upper(), participation[key] is True)
    check("NOT_DIRECT_ONLY", participation["natural_path_direct_dependency_only"] is False)
    mismatches = sum(row["status"] != "MATCH" for row in checks)
    return {"work_order": WORK_ORDER, "generator_module_imported": False, "third_graph_replay": True,
            "n_checks": len(checks), "n_mismatch": mismatches, "checks": checks,
            "status": "MATCH" if not mismatches else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.repo.resolve(), args.out.resolve())
    (args.out.resolve() / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({"checks": report["n_checks"], "mismatch": report["n_mismatch"], "status": report["status"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
