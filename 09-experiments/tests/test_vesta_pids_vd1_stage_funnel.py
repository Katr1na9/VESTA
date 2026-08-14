from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1"
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_vd1_diagnosis.py"


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_phase0_freezes_a_to_f_before_gt_overlay() -> None:
    phase0 = load("phase0_freeze_manifest.json")
    plan = load("outcome_blind_stage_plan.json")
    assert phase0["status"] == "FROZEN_PASS"
    assert plan["frozen_before_gt_uuid_overlay"] is True
    assert [row["stage_id"] for row in plan["stages"]] == list("ABCDEF")


def test_natural_replay_reconciles_without_gt() -> None:
    natural = load("natural_stage_ledger_pre_gt.json")
    replay = load("arm_v_replay_reconciliation.json")
    assert natural["gt_read"] is False
    assert replay["replay_output_byte_equal"] is True
    assert replay["mb1r_comparison_reruns"] == 0
    assert replay["arm_v_retune_edits"] == 0


def test_funnel_counts_and_truth_survival() -> None:
    funnel = load("stage_funnel_counts.json")
    assert [funnel[key] for key in "ABCDEF"] == [268153, 34, 141, 0, 6, 0]
    assert [funnel["gt_survival"][key] for key in "ABCE"] == [68, 8, 8, 0]


def test_all_72_gt_nodes_have_exactly_one_fate() -> None:
    rows = [json.loads(line) for line in (OUT / "gt_node_earliest_loss_table.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len({row["canonical_entity_uuid"] for row in rows}) == 72
    counts = {}
    for row in rows:
        counts[row["earliest_fate"]] = counts.get(row["earliest_fate"], 0) + 1
    assert counts == {"NEVER_IN_MU1_BOUND_GRAPH": 4,
                      "IN_GRAPH_BUT_NOT_REACHABLE_FROM_POI": 60,
                      "REACHABLE_BUT_DROPPED_BY_DIRECT_DEPENDENCY_RULE": 8}


def test_first_irreversible_loss_is_final_direct_dependency_selection() -> None:
    report = load("first_irreversible_loss_stage_report.json")
    assert report["first_irreversible_loss_stage"] == "E_DIRECT_DEPENDENCY_FINAL_SELECTION"
    assert report["unique"] is True
    assert report["stage_d_disposition"] == "ABSENT_FROM_NATURAL_PATH_NOT_A_FILTER_STAGE"


def test_architecture_participation_is_direct_only() -> None:
    report = load("architecture_participation_report.json")
    assert report["evidencegraph_binding_used"] is True
    assert report["natural_path_is_direct_dependency_only"] is True
    assert report["hypothesis_objects_created"] is False
    assert report["pairwise_competition_invoked"] is False
    assert report["ht2_relation_classifier_invoked"] is False


def test_all_six_distinct_emitted_nodes_are_false_positives() -> None:
    rows = [json.loads(line) for line in (OUT / "emitted_node_disposition.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len({row["canonical_entity_uuid"] for row in rows}) == 6
    assert all(row["disposition"] == "SELECTED_AND_EMITTED_BUT_NOT_IN_GT" for row in rows)


def test_overlay_is_post_seal_and_cannot_control_selection() -> None:
    fence = load("diagnostic_gt_overlay_fence.json")
    overlay = load("diagnostic_gt_overlay_report.json")
    assert fence["may_control_selection"] is False
    assert overlay["overlay_after_reconciled_natural_replay"] is True
    assert overlay["gt_read_by_mechanism"] is False
    assert overlay["gt_read_by_selection"] is False


def test_independent_verifier_does_not_import_generator() -> None:
    report = load("independent_verifier_report.json")
    assert report["generator_module_imported"] is False
    assert report["diagnostic_generator_imported"] is False
    assert report["status"] == "MATCH"
    assert report["n_mismatch"] == 0


def test_diagnosis_module_import_has_no_side_effects() -> None:
    before = {path.name: path.stat().st_mtime_ns for path in OUT.iterdir() if path.is_file()}
    spec = importlib.util.spec_from_file_location("vd1_diagnosis_import_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    after = {path.name: path.stat().st_mtime_ns for path in OUT.iterdir() if path.is_file()}
    assert before == after
