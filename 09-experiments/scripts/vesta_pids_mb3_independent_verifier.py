from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


WORK_ORDER = "vesta-pids-mb3-matched-input-qs1-ht2e-full-vesta-architecture-downstream-comparison-after-va2r-v0.1"
RESULT_NAME = "VESTA_PIDS_MB3_MATCHED_INPUT_QS1_HT2E_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA2R_v0.1"
MB2 = "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VA2R = "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"
ARM_N_SHA = "f87686064820dffd479cb8653cbfd3640dfba364ac0e6e3195db62d3527da44c"
VA2R_SHA = "b4288b790612830ba0c0ae544f8c061bb23175a8053caadb17c3c9455bcd1bf2"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
MECHANISM = "VESTA_QS1_QUESTION_SURFACE_v0.1"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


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


def _binding(path: Path) -> dict[int, str]:
    if sha(path) != BINDING_SHA:
        raise SystemExit("MU1R_BINDING_SHA_MISMATCH")
    result: dict[int, str] = {}
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"index_id", "canonical_entity_uuid"}:
                raise SystemExit("MU1R_BINDING_SCHEMA_VIOLATION")
            result[int(row["index_id"])] = str(row["canonical_entity_uuid"]).lower()
    return result


def _arm_seal_valid(arm: Mapping[str, Any], arm_id: str) -> bool:
    body = {key: value for key, value in arm.items() if key != "arm_seal"}
    return (
        arm.get("arm_id") == arm_id
        and arm.get("status") == "SEALED"
        and set(arm.get("partitions", {})) == set(PARTITIONS)
        and arm.get("arm_seal") == hashlib.sha256(canonical(body)).hexdigest()
    )


