from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb2-matched-input-full-vesta-architecture-downstream-comparison-after-va1-v0.1"
RESULT_NAME = "VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")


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


def metric(predicted: set[str], truth: set[str]) -> dict[str, Any]:
    tp = len(predicted & truth)
    if not predicted:
        status, precision, recall = "UNDEFINED_EMPTY_PREDICTION", None, None
    elif not truth:
        status, precision, recall = "UNDEFINED_EMPTY_TRUTH", None, None
    else:
        status, precision, recall = "COMPUTED", tp / len(predicted), tp / len(truth)
    return {"true_positive": tp, "predicted": len(predicted), "truth": len(truth),
            "precision": precision, "recall": recall, "status": status, "zero_imputed": False}


def identities(arm: dict[str, Any]) -> tuple[set[str], set[str]]:
    nodes, events = set(), set()
    for partition in PARTITIONS:
        graph = arm["partitions"][partition]["selected_subgraph"]
        nodes.update(str(value).lower() for value in graph["nodes"])
        events.update(str(row["event_uuid"]).lower() for row in graph["edges"])
    return nodes, events


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "observed": observed, "status": "MATCH" if condition else "MISMATCH"})

    pins = load(out / "entry_pin_validation.json")
    phase0 = load(out / "phase0_freeze_manifest.json")
    source = load(out / "arm_source_decision.json")
    n_seal, v_seal = load(out / "arm_n_output_seal.json"), load(out / "arm_v_output_seal.json")
    arm_n, arm_v = load(out / "arm_n_output.json"), load(out / "arm_v_output.json")
    joined, table = load(out / "joined_outputs.json"), load(out / "paired_downstream_comparison_table.json")
    truth = load(out / "evaluator_ground_truth_snapshot.json")
    participation = load(out / "arm_v_participation_reaffirmation.json")

    check("ENTRY_PINS", pins["n_mismatch"] == 0 and pins["status"] == "MATCH", [pins["n_pins"], pins["n_mismatch"]])
    check("PHASE0", phase0["status"] == "FROZEN_PASS", phase0["status"])
    check("SOURCE_DECISION", source["arm_n_source"] == "MB1R_CONSUMED" and source["arm_v_source"] == "VA1_CONSUMED",
          [source["arm_n_source"], source["arm_v_source"]])
    check("ARM_N_SOURCE_BYTES", sha(out / "arm_n_output.json") == n_seal["source_sha256"], sha(out / "arm_n_output.json"))
    check("ARM_V_OUTPUT_BYTES", sha(out / "arm_v_output.json") == v_seal["output_sha256"], sha(out / "arm_v_output.json"))

    for label, arm, seal in (("N", arm_n, n_seal), ("V", arm_v, v_seal)):
        body = {key: value for key, value in arm.items() if key != "arm_seal"}
        digest = hashlib.sha256(canonical(body)).hexdigest()
        check(f"ARM_{label}_SEAL", digest == arm["arm_seal"] == seal["arm_seal"], digest)
        check(f"ARM_{label}_PARTITIONS", set(arm["partitions"]) == set(PARTITIONS), sorted(arm["partitions"]))

    required = {
        "evidencegraph_bound": True, "investigation_slots_invoked": True,
        "hypothesis_objects_created": True, "pairwise_classification_invoked": True,
        "ht2_invoked": True, "natural_competition_logic_invoked": True,
        "uncertainty_resolution_invoked": True, "natural_path_direct_dependency_only": False,
    }
    for key, expected in required.items():
        check(f"PARTICIPATION_{key.upper()}", participation[key] == expected, participation[key])
    check("HYPOTHESIS_COUNT", participation["n_hypothesis_objects"] == 12, participation["n_hypothesis_objects"])
    check("PAIRWISE_COUNT", participation["n_pairwise"] == 13, participation["n_pairwise"])
    check("COMPETITION_COUNT", participation["n_formed_competition_sets"] == 4, participation["n_formed_competition_sets"])

    rows = {}
    for partition in PARTITIONS:
        n_graph = arm_n["partitions"][partition]["selected_subgraph"]
        v_graph = arm_v["partitions"][partition]["selected_subgraph"]
        nn, vn = {x.lower() for x in n_graph["nodes"]}, {x.lower() for x in v_graph["nodes"]}
        ne = {x["event_uuid"].lower() for x in n_graph["edges"]}
        ve = {x["event_uuid"].lower() for x in v_graph["edges"]}
        rows[partition] = (sorted(nn & vn), sorted(ne & ve))
        observed = joined["partitions"][partition]
        check(f"JOIN_{partition}_NODES", observed["shared_node_uuids"] == rows[partition][0], observed["shared_node_uuids"])
        check(f"JOIN_{partition}_EVENTS", observed["shared_event_uuids"] == rows[partition][1], observed["shared_event_uuids"])

    n_nodes, n_events = identities(arm_n)
    v_nodes, v_events = identities(arm_v)
    gt_nodes, gt_events = set(truth["gt_node_uuids"]), set(truth["gt_event_uuids"])
    replay = {
        "track_n": {"attack_node_precision_recall": metric(n_nodes, gt_nodes), "attack_edge_precision_recall": metric(n_events, gt_events)},
        "track_o": {"attack_node_precision_recall": metric(v_nodes, gt_nodes), "attack_edge_precision_recall": metric(v_events, gt_events)},
    }
    check("METRIC_TRACK_N", replay["track_n"] == table["track_n"], replay["track_n"])
    check("METRIC_TRACK_V", replay["track_o"] == table["track_o"], replay["track_o"])
    check("NO_ZERO_IMPUTATION", table["zero_imputation"] is False and
          table["track_n"]["attack_edge_precision_recall"]["precision"] is None and
          table["track_o"]["attack_edge_precision_recall"]["precision"] is None, False)
    check("GT_REASONING_ZERO", load(out / "arm_n_gt_consumption_census.json")["reasoning_gt_reads"] == 0 and
          load(out / "arm_v_gt_consumption_census.json")["reasoning_gt_reads"] == 0, 0)
    check("SUPERIORITY_FALSE", table["superiority_authorized"] is False, table["superiority_authorized"])

    gate_path = out / "vesta_pids_mb2_gate_decision.json"
    if gate_path.exists():
        gate = load(gate_path)
        check("GATE_SUCCESS_A", gate["success_criterion"] == "SUCCESS-A" and
              gate["vesta_pids_mb2_gate"] == "PASS_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_SEALED",
              gate["vesta_pids_mb2_gate"])
        check("GATE_METRICS", gate["arm_n_node_p"] == table["track_n"]["attack_node_precision_recall"]["precision"] and
              gate["arm_v_node_p"] == table["track_o"]["attack_node_precision_recall"]["precision"],
              [gate["arm_n_node_p"], gate["arm_v_node_p"]])
        check("GATE_CLAIM_CEILING", gate["superiority_authorized"] is False and gate["track_f_changed"] is False,
              [gate["superiority_authorized"], gate["track_f_changed"]])

    mismatches = sum(row["status"] != "MATCH" for row in checks)
    return {"work_order": WORK_ORDER, "n_checks": len(checks), "n_match": len(checks) - mismatches,
            "n_mismatch": mismatches, "generator_module_imported": False,
            "mb1r_comparison_module_imported": False, "third_replay": True,
            "checks": checks, "status": "MATCH" if mismatches == 0 else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    report = verify(repo, out)
    (out / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({key: report[key] for key in ("n_checks", "n_mismatch", "status")}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
