from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
GT_FILES = (
    ("darpa/E3-CADETS/node_Nginx_Backdoor_06.csv", "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_12.csv", "43947c3b0d48a04104ae6cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de"),
)
# Use the exact accepted three-file set. Kept separate from the compact tuple above
# so the verifier's pin table is visibly independent of the generator module.
GT_PIN_ROWS = (
    ("darpa/E3-CADETS/node_Nginx_Backdoor_06.csv", "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_12.csv", "43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_13.csv", "0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de"),
)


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


def main() -> int:
    import torch

    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--mb1r", required=True, type=Path)
    parser.add_argument("--orthrus", required=True, type=Path)
    parser.add_argument("--binding", required=True, type=Path)
    args = parser.parse_args()
    repo, out, mb1r, orthrus = (args.repo.resolve(), args.out.resolve(), args.mb1r.resolve(), args.orthrus.resolve())
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any = None) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    entry = load(out / "entry_pin_validation.json")
    check("ENTRY_36_OF_36", entry.get("n_pins") == 36 and entry.get("n_mismatch") == 0,
          [entry.get("n_pins"), entry.get("n_mismatch")])
    for row in entry["rows"]:
        entry_path = Path(row["path"].replace("\\", "/"))
        if row["pin_id"].endswith("ORTHRUS_HEAD"):
            actual = subprocess.check_output(["git", "-C", str(repo / entry_path), "rev-parse", "HEAD"], text=True).strip()
        else:
            actual = sha(repo / entry_path)
        check("PIN_" + row["pin_id"], actual == row["expected_sha256"] == row["actual_sha256"], actual)

    phase0 = load(out / "phase0_freeze_manifest.json")
    check("PHASE0_FROZEN", phase0.get("status") == "FROZEN_PASS", phase0.get("status"))
    check("PHASE0_DOC_HASHES", all(sha(out / row["path"]) == row["sha256"] for row in phase0["documents"]),
          len(phase0["documents"]))
    check("PHASE0_ZERO_RUNTIME", phase0.get("runtime_counters_at_freeze") == {
        "diagnostic_replays": 0, "mb1r_comparison_reruns": 0, "arm_v_retune_edits": 0, "detection_reruns": 0},
          phase0.get("runtime_counters_at_freeze"))
    plan = load(out / "outcome_blind_stage_plan.json")
    check("PLAN_BEFORE_GT", plan.get("frozen_before_gt_uuid_overlay") is True, plan.get("status"))
    check("PLAN_A_TO_F", [row["stage_id"] for row in plan["stages"]] == list("ABCDEF"),
          [row["stage_id"] for row in plan["stages"]])

    pois: set[str] = set()
    with (mb1r / "shared_mu1_detector_projection.jsonl").open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["y_hat"] == 1:
                pois.add(row["node_id"])
    check("POIS_17", len(pois) == 17, len(pois))
    manifest = load(mb1r / "shared_mu1_graph_manifest.json")["rows"]
    all_nodes: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    reachable: dict[str, set[str]] = {p: set() for p in PARTITIONS}
    candidates: dict[str, list[tuple[tuple[Any, ...], str, str]]] = defaultdict(list)
    graph_pin_matches = 0
    for row in manifest:
        path = orthrus / row["path"]
        if sha(path) == row["sha256"]:
            graph_pin_matches += 1
        graph = torch.load(path, map_location="cpu")
        partition = row["partition"]
        all_nodes[partition].update(str(node) for node in graph.nodes())
        for src, dst, _key, data in graph.edges(keys=True, data=True):
            if str(src) not in pois and str(dst) not in pois:
                continue
            key = (int(data["time"]), str(data["event_uuid"]).lower(), int(src), int(dst))
            candidates[partition].append((key, str(src), str(dst)))
            reachable[partition].update((str(src), str(dst)))
    check("GRAPH_PINS_333", graph_pin_matches == len(manifest) == 333, graph_pin_matches)
    chosen = {p: min(candidates[p], key=lambda item: item[0]) for p in PARTITIONS}
    a_union, b_union = set().union(*all_nodes.values()), set().union(*reachable.values())
    check("A_REPLAY", len(a_union) == 268153, len(a_union))
    check("B_REPLAY", len(b_union) == 34, len(b_union))
    check("C_REPLAY", sum(len(candidates[p]) for p in PARTITIONS) == 141,
          {p: len(candidates[p]) for p in PARTITIONS})

    check("BINDING_SHA", sha(args.binding.resolve()) == BINDING_SHA, sha(args.binding.resolve()))
    mapping: dict[int, str] = {}
    with args.binding.resolve().open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            mapping[int(row["index_id"])] = row["canonical_entity_uuid"]
    selected_uuids = {mapping[int(node)] for p in PARTITIONS for node in (chosen[p][1], chosen[p][2])}
    selected_events = {chosen[p][0][1] for p in PARTITIONS}
    sealed = load(mb1r / "arm_v_output.json")
    sealed_nodes = {node for row in sealed["partitions"].values() for node in row["selected_subgraph"]["nodes"]}
    sealed_events = {edge["event_uuid"] for row in sealed["partitions"].values() for edge in row["selected_subgraph"]["edges"]}
    check("E_NODE_REPLAY", selected_uuids == sealed_nodes and len(selected_uuids) == 6, sorted(selected_uuids))
    check("E_EDGE_REPLAY", selected_events == sealed_events and len(selected_events) == 4, sorted(selected_events))
    reconcile = load(out / "arm_v_replay_reconciliation.json")
    check("BYTE_RECONCILIATION", reconcile.get("replay_output_byte_equal") is True and
          reconcile.get("replay_arm_seal") == sealed.get("arm_seal"), reconcile.get("status"))

    gt_nodes: set[str] = set()
    gt_pin_matches = 0
    for relative, expected in GT_PIN_ROWS:
        path = orthrus / "Ground_Truth/darpa" / relative
        gt_pin_matches += sha(path) == expected
        with path.open("r", encoding="utf-8", newline="") as stream:
            gt_nodes.update(row[0].strip().lower() for row in csv.reader(stream) if row)
    check("GT_PINS_3", gt_pin_matches == 3, gt_pin_matches)
    check("GT_NODES_72", len(gt_nodes) == 72, len(gt_nodes))
    reverse = {uuid: str(index_id) for index_id, uuid in mapping.items()}
    fate = Counter()
    recomputed_rows = []
    for uuid in sorted(gt_nodes):
        index_id = reverse.get(uuid)
        in_a = index_id in a_union if index_id is not None else False
        in_b = index_id in b_union if index_id is not None else False
        emitted = uuid in selected_uuids
        if not in_a:
            disposition, loss = "NEVER_IN_MU1_BOUND_GRAPH", "A"
        elif not in_b:
            disposition, loss = "IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI", "B"
        elif not emitted:
            disposition, loss = "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE", "E"
        else:
            disposition, loss = "EMITTED_AND_IN_GT", "F_NONE"
        fate[disposition] += 1
        recomputed_rows.append((uuid, index_id, in_a, in_b, emitted, disposition, loss))
    delivered = [json.loads(line) for line in (out / "gt_node_earliest_loss_table.jsonl").read_text(encoding="utf-8").splitlines()]
    delivered_compact = [(row["canonical_entity_uuid"], row["index_id"], row["in_stage_a"], row["in_stage_b"],
                          row["emitted_stage_e"], row["earliest_fate"], row["first_irreversible_loss_stage"])
                         for row in delivered]
    check("GT_TABLE_72", len(delivered) == len({row["canonical_entity_uuid"] for row in delivered}) == 72, len(delivered))
    check("GT_TABLE_REPLAY", delivered_compact == recomputed_rows, dict(fate))
    check("FATE_4_60_8", fate == Counter({"NEVER_IN_MU1_BOUND_GRAPH": 4,
          "IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI": 60,
          "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE": 8}), dict(fate))
    check("F_ZERO", not (selected_uuids & gt_nodes), len(selected_uuids & gt_nodes))
    stage = load(out / "stage_funnel_counts.json")
    check("STAGE_COUNTS", [stage[x] for x in "ABCDEF"] == [268153, 34, 141, 0, 6, 0],
          [stage[x] for x in "ABCDEF"])
    check("GT_SURVIVAL", [stage["gt_survival"][x] for x in "ABCE"] == [68, 8, 8, 0],
          stage["gt_survival"])
    first = load(out / "first_irreversible_loss_stage_report.json")
    check("FIRST_STAGE_E", first.get("first_irreversible_loss_stage") == "E_DIRECT_DEPENDENCY_FINAL_SELECTION" and
          first.get("unique") is True, first.get("first_irreversible_loss_stage"))
    architecture = load(out / "architecture_participation_report.json")
    check("DIRECT_ONLY", architecture.get("natural_path_is_direct_dependency_only") is True, architecture.get("status"))
    check("NO_HYPOTHESIS_COMPETITION_HT2", architecture.get("hypothesis_objects_created") is False and
          architecture.get("pairwise_competition_invoked") is False and
          architecture.get("ht2_relation_classifier_invoked") is False, architecture.get("mechanisms_not_exercised"))
    overlay = load(out / "diagnostic_gt_overlay_report.json")
    check("OVERLAY_POST_SEAL", overlay.get("overlay_after_reconciled_natural_replay") is True and
          overlay.get("gt_read_by_mechanism") is False and overlay.get("gt_read_by_selection") is False, overlay.get("status"))
    emitted = [json.loads(line) for line in (out / "emitted_node_disposition.jsonl").read_text(encoding="utf-8").splitlines()]
    check("EMITTED_SIX_FALSE_POSITIVES", len(emitted) == 6 and all(row["disposition"] ==
          "SELECTED_AND_EMITTED_BUT_NOT_IN_GT" for row in emitted), len(emitted))
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode != 0
    check("GIT_NOT_STAGED", not staged, staged)

    mismatch = sum(row["status"] != "MATCH" for row in checks)
    report = {"schema_version": "vesta-pids-vd1-independent-verifier-v0.1",
              "generator_module_imported": False, "diagnostic_generator_imported": False,
              "mb1r_comparison_rerun": False, "detection_rerun": False,
              "checks": checks, "n_checks": len(checks), "n_match": len(checks) - mismatch,
              "n_mismatch": mismatch, "status": "MATCH" if mismatch == 0 else "MISMATCH"}
    (out / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({"status": report["status"], "checks": len(checks), "mismatch": mismatch}, sort_keys=True))
    return 0 if mismatch == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
