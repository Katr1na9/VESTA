from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
GT_FILES = (
    ("darpa/E3-CADETS/node_Nginx_Backdoor_06.csv", "28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_12.csv", "43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986"),
    ("darpa/E3-CADETS/node_Nginx_Backdoor_13.csv", "0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de"),
)
WINDOWS = {
    "graph_6": (1522972800000000000, 1523059200000000000),
    "graph_11": (1523404800000000000, 1523491200000000000),
    "graph_12": (1523491200000000000, 1523577600000000000),
    "graph_13": (1523577600000000000, 1523664000000000000),
}


def canonical(v: Any) -> bytes:
    return (json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_value(v: Any) -> str:
    return hashlib.sha256(canonical(v)).hexdigest()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def identities(arm: dict[str, Any]) -> tuple[set[str], set[str]]:
    nodes, events = set(), set()
    for row in arm["partitions"].values():
        nodes.update(str(x).strip().lower() for x in row["selected_subgraph"]["nodes"])
        events.update(str(x["event_uuid"]).strip().lower() for x in row["selected_subgraph"]["edges"])
    return nodes, events


def pr(pred: set[str], truth: set[str]) -> dict[str, Any]:
    tp = len(pred & truth)
    if not pred:
        status, p, r = "UNDEFINED_EMPTY_PREDICTION", None, None
    elif not truth:
        status, p, r = "UNDEFINED_EMPTY_TRUTH", None, None
    else:
        status, p, r = "COMPUTED", tp / len(pred), tp / len(truth)
    return {"true_positive": tp, "predicted": len(pred), "truth": len(truth), "precision": p, "recall": r, "status": status, "zero_imputed": False}


def gt_truth(orthrus: Path) -> tuple[set[str], set[str], dict[str, int], list[bool]]:
    import psycopg2
    nodes, matches = set(), []
    for rel, expected in GT_FILES:
        p = orthrus / "Ground_Truth/darpa" / rel
        matches.append(sha(p) == expected)
        with p.open("r", encoding="utf-8", newline="") as f:
            nodes.update(row[0].strip().lower() for row in csv.reader(f) if row)
    conn = psycopg2.connect(host="postgres", port=5432, dbname="cadets_e3", user="postgres", password="postgres")
    try:
        events, counts = set(), {}
        with conn.cursor() as cur:
            for part in PARTITIONS:
                start, end = WINDOWS[part]
                cur.execute("SELECT event_uuid FROM event_table WHERE timestamp_rec >= %s AND timestamp_rec < %s AND src_node = ANY(%s) AND dst_node = ANY(%s);", (start, end, sorted(nodes), sorted(nodes)))
                selected = {str(row[0]).strip().lower() for row in cur.fetchall()}
                events.update(selected); counts[part] = len(selected)
    finally:
        conn.close()
    return nodes, events, counts, matches


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--repo-root", type=Path, required=True); ap.add_argument("--result-root", type=Path, required=True); ap.add_argument("--orthrus-root", type=Path, required=True)
    a = ap.parse_args(); repo, out, orthrus = a.repo_root.resolve(), a.result_root.resolve(), a.orthrus_root.resolve()
    checks: list[dict[str, Any]] = []
    def check(cid: str, ok: bool, observed: Any = None) -> None:
        checks.append({"check_id": cid, "status": "MATCH" if ok else "MISMATCH", "observed": observed})

    entry = load(out / "entry_pin_validation.json")
    check("ENTRY_27_OF_27", entry.get("n_pins") == 27 and entry.get("n_mismatch") == 0, [entry.get("n_pins"), entry.get("n_mismatch")])
    for row in entry["rows"]:
        if row["pin_id"] == "ORTHRUS_HEAD":
            actual = subprocess.check_output(["git", "-C", str(repo / row["path"]), "rev-parse", "HEAD"], text=True).strip()
        else:
            actual = sha(repo / row["path"])
        check("PIN_" + row["pin_id"], actual == row["expected_sha256"] == row["actual_sha256"], actual)

    phase = load(out / "phase0_freeze_manifest.json")
    check("PHASE0_FROZEN_PASS", phase.get("status") == "FROZEN_PASS" and phase.get("phase0_pass_for_runtime") is True, phase.get("status"))
    check("PHASE0_DOC_HASHES", all(sha(out / x["path"]) == x["sha256"] for x in phase["documents"]), len(phase["documents"]))
    check("PHASE0_ZERO_RUNTIME", phase.get("runtime_invocations_at_freeze") == {"arm_n": 0, "arm_v": 0, "evaluator": 0}, phase.get("runtime_invocations_at_freeze"))

    report = load(out / "shared_gt_free_projection_report.json")
    nrows = npois = bad = 0
    with (out / "shared_mu1_detector_projection.jsonl").open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line); nrows += 1; npois += row.get("y_hat") == 1; bad += set(row) != {"node_id", "score_hex", "y_hat"}
    check("PROJECTION_268153", nrows == report.get("n_records") == 268153, nrows)
    check("PROJECTION_17_POIS", npois == report.get("n_pois") == 17, npois)
    check("PROJECTION_SCHEMA", bad == 0 and report.get("forbidden_fields_in_projection") == [], bad)
    check("PROJECTION_HASH", sha(out / "shared_mu1_detector_projection.jsonl") == report.get("projection_sha256"), report.get("projection_sha256"))
    graph_manifest = load(out / "shared_mu1_graph_manifest.json")
    graph_matches = [sha(orthrus / row["path"]) == row["sha256"] for row in graph_manifest["rows"]]
    check("GRAPH_333_PINS", graph_manifest.get("n_graphs") == len(graph_matches) == 333 and all(graph_matches), sum(graph_matches))
    binding = repo / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl"
    check("BINDING_PIN", sha(binding) == BINDING_SHA, sha(binding))

    arms = {"N": load(out / "arm_n_output.json"), "V": load(out / "arm_v_output.json")}
    for label, arm in arms.items():
        body = {k: v for k, v in arm.items() if k != "arm_seal"}
        check(f"ARM_{label}_SEAL", arm.get("arm_seal") == sha_value(body), arm.get("arm_seal"))
        check(f"ARM_{label}_SCOPE", set(arm.get("partitions", {})) == set(PARTITIONS), sorted(arm.get("partitions", {})))
        check(f"ARM_{label}_BINDING", arm.get("binding_sha256") == BINDING_SHA and arm.get("binding_use") == "OUTPUT_IDENTITY_PROJECTION_ONLY", arm.get("binding_sha256"))
        pchecks = []
        for part in arm["partitions"].values():
            pbody = {k: v for k, v in part.items() if k != "output_seal"}
            pchecks.append(part.get("output_seal") == sha_value(pbody))
        check(f"ARM_{label}_PARTITION_SEALS", all(pchecks), sum(pchecks))
    check("BOTH_SEALS_PRE_EVALUATOR", (out / "arm_n_orthrus_reconstruction_output_seal.json").stat().st_mtime < (out / "joined_outputs.json").stat().st_mtime and (out / "arm_v_vesta_downstream_output_seal.json").stat().st_mtime < (out / "joined_outputs.json").stat().st_mtime, True)

    for label in ("n", "v"):
        census = load(out / f"arm_{label}_gt_consumption_census.json")
        projection = load(out / f"arm_{label}_identity_projection_report.json")
        check(f"ARM_{label.upper()}_GT_ZERO", census.get("gt_items_consumed_by_reasoning") == 0 and census.get("forbidden_reasoning_calls") == [], census.get("gt_items_consumed_by_reasoning"))
        check(f"ARM_{label.upper()}_IDENTITY_PURPOSE", projection.get("binding_loaded_after_mechanism_selection") is True and projection.get("binding_controlled_poi") is False and projection.get("binding_controlled_traversal") is False and projection.get("binding_controlled_score") is False, projection.get("status"))
    src = (repo / "09-experiments/scripts/vesta_pids_mb1r_runtime.py").read_text(encoding="utf-8")
    forbidden = ('value["y_true"]', "value['y_true']", "get_ground_truth(", "tracing.main(", "depimpact.main(")
    check("SOURCE_GT_WRAPPERS_ABSENT", not any(x in src for x in forbidden), [x for x in forbidden if x in src])
    check("BINDING_AFTER_N_SELECTION", src.index("mapping = load_binding(binding_path)", src.index("def arm_n")) > src.index("if pois_seen != pois", src.index("def arm_n")), True)
    check("BINDING_AFTER_V_SELECTION", src.index("mapping = load_binding(binding_path)", src.index("def arm_v")) > src.index("chosen =", src.index("def arm_v")), True)

    joined = load(out / "joined_outputs.json"); jbody = {k: v for k, v in joined.items() if k != "join_seal"}
    check("JOIN_SEAL", joined.get("join_seal") == sha_value(jbody), joined.get("join_seal"))
    check("JOIN_BINDS_ARMS", joined.get("track_n_arm_seal") == arms["N"].get("arm_seal") and joined.get("track_o_arm_seal") == arms["V"].get("arm_seal"), True)
    check("JOIN_ZERO_IMPUTATION_FALSE", joined.get("zero_imputation") is False, joined.get("zero_imputation"))

    gt_nodes, gt_events, gt_counts, gt_matches = gt_truth(orthrus)
    gtreg = load(out / "evaluator_ground_truth_register.json")
    check("GT_PINS_3_OF_3", all(gt_matches), sum(gt_matches))
    check("GT_NODE_REPLAY", len(gt_nodes) == gtreg.get("gt_node_uuid_count"), len(gt_nodes))
    check("GT_EVENT_REPLAY", len(gt_events) == gtreg.get("gt_event_uuid_count") and gt_counts == gtreg.get("gt_event_count_by_partition"), [len(gt_events), gt_counts])
    table = load(out / "paired_downstream_comparison_table.json")
    for label, key in (("N", "track_n"), ("V", "track_o")):
        nodes, events = identities(arms[label])
        check(f"{label}_NODE_METRIC_REPLAY", table[key]["attack_node_precision_recall"] == pr(nodes, gt_nodes), table[key]["attack_node_precision_recall"])
        check(f"{label}_EDGE_METRIC_REPLAY", table[key]["attack_edge_precision_recall"] == pr(events, gt_events), table[key]["attack_edge_precision_recall"])
    check("NO_ZERO_IMPUTATION", table.get("zero_imputation") is False and all(table[a][m].get("zero_imputed") is False for a in ("track_n", "track_o") for m in ("attack_node_precision_recall", "attack_edge_precision_recall")), False)
    check("SUPERIORITY_FALSE", table.get("superiority_authorized") is False, table.get("superiority_authorized"))
    identity = load(out / "identity_binding_use_audit.json")
    check("IDENTITY_SAME_AND_PROJECTION_ONLY", identity.get("same_bytes") is True and identity.get("used_as_reconstruction_feature") is False, identity.get("status"))
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode != 0
    check("GIT_NOT_STAGED", not staged, staged)

    mismatch = sum(x["status"] != "MATCH" for x in checks)
    result = {"schema_version": "vesta-pids-mb1r-independent-verifier-v0.1", "work_order": WORK_ORDER, "generator_module_imported": False, "reconstruction_runtime_invoked": False, "evaluator_runtime_invoked": False, "database_requery_performed": True, "checks": checks, "n_checks": len(checks), "n_match": len(checks)-mismatch, "n_mismatch": mismatch, "status": "MATCH" if mismatch == 0 else "MISMATCH"}
    (out / "independent_verifier_report.json").write_bytes(canonical(result))
    print(json.dumps({"status": result["status"], "checks": len(checks), "mismatch": mismatch}, sort_keys=True))
    return 0 if mismatch == 0 else 2

if __name__ == "__main__":
    raise SystemExit(main())