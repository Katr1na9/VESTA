#!/usr/bin/env python3
"""Materialize honest NOT_REACHED artifacts for the blocked HI3R path."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1"


def put(name: str, value: Any) -> None:
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                            encoding="utf-8", newline="\n")


def main() -> int:
    blocker = "BLOCKED_SEMANTIC_PATCH_REQUIRED"
    not_reached = "NOT_REACHED_DUE_TO_BLOCKER"
    put("native_replay_comparison.json", {"schema_version":"vesta.pids.hi3r.native-replay.v0.1","status":"NOT_EXECUTED",
        "run_1_present":False,"run_2_present":False,"selected_identity_comparison":"NOT_EXECUTED","blocker":blocker})
    put("shared_output_replay_comparison.json", {"schema_version":"vesta.pids.hi3r.shared-replay.v0.1","status":"NOT_EXECUTED","blocker":blocker})
    put("hi2_real_path_adapter_report.json", {"schema_version":"vesta.pids.hi3r.hi2-real-path.v0.1","status":not_reached,
        "sealed_HI2_adapter_modified":False,"real_native_artifact_input_present":False,"blocker":blocker})
    put("hi2_real_path_accounting_summary.json", {"schema_version":"vesta.pids.hi3r.hi2-accounting.v0.1","status":not_reached,
        "NATIVE_INPUTS_ACCOUNTED_PCT":None,"NATIVE_OUTPUTS_ACCOUNTED_PCT":None,"HIDDEN_FIELD_DROPS":None,
        "SILENT_DEFAULTS":None,"GROUND_TRUTH_LEAKAGE":None,"blocker":blocker})
    put("hidden_drop_census.json", {"schema_version":"vesta.pids.hi3r.hidden-drops.v0.1","status":not_reached,
        "hidden_field_drops":None,"no_zero_imputation":True})
    put("silent_default_census.json", {"schema_version":"vesta.pids.hi3r.silent-defaults.v0.1","status":not_reached,
        "silent_defaults":None,"no_zero_imputation":True})
    put("identifier_lineage_recompute_report.json", {"schema_version":"vesta.pids.hi3r.identifier-lineage.v0.1","status":not_reached,
        "IDENTIFIER_LINEAGE_RECOMPUTABLE":None})
    put("cost_counter_determinism_report.json", {"schema_version":"vesta.pids.hi3r.cost-determinism.v0.1","status":not_reached,
        "COST_COUNTERS_DETERMINISTIC":None})
    put("object_separation_obedience_report.json", {"schema_version":"vesta.pids.hi3r.object-separation.v0.1","status":"PASS_NOT_INSTANTIATED",
        "native_shared_evaluator_objects_conflated":False,"native_artifacts_created":False})

    put("ground_truth_access_chronology.json", {"schema_version":"vesta.pids.hi3r.gt-chronology.v0.1","status":"PASS_NO_SEMANTIC_ACCESS",
        "GROUND_TRUTH_READ_BEFORE_NATIVE_OUTPUT_SEAL":False,"GROUND_TRUTH_READ_BEFORE_SHARED_OUTPUT_SEAL":False,
        "GROUND_TRUTH_EVALUATOR_ONLY_READ_PERFORMED":False,"native_output_seal_time":None,"shared_output_seal_time":None,
        "evaluator_start_time":None,"reason":"S1-S8 not reached"})
    put("ground_truth_process_isolation_report.json", {"schema_version":"vesta.pids.hi3r.gt-process-isolation.v0.1","status":"PASS_NO_EVALUATOR_STARTED",
        "reconstruction_process_started":False,"adapter_process_started":False,"evaluator_process_started":False})
    put("ground_truth_backflow_report.json", {"schema_version":"vesta.pids.hi3r.gt-backflow.v0.1","status":"PASS",
        "GROUND_TRUTH_BACKFLOW_EVENTS":0,"RUN_2_started":False})
    put("ground_truth_leakage_report.json", {"schema_version":"vesta.pids.hi3r.gt-leakage.v0.1","status":"PASS",
        "GROUND_TRUTH_ON_RECONSTRUCTION_SURFACE":False,"GROUND_TRUTH_ON_HI2_POLICY_SURFACE":False,
        "semantic_read_performed":False,"leakage_findings":0})
    put("fairness_visibility_obedience_report.json", {"schema_version":"vesta.pids.hi3r.fairness-visibility.v0.1","status":"PASS_NOT_EXECUTED",
        "run_inputs_differed":False,"GT_visible_to_native_or_shared_surface":False})

    for run in [1, 2]:
        put(f"native_baseline_metrics_run_{run}.json", {"schema_version":"vesta.pids.hi3r.native-metrics.v0.1",
            "run_id":f"RUN-{run}","status":not_reached,"metrics":{},"synthesized_metrics":0,"blocker":blocker})
    metric_names = ["seed_count","native_selected_node_count","native_selected_edge_count","shared_selected_node_count",
                    "shared_selected_edge_count","runtime_by_stage","total_runtime","peak_memory","events_read","edges_traversed",
                    "attack_node_precision","attack_node_recall","attack_edge_precision","attack_edge_recall","attack_stage_coverage",
                    "entry_point_recovery","impact_recovery","output_graph_size","reduction_ratio","official_orthrus_qoa"]
    put("native_baseline_metric_availability_census.json", {"schema_version":"vesta.pids.hi3r.metric-availability.v0.1",
        "status":not_reached,"available":[],"explicitly_unavailable":[{"metric":m,"reason":blocker} for m in metric_names],
        "N_AVAILABLE_BASELINE_METRICS":0,"N_EXPLICITLY_UNAVAILABLE_METRICS":len(metric_names),"synthesized_metrics":0})
    put("native_baseline_metrics_replay_comparison.json", {"schema_version":"vesta.pids.hi3r.metrics-replay.v0.1","status":"NOT_EXECUTED",
        "best_run_selection":False,"averaging":False,"blocker":blocker})
    put("paper_expectation_comparison.json", {"schema_version":"vesta.pids.hi3r.paper-expectation.v0.1","status":not_reached,
        "descriptive_only":True,"paper_number_equality_gate":False,"superiority_language":False})

    unavailable = [
        "run_1/native_stage_manifest.json","run_1/native_detector_artifact_manifest.json","run_1/native_anomaly_score_manifest.json",
        "run_1/native_seed_poi_manifest.json","run_1/native_reconstruction_output_manifest.json",
        "run_1/native_reconstruction_identity_census.json","run_1/native_reconstruction_status.json",
        "run_1/native_reconstruction_output/","run_1/hi2_real_path_input_accounting.json",
        "run_1/hi2_real_path_output_accounting.json","run_1/shared_reconstruction_output.json",
        "run_1/shared_output_manifest.json","run_1/native_baseline_metrics.json",
        "run_2/native_stage_manifest.json","run_2/native_detector_artifact_manifest.json","run_2/native_anomaly_score_manifest.json",
        "run_2/native_seed_poi_manifest.json","run_2/native_reconstruction_output_manifest.json",
        "run_2/native_reconstruction_identity_census.json","run_2/native_reconstruction_status.json",
        "run_2/native_reconstruction_output/","run_2/hi2_real_path_input_accounting.json",
        "run_2/hi2_real_path_output_accounting.json","run_2/shared_reconstruction_output.json",
        "run_2/shared_output_manifest.json","run_2/native_baseline_metrics.json",
        "native_run_1_manifest.json","native_run_2_manifest.json"
    ]
    present = sorted(p.name for p in OUT.iterdir() if p.is_file())
    put("artifact_availability_census.json", {"schema_version":"vesta.pids.hi3r.artifact-availability.v0.1",
        "gate":blocker,"rows":[*[{"path":p,"status":"PRESENT"} for p in present],
        *[{"path":p,"status":not_reached} for p in unavailable]],
        "native_run_roots_created":False,"fabricated_native_outputs":0})
    print(json.dumps({"status":"SEALED_BLOCKER_ARTIFACTS","not_reached":len(unavailable)},separators=(",",":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