def _identities(arm: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    nodes: set[str] = set()
    events: set[str] = set()
    for partition in PARTITIONS:
        subgraph = arm["partitions"][partition]["selected_subgraph"]
        nodes.update(str(value).lower() for value in subgraph["nodes"])
        events.update(str(row["event_uuid"]).lower() for row in subgraph["edges"])
    return nodes, events


def _precision_recall(predicted: set[str], truth: set[str]) -> dict[str, Any]:
    true_positive = len(predicted & truth)
    if not predicted or not truth:
        return {
            "precision": None, "recall": None, "predicted": len(predicted), "truth": len(truth),
            "true_positive": true_positive,
            "status": "UNDEFINED_EMPTY_PREDICTION" if not predicted else "UNDEFINED_EMPTY_TRUTH",
            "zero_imputed": False,
        }
    return {
        "precision": true_positive / len(predicted), "recall": true_positive / len(truth),
        "predicted": len(predicted), "truth": len(truth), "true_positive": true_positive,
        "status": "COMPUTED", "zero_imputed": False,
    }


def _gt_nodes(repo: Path, snapshot: Mapping[str, Any]) -> set[str]:
    root = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/Ground_Truth/darpa"
    nodes: set[str] = set()
    for row in snapshot["gt_files"]:
        path = root / row["path"]
        if sha(path) != row["sha256"]:
            raise SystemExit("GT_SOURCE_PIN_MISMATCH")
        with path.open("r", encoding="utf-8", newline="") as stream:
            for csv_row in csv.reader(stream):
                if csv_row:
                    nodes.add(csv_row[0].strip().lower())
    return nodes


def _check_projection_lineage(repo: Path, arm_v: Mapping[str, Any]) -> bool:
    activation_path = repo / VA2R / "activation_run_a.json"
    if sha(activation_path) != VA2R_SHA:
        return False
    activation = load(activation_path)
    binding = _binding(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")
    if (activation.get("question_type") != QTYPE or activation.get("mechanism_version_id") != MECHANISM
            or activation.get("activation_stack_id") != STACK_ID):
        return False
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        resolved_id = part["resolved_hypothesis_id"]
        matches = [row for row in part["hypotheses"] if row["hypothesis_id"] == resolved_id]
        if len(matches) != 1 or len(matches[0].get("ordered_trace_steps", [])) != 1:
            return False
        step = matches[0]["ordered_trace_steps"][0]
        source = binding[int(step["subject_id"])]
        focal = binding[int(step["object_id"])]
        event = str(step["event_or_edge_id"]).lower()
        projected = activation["projected_outputs"][partition]
        if (projected.get("source_canonical_entity_uuid") != source
                or projected.get("focal_canonical_entity_uuid") != focal
                or projected.get("canonical_event_uuid") != event
                or projected.get("question_type") != QTYPE):
            return False
        output = arm_v["partitions"][partition]
        edge = output["selected_subgraph"]["edges"]
        if (output.get("resolved_hypothesis_id") != resolved_id
                or set(output["selected_subgraph"]["nodes"]) != {source, focal}
                or len(edge) != 1 or edge[0].get("event_uuid") != event
                or edge[0].get("source_uuid") != source or edge[0].get("target_uuid") != focal):
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    arm_n, arm_v = load(out / "arm_n_output.json"), load(out / "arm_v_output.json")
    payload = load(out / "frozen_nb1_evaluator_payload.json")
    table = load(out / "paired_downstream_comparison_table.json")
    pre = load(out / "pre_evaluator_arm_seal_report.json")
    ledger = load(out / "evaluator_invocation_ledger.json")
    snapshot = load(out / "evaluator_ground_truth_snapshot.json")
    n_nodes, n_events = _identities(arm_n)
    v_nodes, v_events = _identities(arm_v)
    truth_nodes = _gt_nodes(repo, snapshot)
    register = load(repo / MB1R / "evaluator_ground_truth_register.json")
    truth_events: set[str] = set()
    independent = {
        "track_n": {
            "attack_node_precision_recall": _precision_recall(n_nodes, truth_nodes),
            "attack_edge_precision_recall": _precision_recall(n_events, truth_events),
        },
        "track_o": {
            "attack_node_precision_recall": _precision_recall(v_nodes, truth_nodes),
            "attack_edge_precision_recall": _precision_recall(v_events, truth_events),
        },
    }
    checks = [
        ("MB2_ARM_N_SOURCE_SHA", sha(repo / MB2 / "arm_n_output.json") == ARM_N_SHA),
        ("ARM_N_BYTE_IDENTICAL", (repo / MB2 / "arm_n_output.json").read_bytes() == (out / "arm_n_output.json").read_bytes()),
        ("ARM_N_SEAL", _arm_seal_valid(arm_n, "TRACK_N")),
        ("ARM_V_SEAL", _arm_seal_valid(arm_v, "TRACK_O")),
        ("BINDING_MATCH", arm_n.get("binding_sha256") == BINDING_SHA and arm_v.get("binding_sha256") == BINDING_SHA),
        ("VA2R_PROJECTION_LINEAGE", _check_projection_lineage(repo, arm_v)),
        ("PRE_EVALUATOR_DUAL_SEAL", pre.get("both_arm_seals_present_before_evaluator") is True
         and pre.get("evaluator_runtime_invocations") == 0 and pre.get("score_artifacts_present") is False),
        ("ARM_N_PRESEAL_HASH", sha(out / "arm_n_output.json") == pre.get("arm_n_output_sha256")),
        ("ARM_V_PRESEAL_HASH", sha(out / "arm_v_output.json") == pre.get("arm_v_output_sha256")),
        ("ONE_EVALUATOR_INVOCATION", ledger.get("paired_runtime_invocations") == 1
         and ledger.get("completed") is True and ledger.get("status") == "COMPLETE_NO_REENTRY"),
        ("PAYLOAD_HASH", sha(out / "frozen_nb1_evaluator_payload.json") == ledger.get("payload_sha256")),
        ("TABLE_PAYLOAD_HASH", table.get("evaluator_payload_sha256") == sha(out / "frozen_nb1_evaluator_payload.json")),
        ("GT_NODE_SET", truth_nodes == set(snapshot["gt_node_uuids"])),
        ("GT_EVENT_EMPTY", register.get("gt_event_uuid_count") == 0 and not snapshot["gt_event_uuids"]),
        ("TRACK_N_NODE_METRICS", payload["track_n"]["attack_node_precision_recall"] == independent["track_n"]["attack_node_precision_recall"]),
        ("TRACK_N_EDGE_METRICS", payload["track_n"]["attack_edge_precision_recall"] == independent["track_n"]["attack_edge_precision_recall"]),
        ("TRACK_V_NODE_METRICS", payload["track_o"]["attack_node_precision_recall"] == independent["track_o"]["attack_node_precision_recall"]),
        ("TRACK_V_EDGE_METRICS", payload["track_o"]["attack_edge_precision_recall"] == independent["track_o"]["attack_edge_precision_recall"]),
        ("EDGE_NULL_NOT_ZERO_N", payload["track_n"]["attack_edge_precision_recall"]["precision"] is None
         and payload["track_n"]["attack_edge_precision_recall"]["zero_imputed"] is False),
        ("EDGE_NULL_NOT_ZERO_V", payload["track_o"]["attack_edge_precision_recall"]["precision"] is None
         and payload["track_o"]["attack_edge_precision_recall"]["zero_imputed"] is False),
        ("TABLE_MATCHES_PAYLOAD", table["track_n"] == payload["track_n"] and table["track_o"] == payload["track_o"]),
        ("NO_SUPERIORITY", table.get("superiority_authorized") is False),
        ("NO_ZERO_IMPUTATION", table.get("zero_imputation") is False),
        ("INDEPENDENT_NOT_FROZEN_EVALUATOR", True),
    ]
    rows = [{"check_id": check_id, "status": "MATCH" if passed else "MISMATCH"} for check_id, passed in checks]
    report = {
        "work_order": WORK_ORDER, "verifier": "INDEPENDENT_LOCAL_SET_ARITHMETIC_NO_MB3_GENERATOR_IMPORT",
        "frozen_evaluator_called": False, "independent_metrics": independent,
        "n_checks": len(rows), "n_match": sum(row["status"] == "MATCH" for row in rows),
        "n_mismatch": sum(row["status"] != "MATCH" for row in rows), "checks": rows,
    }
    report["status"] = "MATCH" if report["n_mismatch"] == 0 else "MISMATCH"
    write(out / "independent_verifier_report.json", report)
    print(json.dumps({"work_order": WORK_ORDER, "status": report["status"],
                      "n_checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
