from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-vd2-mb2-full-vesta-zero-hit-hypothesis-competition-resolution-attribution-diagnosis-v0.1"
RESULT_NAME = "VESTA_PIDS_VD2_MB2_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTION_DIAGNOSIS_v0.1"
PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
VA1 = "09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
MB2 = "09-experiments/results/VESTA_PIDS_MB2_MATCHED_INPUT_FULL_VESTA_ARCHITECTURE_DOWNSTREAM_COMPARISON_AFTER_VA1_v0.1"
VD1 = "09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hnodes(h: dict[str, Any], binding: dict[str, str]) -> set[str]:
    ids = {str(x) for x in h["identity_lineage"]["node_ids"]}
    ids.update(str(x["identity"]) for x in h["entry_claims"] + h["impact_claims"])
    for step in h["ordered_trace_steps"]:
        ids.update((str(step["subject_id"]), str(step["object_id"])))
    return {binding[x] for x in ids}


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks = []

    def check(check_id: str, ok: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "observed": observed, "status": "MATCH" if ok else "MISMATCH"})

    pins = load(out / "entry_pin_validation.json")
    phase0 = load(out / "phase0_freeze_manifest.json")
    plan = load(out / "outcome_blind_attribution_plan.json")
    activation = load(repo / VA1 / "activation_run_a.json")
    mb2_v = load(repo / MB2 / "arm_v_output.json")
    dd_v = load(repo / MB1R / "arm_v_output.json")
    source_fate = jsonl(repo / VD1 / "gt_node_earliest_loss_table.jsonl")
    binding = {str(x["index_id"]): x["canonical_entity_uuid"] for x in jsonl(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")}
    gt = {x["canonical_entity_uuid"] for x in source_fate}

    check("ENTRY_PINS", pins["n_mismatch"] == 0 and pins["status"] == "MATCH", [pins["n_pins"], pins["n_mismatch"]])
    check("PHASE0", phase0["status"] == "FROZEN_PASS", phase0["status"])
    check("PLAN_PRE_GT", plan["gt_overlay_counts_used_to_define_plan"] is False, plan["status"])

    stages = {key: set() for key in "ABCDEFG"}
    stages["A"] = {x["canonical_entity_uuid"] for x in source_fate if x["in_stage_a"]}
    hmap = {}
    nmap = {}
    n_hyp = n_rel = n_set = n_res = 0
    for partition in PARTITIONS:
        part = activation["partitions"][partition]
        for slot in part["slots"]:
            stages["B"].add(binding[str(slot["focal_object"]["focal_object_id"])])
        for h in part["hypotheses"]:
            nodes = hnodes(h, binding)
            hmap[h["hypothesis_id"]] = h
            nmap[h["hypothesis_id"]] = nodes
            stages["C"].update(nodes)
            n_hyp += 1
        n_rel += len(part["relations"])
        for comp in part["competition_sets"]:
            n_set += 1
            for hid in comp["member_hypothesis_ids"]:
                stages["D"].update(nmap[hid])
        winner = part["resolved_hypothesis_id"]
        stages["E"].update(nmap[winner])
        n_res += int(part["resolved_hypothesis"] is not None)
        candidates = sorted((h["ordered_trace_steps"][0]["timestamp_or_interval"], h["canonical_hypothesis_hash"], h["hypothesis_id"])
                            for h in part["hypotheses"])
        check(f"WINNER_{partition}", candidates[0][2] == winner, [candidates[0][2], winner])
        stages["F"].update(mb2_v["partitions"][partition]["selected_subgraph"]["nodes"])
    stages["G"] = stages["F"] & gt
    counts = {key: len(stages[key] & gt) for key in "ABCDEFG"}
    sizes = {key: len(stages[key]) for key in "ABCDEFG"}
    check("OBJECT_COUNTS", (n_hyp, n_rel, n_set, n_res) == (12, 13, 4, 4), [n_hyp, n_rel, n_set, n_res])
    stored = load(out / "full_architecture_stage_funnel_counts.json")
    check("FUNNEL_COUNTS", stored["counts"] == counts, counts)
    check("SURFACE_SIZES", stored["stage_surface_sizes"] == sizes, sizes)
    check("GT_72", stored["n_gt_nodes_classified"] == len(gt) == 72, len(gt))
    check("EXPECTED_ZERO_CHAIN", counts == {"A": 68, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "G": 0}, counts)

    fate = jsonl(out / "gt_node_full_architecture_earliest_fate_table.jsonl")
    check("FATE_ROWS_72", len(fate) == 72 and len({x["canonical_entity_uuid"] for x in fate}) == 72, len(fate))
    for row in fate:
        uuid = row["canonical_entity_uuid"]
        flags = {key: uuid in stages[key] for key in "ABCDEFG"}
        earliest = next((key for key in "ABCDEFG" if not flags[key]), "SURVIVES_G")
        if row["stage_membership"] != flags or row["earliest_full_arch_fate"] != earliest:
            check("FATE_REPLAY", False, uuid)
            break
    else:
        check("FATE_REPLAY", True, 72)

    reach = {x["canonical_entity_uuid"] for x in source_fate if x["earliest_fate"] == "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE"}
    reach_report = load(out / "reachable_gt8_reentry_report.json")
    check("REACHABLE_GT8", len(reach) == 8 and reach_report["n_vd1_reachable_gt"] == 8, len(reach))
    check("GT8_NEVER_REENTER", not (reach & stages["C"]) and reach_report["n_entered_hypothesis"] == 0 and
          reach_report["n_in_final_projection"] == 0, sorted(reach & stages["C"]))

    final = load(out / "final_projection_gt_overlap_report.json")
    check("FINAL_RECONCILED", set(final["predicted_nodes"]) == stages["F"] and final["true_positive"] == 0 and
          final["mb2_arm_v_output_sha256"] == sha(repo / MB2 / "arm_v_output.json"), final["true_positive"])
    loss = load(out / "first_irreversible_loss_stage_report.json")
    check("LOSS_STAGE_B", loss["first_irreversible_loss_stage"] == "B" and loss["dominant_volume_loss_stage"] == "B",
          [loss["first_irreversible_loss_stage"], loss["dominant_volume_loss_stage"]])

    changed = []
    for partition in PARTITIONS:
        dd = dd_v["partitions"][partition]["selected_subgraph"]
        full = mb2_v["partitions"][partition]["selected_subgraph"]
        if (set(dd["nodes"]) != set(full["nodes"]) or
                {x["event_uuid"] for x in dd["edges"]} != {x["event_uuid"] for x in full["edges"]}):
            changed.append(partition)
    delta = load(out / "dd_vs_full_output_delta_report.json")
    check("DD_FULL_DELTA", delta["changed_partitions"] == changed == ["graph_6", "graph_12", "graph_13"], changed)
    check("NO_GT_GAIN", delta["any_changed_partition_increased_gt_overlap"] is False, False)

    gate_path = out / "vesta_pids_vd2_gate_decision.json"
    if gate_path.exists():
        gate = load(gate_path)
        check("GATE_SUCCESS_A", gate["success_criterion"] == "SUCCESS-A" and
              gate["vesta_pids_vd2_gate"] == "PASS_FULL_VESTA_ZERO_HIT_HYPOTHESIS_COMPETITION_RESOLUTION_ATTRIBUTED",
              gate["vesta_pids_vd2_gate"])
        check("NO_RETUNE", gate["algorithm_changed"] is False and gate["mb2_rerun_for_tuning"] is False and
              gate["poi_radius_expanded_to_chase_gt"] is False, False)
        check("CLAIM_CEILING", gate["superiority_authorized"] is False and gate["fix_authorized_by_this_result"] is False,
              [gate["superiority_authorized"], gate["fix_authorized_by_this_result"]])

    mismatch = sum(x["status"] != "MATCH" for x in checks)
    return {"work_order": WORK_ORDER, "n_checks": len(checks), "n_match": len(checks) - mismatch,
            "n_mismatch": mismatch, "generator_module_imported": False, "diagnostic_module_imported": False,
            "third_replay": True, "checks": checks, "status": "MATCH" if mismatch == 0 else "MISMATCH"}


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
