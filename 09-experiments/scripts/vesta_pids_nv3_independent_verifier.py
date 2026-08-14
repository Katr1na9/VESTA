from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv3-track-n-vs-track-o-cadets-e3-natural-privileged-"
    "matched-comparison-after-np4-v0.1"
)
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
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
CRITICAL_PINS = {
    "NP4_GATE": "b00f27531e894f3a980d3a42b28b58bc61be5743fef3773ebecc67f2aadfe49b",
    "NP4_SUMS": "090fae5b2c02b89ffd83206462586d0635b461c06d24f0c13248f89d52e7d49d",
    "NP4_REQUESTABILITY": "337ab3befc6596735c4ad19a64aafe4d3779cf5a0ce0833707a9b2c62cf4ee95",
    "NP4_ARTIFACT_INVENTORY": "99dcc4321da733b30393f28a64f29211aafd84af633c7c868fb50e1e99ab62f5",
    "NB1_UNIT": "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd",
    "NB1_EVALUATOR": "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52",
    "NB1_JOIN": "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57",
    "TO1_GATE": "4291ac09eba2a3893ec1a311e28c63373f3edcd01773ade399f676e060a7da13",
    "OP1_PARITY": "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    "NG1_GATE": "b09d5e193244ba3b619218d7260317f13cc509c8ee28fbc339b603cd75c6102d",
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def identities(arm: dict[str, Any]) -> tuple[set[str], set[str]]:
    nodes, events = set(), set()
    for row in arm["partitions"].values():
        nodes.update(str(value).strip().lower() for value in row["selected_subgraph"]["nodes"])
        events.update(str(edge["event_uuid"]).strip().lower() for edge in row["selected_subgraph"]["edges"])
    return nodes, events


def pr(predicted: set[str], truth: set[str]) -> dict[str, Any]:
    tp = len(predicted & truth)
    if not predicted:
        status, precision, recall = "UNDEFINED_EMPTY_PREDICTION", None, None
    elif not truth:
        status, precision, recall = "UNDEFINED_EMPTY_TRUTH", None, None
    else:
        status, precision, recall = "COMPUTED", tp / len(predicted), tp / len(truth)
    return {"true_positive": tp, "predicted": len(predicted), "truth": len(truth),
            "precision": precision, "recall": recall, "status": status, "zero_imputed": False}


def gt_truth(orthrus_root: Path) -> tuple[set[str], set[str], dict[str, int], list[bool]]:
    import psycopg2

    gt_root = orthrus_root / "Ground_Truth/darpa"
    nodes: set[str] = set()
    pin_matches = []
    for relative, expected in GT_FILES:
        path = gt_root / relative
        pin_matches.append(sha_file(path) == expected)
        with path.open("r", encoding="utf-8", newline="") as stream:
            nodes.update(row[0].strip().lower() for row in csv.reader(stream) if row)
    connection = psycopg2.connect(host="postgres", port=5432, dbname="cadets_e3", user="postgres", password="postgres")
    try:
        events: set[str] = set()
        counts = {}
        with connection.cursor() as cursor:
            for partition in PARTITIONS:
                start, end = WINDOWS[partition]
                cursor.execute(
                    "SELECT event_uuid FROM event_table WHERE timestamp_rec >= %s AND timestamp_rec < %s "
                    "AND src_node = ANY(%s) AND dst_node = ANY(%s);",
                    (start, end, sorted(nodes), sorted(nodes)),
                )
                selected = {str(row[0]).strip().lower() for row in cursor.fetchall()}
                events.update(selected)
                counts[partition] = len(selected)
    finally:
        connection.close()
    return nodes, events, counts, pin_matches


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    args = parser.parse_args()
    repo, result, orthrus = args.repo_root.resolve(), args.result_root.resolve(), args.orthrus_root.resolve()
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any = None) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    entry = load(result / "entry_pin_validation.json")
    entry_rows = {row["pin_id"]: row for row in entry["rows"]}
    check("ENTRY_20_OF_20", entry.get("n_pins") == 20 and entry.get("n_mismatch") == 0, entry.get("n_pins"))
    for pin_id, expected in CRITICAL_PINS.items():
        row = entry_rows.get(pin_id, {})
        actual = sha_file(repo / row["path"]) if row.get("path") else None
        check(f"PIN_{pin_id}", actual == expected == row.get("expected_sha256"), actual)

    phase0 = load(result / "phase0_independent_verifier_report.json")
    manifest = load(result / "phase0_freeze_manifest.json")
    check("PHASE0_MATCH", phase0.get("status") == "MATCH" and phase0.get("n_mismatch") == 0, phase0.get("status"))
    check("PHASE0_DOC_HASHES", all(sha_file(result / row["path"]) == row["sha256"] for row in manifest["documents"]), len(manifest["documents"]))
    source = load(result / "track_n_arm_source_decision.json")
    eligible = load(result / "np4_consume_eligibility_attestation.json")
    blind = load(result / "outcome_blind_attestation.json")
    check("N_SOURCE_FROZEN_CONSUME", source.get("track_n_source") == "NP4_CONSUMED", source.get("track_n_source"))
    check("CONSUME_ELIGIBLE", eligible.get("status") == "PASS_ELIGIBLE_FOR_CONSUMPTION", eligible.get("status"))
    check("OUTCOME_BLIND", blind.get("track_o_scores_observed_before_freeze") is False and blind.get("paired_evaluator_invocations_before_freeze") == 0, blind.get("status"))

    track_n = load(result / "track_n_arm/track_n_output.json")
    track_o = load(result / "track_o_arm/track_o_output.json")
    for arm_id, arm in (("N", track_n), ("O", track_o)):
        body = {key: value for key, value in arm.items() if key != "arm_seal"}
        check(f"ARM_{arm_id}_SEAL", arm.get("arm_seal") == sha_value(body), arm.get("arm_seal"))
        check(f"ARM_{arm_id}_SCOPE", set(arm.get("partitions", {})) == set(PARTITIONS), sorted(arm.get("partitions", {})))
        partition_seals = []
        for row in arm["partitions"].values():
            row_body = {key: value for key, value in row.items() if key != "output_seal"}
            partition_seals.append(row.get("output_seal") == sha_value(row_body))
        check(f"ARM_{arm_id}_PARTITION_SEALS", all(partition_seals), sum(partition_seals))

    n_runtime = load(result / "track_n_arm/track_n_runtime_report.json")
    o_runtime = load(result / "track_o_arm/track_o_runtime_report.json")
    check("N_CONSUMED_ZERO_NV3_RUNTIME", n_runtime.get("track_n_source") == "NP4_CONSUMED" and n_runtime.get("runtime_invocations_in_nv3") == 0, n_runtime.get("runtime_invocations_in_nv3"))
    check("N_RESULTS_SHA", n_runtime.get("np4_results_pth_sha256") == "d65f016e6c7dc7a5f828a3d182442760b405fcc2928a7de1fa6c1eb76a2b62fa", n_runtime.get("np4_results_pth_sha256"))
    check("N_NO_SEMANTIC_PATCH", n_runtime.get("semantic_patch_applied") is False, n_runtime.get("semantic_patch_applied"))
    check("O_ONE_RUNTIME", o_runtime.get("runtime_invocations") == 1, o_runtime.get("runtime_invocations"))
    check("O_OP1_ZERO_CONSUMPTION", o_runtime.get("n_op1_gt_items_available") == 5 and o_runtime.get("n_op1_gt_items_consumed") == 0, o_runtime.get("op1_gt"))
    check("O_NO_UPGRADE_OR_SYNTH", o_runtime.get("post_freeze_upgrade") is False and o_runtime.get("op3_synthetic_substitute") is False, None)

    joined = load(result / "joined_outputs.json")
    joined_body = {key: value for key, value in joined.items() if key != "join_seal"}
    check("JOIN_SEAL", joined.get("join_seal") == sha_value(joined_body), joined.get("join_seal"))
    check("JOIN_AFTER_BOTH", joined.get("track_n_arm_seal") == track_n.get("arm_seal") and joined.get("track_o_arm_seal") == track_o.get("arm_seal"), None)
    check("JOIN_ZERO_IMPUTATION_FALSE", joined.get("zero_imputation") is False, joined.get("zero_imputation"))

    gt_nodes, gt_events, gt_counts, gt_pins = gt_truth(orthrus)
    register = load(result / "evaluator_ground_truth_register.json")
    check("NG1_THREE_OF_THREE", all(gt_pins), sum(gt_pins))
    check("GT_NODE_REPLAY", len(gt_nodes) == register.get("gt_node_uuid_count"), len(gt_nodes))
    check("GT_EVENT_REPLAY", len(gt_events) == register.get("gt_event_uuid_count") and gt_counts == register.get("gt_event_count_by_partition"), len(gt_events))
    table = load(result / "paired_comparison_table.json")
    n_nodes, n_events = identities(track_n)
    o_nodes, o_events = identities(track_o)
    check("N_NODE_METRIC_REPLAY", table["track_n"]["attack_node_precision_recall"] == pr(n_nodes, gt_nodes), table["track_n"]["attack_node_precision_recall"])
    check("O_NODE_METRIC_REPLAY", table["track_o"]["attack_node_precision_recall"] == pr(o_nodes, gt_nodes), table["track_o"]["attack_node_precision_recall"])
    check("N_EDGE_METRIC_REPLAY", table["track_n"]["attack_edge_precision_recall"] == pr(n_events, gt_events), table["track_n"]["attack_edge_precision_recall"])
    check("O_EDGE_METRIC_REPLAY", table["track_o"]["attack_edge_precision_recall"] == pr(o_events, gt_events), table["track_o"]["attack_edge_precision_recall"])
    check("TABLE_NO_ZERO_IMPUTATION", table.get("zero_imputation") is False and all(table[arm][metric].get("zero_imputed") is False for arm in ("track_n", "track_o") for metric in ("attack_node_precision_recall", "attack_edge_precision_recall")), None)
    check("SUPERIORITY_FALSE", table.get("superiority_authorized") is False, table.get("superiority_authorized"))
    gt_account = load(result / "gt_available_vs_consumed_report.json")
    check("GT_ACCOUNT_COMPLETE", gt_account.get("status") == "COMPLETE" and gt_account.get("n_gt_items_consumed_by_track_n") == 5 and gt_account.get("n_op1_items_consumed_by_track_o") == 0, gt_account.get("status"))

    n_mismatch = sum(row["status"] != "MATCH" for row in checks)
    report = {"schema_version": "vesta-pids-nv3-independent-verifier-v0.1", "generator_imported": False,
              "checks": checks, "n_checks": len(checks), "n_match": len(checks) - n_mismatch,
              "n_mismatch": n_mismatch, "status": "MATCH" if n_mismatch == 0 else "MISMATCH"}
    (result / "independent_verifier_report.json").write_bytes(canonical_bytes(report))
    print(json.dumps({"status": report["status"], "checks": len(checks), "mismatch": n_mismatch}, sort_keys=True))
    return 0 if n_mismatch == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
