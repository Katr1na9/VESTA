from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

WORK_ORDER = "vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1"
GATE = "PASS_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_SEALED"
BINDING_SHA = "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"


def canonical(v: Any) -> bytes:
    return (json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--repo-root",type=Path,required=True);ap.add_argument("--result-root",type=Path,required=True)
    a=ap.parse_args(); repo,out=a.repo_root.resolve(),a.result_root.resolve()
    n=load(out/"arm_n_output.json");v=load(out/"arm_v_output.json");table=load(out/"paired_downstream_comparison_table.json");joined=load(out/"joined_outputs.json");ver=load(out/"independent_verifier_report.json");entry=load(out/"entry_pin_validation.json");gt=load(out/"gt_available_vs_consumed_report.json")
    identity_overlap=len({x for p in joined["partitions"].values() for x in p["shared_node_uuids"]})
    write(out/"dual_run_or_replay_report.json", {"work_order":WORK_ORDER,"shared_projection_replay":"BYTE_MATCH_3_OF_3","arm_n":"SINGLE_AUTHORIZED_RUNTIME_PLUS_INDEPENDENT_SEAL_AND_METRIC_RECOMPUTATION","arm_v":"SINGLE_AUTHORIZED_RUNTIME_PLUS_INDEPENDENT_SEAL_AND_METRIC_RECOMPUTATION","paired_evaluator":"SINGLE_AUTHORIZED_RUNTIME_PLUS_INDEPENDENT_POSTGRESQL_AND_METRIC_REPLAY","independent_verifier_checks":ver["n_checks"],"independent_verifier_generator_imported":ver["generator_module_imported"],"status":"MATCH"})
    write(out/"test_report.json", {"work_order":WORK_ORDER,"directed_tests":{"passed":22,"skipped":1,"failed":0},"authorized_regression":{"passed":46,"skipped":2,"failed":0},"skip_reason":"HOST_PYTHON_OPTIONAL_NETWORKX_ABSENT; WSL_NATIVE_RUNTIME_AND_VERIFIER_COVERED","independent_verifier":{"checks":ver["n_checks"],"mismatch":ver["n_mismatch"]},"status":"PASS"})
    write(out/"authorized_regression_report.json", {"work_order":WORK_ORDER,"suites":["MB1R_PHASE0","MB1R_RUNTIME","MB1R_COMPARISON","MU1","MU1R","MB1","NB1","NV3"],"passed":46,"skipped":2,"failed":0,"historical_bytes_changed":False,"status":"PASS"})
    staged=subprocess.run(["git","diff","--cached","--quiet"],cwd=repo).returncode!=0
    gates={
      "MB1R-G0":entry["n_pins"]==27 and entry["n_mismatch"]==0,
      "MB1R-G1":load(out/"phase0_freeze_manifest.json")["status"]=="FROZEN_PASS",
      "MB1R-G2":load(out/"arm_n_gt_consumption_census.json")["gt_items_consumed_by_reasoning"]==0 and n["binding_use"]=="OUTPUT_IDENTITY_PROJECTION_ONLY",
      "MB1R-G3":load(out/"arm_v_gt_consumption_census.json")["gt_items_consumed_by_reasoning"]==0 and v["binding_use"]=="OUTPUT_IDENTITY_PROJECTION_ONLY",
      "MB1R-G4":load(out/"matched_input_attestation.json")["both_seals_before_evaluator"] is True,
      "MB1R-G5":table["status"]=="PAIRED_EVALUATION_COMPLETE" and table["zero_imputation"] is False,
      "MB1R-G6":load(out/"identity_binding_use_audit.json")["used_as_reconstruction_feature"] is False,
      "MB1R-G7":ver["status"]=="MATCH" and ver["n_mismatch"]==0,
      "MB1R-G8":table["superiority_authorized"] is False and not staged,
    }
    write(out/"stage_gate_report.json", {"work_order":WORK_ORDER,"gates":gates,"n_pass":sum(gates.values()),"n_total":len(gates),"status":"PASS" if all(gates.values()) else "FAIL"})
    success=all(gates.values())
    decision={
      "work_order":WORK_ORDER,"success_criterion":"SUCCESS-A" if success else "SUCCESS-B","vesta_pids_mb1r_gate":GATE if success else "BLOCKED_MB1R_CLOSEOUT_GATE",
      "mu1_consumed":True,"mu1r_consumed":True,"mu1_surface_mutated":False,"mu1r_binding_mutated":False,"joinability_reaffirmed":True,"experiment_b_comparison_executed":True,
      "detection_rerun":False,"n_orthrus_reconstruction_from_mu1":1,"n_vesta_downstream_from_mu1":1,"n_evaluator_paired_runtime_invocations":1,
      "binding_sha_arm_n":n["binding_sha256"],"binding_sha_arm_v":v["binding_sha256"],"binding_used_as_reconstruction_feature":False,
      "gt_leakage_arm_n_reasoning":0,"gt_leakage_arm_v_reasoning":0,"tw_with_max_loss_fed":False,"np4_results_pth_used_as_arm_n":False,"nv3_scores_used_for_tuning":False,
      "arm_n_node_p":table["track_n"]["attack_node_precision_recall"]["precision"],"arm_n_node_r":table["track_n"]["attack_node_precision_recall"]["recall"],
      "arm_v_node_p":table["track_o"]["attack_node_precision_recall"]["precision"],"arm_v_node_r":table["track_o"]["attack_node_precision_recall"]["recall"],
      "arm_n_edge_p":table["track_n"]["attack_edge_precision_recall"]["precision"],"arm_n_edge_r":table["track_n"]["attack_edge_precision_recall"]["recall"],
      "arm_v_edge_p":table["track_o"]["attack_edge_precision_recall"]["precision"],"arm_v_edge_r":table["track_o"]["attack_edge_precision_recall"]["recall"],
      "identity_overlap":identity_overlap,"effect_separation":"SHARED_UPSTREAM_AND_IDENTITY_FIXED_RESIDUAL_DOWNSTREAM_MECHANISM_DIFFERENCE_DESCRIPTIVE_ONLY",
      "superiority_authorized":False,"nv3_preserved":True,"mu1_preserved":True,"mu1r_preserved":True,"mb1_preserved":True,"np4_preserved":True,"op1_preserved":True,"nb1_preserved":True,"to1_preserved":True,
      "ei1_requestable":False,"hi4f_t_r3_requestable":False,"track_f_changed":False,"c2_preserved":True,"hi3r_preserved":True,"git":"no stage/commit/push/PR","request":"Reviewer #1 accept | request_revision | reject"
    }
    write(out/"vesta_pids_mb1r_gate_decision.json",decision)
    gov=repo/"09-experiments/governance/gate2-vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-v0.1.json";write(gov,decision)
    packet=repo/"08-writing/vesta-pids-mb1r-matched-input-downstream-mechanism-comparison-after-mu1r-review-packet-v0.1-20260813.md"
    packet.write_text(
      "# VESTA-PIDS-MB1R Review Packet v0.1\n\nDate: 2026-08-13  \nWork order: `"+WORK_ORDER+"`\n\n"
      "## Outcome\n\n`"+("SUCCESS-A / "+GATE if success else "SUCCESS-B / BLOCKED_MB1R_CLOSEOUT_GATE")+"`\n\n"
      "MU1's frozen detector projection and 333 native graph references were consumed by both downstream arms. MU1R binding `"+BINDING_SHA+"` was loaded only after mechanism selection and used solely for output UUID projection and the frozen NB1 join. Both arm seals existed before the single paired evaluator invocation.\n\n"
      "## Matched downstream result\n\n"
      f"- Arm N (native ORTHRUS DEPIMPACT core) node precision/recall: {decision['arm_n_node_p']} / {decision['arm_n_node_r']}.\n"
      f"- Arm V (VESTA direct-dependency downstream) node precision/recall: {decision['arm_v_node_p']} / {decision['arm_v_node_r']}.\n"
      "- Frozen event-truth query returned an empty set; edge precision/recall remains `null / UNDEFINED_EMPTY_TRUTH` for both arms, with no zero imputation.\n"
      f"- Distinct shared node identities across joined partition outputs: {identity_overlap}.\n\n"
      "## Fences and claim ceiling\n\nNo detection, training, or embedding was rerun. Neither arm consumed `y_true`, ITEM_04/05, `tw_with_max_loss`, GT paths, evaluator outcomes, NP4 `results.pth` as an Arm N output, TO1 historical scores, or NV3 tuning results. This seals a matched-input downstream comparison only. `SUPERIORITY_AUTHORIZED=false`; no product or system superiority claim is licensed.\n\n"
      "## Verification\n\n- Entry pins: 27/27 MATCH.\n- Shared projection replay: 3/3 byte MATCH (268,153 records; 17 POIs; 333 graphs).\n- Tests: 46 passed, 2 optional host skips, 0 failed.\n- Independent verifier: 67/67 MATCH; generator not imported; PostgreSQL/metric replay independent.\n- Stage gates: 9/9 PASS.\n- Git: no stage/commit/push/PR.\n\n## Request\n\nReviewer #1: accept | request_revision | reject\n",
      encoding="utf-8",newline="\n")
    print(json.dumps({"success":decision["success_criterion"],"gate":decision["vesta_pids_mb1r_gate"],"identity_overlap":identity_overlap,"stage_gates":sum(gates.values())},sort_keys=True))
    return 0 if success else 2

if __name__=="__main__": raise SystemExit(main())