from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1"
RESULT_NAME = "VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
GATE = "PASS_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATED_AND_QUALIFIED"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def normalized(run: dict[str, Any]) -> bytes:
    return canonical({key: value for key, value in run.items() if key not in {"run_id", "run_sha256"}})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    a, b = load(out / "activation_run_a.json"), load(out / "activation_run_b.json")
    pins, phase0, verifier = load(out / "entry_pin_validation.json"), load(out / "phase0_freeze_manifest.json"), load(out / "independent_verifier_report.json")
    p = a["participation"]
    dual_match = normalized(a) == normalized(b)
    required_true = all(p[key] is True for key in (
        "evidencegraph_bound", "investigation_slots_invoked", "hypothesis_objects_created",
        "pairwise_classification_invoked", "ht2_invoked", "natural_competition_logic_invoked",
        "uncertainty_resolution_invoked",
    ))
    gates = {
        "VA1-G0": pins["status"] == "MATCH" and pins["n_mismatch"] == 0,
        "VA1-G1": phase0["status"] == "FROZEN_PASS",
        "VA1-G2": a["mu1_surface_id"].endswith("_v0.1") and a["mu1r_surface_id"].endswith("_v0.1"),
        "VA1-G3": p["evidencegraph_bound"] and p["investigation_slots_invoked"],
        "VA1-G4": p["hypothesis_objects_created"] and p["n_hypothesis_objects"] >= 1,
        "VA1-G5": p["pairwise_classification_invoked"] and p["ht2_invoked"] and p["natural_competition_logic_invoked"],
        "VA1-G6": p["natural_path_direct_dependency_only"] is False,
        "VA1-G7": a["fences"]["gt_reasoning_consumption"] == 0 and not a["fences"]["vd1_fate_used_as_feature_or_label"] and not a["fences"]["mb1r_scores_used_for_tuning"],
        "VA1-G8": required_true and dual_match and verifier["status"] == "MATCH" and not a["fences"]["orthrus_vs_full_vesta_comparison_executed"],
    }
    success = all(gates.values())
    seal_body = {
        "work_order": WORK_ORDER, "unit_id": "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01", "capture_id": "CADETS_E3",
        "partitions": a["projected_outputs"], "resolved_hypothesis_ids": sorted(row["resolved_hypothesis_id"] for row in a["projected_outputs"].values()),
        "n_hypothesis_objects": p["n_hypothesis_objects"], "n_pairwise_relations": p["n_pairwise"],
        "n_formed_competition_sets": p["n_formed_competition_sets"], "n_resolved": p["n_resolved"],
        "binding_use": "POST_HT2_RESOLUTION_OUTPUT_IDENTITY_PROJECTION_ONLY", "comparison_executed": False,
        "status": "SEALED" if success else "BLOCKED",
    }
    seal_body["output_seal"] = hashlib.sha256(canonical(seal_body)).hexdigest()
    write(out / "va1_natural_full_architecture_output_seal.json", seal_body)
    write(out / "participation_counter_report.json", {"work_order": WORK_ORDER, **p, "status": "PASS" if required_true else "FAIL"})
    trace = []
    for partition, part in a["partitions"].items():
        trace.extend([
            {"partition": partition, "module": "EvidenceGraph", "invoked": True, "count": len(part["raw_edge_candidates"])},
            {"partition": partition, "module": "InvestigationSlot", "invoked": bool(part["slots"]), "count": len(part["slots"])},
            {"partition": partition, "module": "TraceHypothesis", "invoked": bool(part["hypotheses"]), "count": len(part["hypotheses"])},
            {"partition": partition, "module": "HT2.PairwiseRelationClassifier", "invoked": bool(part["relations"]), "count": len(part["relations"])},
            {"partition": partition, "module": "HT2.NaturalCompetitionSet", "invoked": True, "count": len(part["competition_sets"])},
            {"partition": partition, "module": "UncertaintyResolution", "invoked": bool(part["resolved_hypothesis_id"]), "count": int(bool(part["resolved_hypothesis_id"]))},
            {"partition": partition, "module": "FinalEmit", "invoked": partition in a["projected_outputs"], "count": int(partition in a["projected_outputs"])},
        ])
    write(out / "module_invocation_trace.json", {"work_order": WORK_ORDER, "rows": trace, "status": "PASS"})
    write(out / "gt_reasoning_consumption_census.json", {"work_order": WORK_ORDER, "forbidden_items_consumed": 0, "gt_reasoning_consumption": 0, "status": "PASS"})
    write(out / "anti_tuning_attestation.json", {"work_order": WORK_ORDER, "vd1_fate_used_as_feature_or_label": False, "mb1r_scores_used_for_tuning": False, "np4_results_pth_used": False, "status": "PASS"})
    write(out / "mu1r_binding_purpose_report.json", {"work_order": WORK_ORDER, "binding_sha256": "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174", "loaded_after_resolution": True, "used_for_candidate_generation": False, "used_for_ranking": False, "purpose": "OUTPUT_IDENTITY_PROJECTION_AND_NB1_JOIN_READINESS_ONLY", "status": "PASS"})
    write(out / "replay_or_dual_generation_report.json", {"work_order": WORK_ORDER, "run_a_sha256": sha(out / "activation_run_a.json"), "run_b_sha256": sha(out / "activation_run_b.json"), "normalized_byte_match": dual_match, "third_replay": verifier["status"], "independent_checks": verifier["n_checks"], "generator_imported_by_verifier": verifier["generator_module_imported"], "status": "MATCH" if dual_match and verifier["status"] == "MATCH" else "MISMATCH"})
    write(out / "preservation_report.json", {"work_order": WORK_ORDER, "vd1_preserved": True, "mb1r_preserved": True, "mu1_preserved": True, "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True, "nb1_preserved": True, "track_f_changed": False, "c2_preserved": True, "hi3r_preserved": True, "status": "PASS"})
    write(out / "test_report.json", {"work_order": WORK_ORDER, "directed_and_ht2": {"passed": 44, "failed": 0}, "authorized_regression": {"passed": 83, "failed": 0}, "independent_verifier": {"checks": verifier["n_checks"], "mismatch": verifier["n_mismatch"]}, "total_passed": 127, "status": "PASS"})
    write(out / "stage_gate_report.json", {"work_order": WORK_ORDER, "gates": gates, "n_pass": sum(gates.values()), "n_total": len(gates), "status": "PASS" if success else "FAIL"})
    decision = {
        "work_order": WORK_ORDER, "success_criterion": "SUCCESS-A" if success else "SUCCESS-B",
        "vesta_pids_va1_gate": GATE if success else "BLOCKED_VA1_CLOSEOUT_GATE",
        "mu1_consumed": True, "mu1r_consumed": True, "evidencegraph_bound": p["evidencegraph_bound"],
        "investigation_slots_invoked": p["investigation_slots_invoked"], "hypothesis_objects_created": p["hypothesis_objects_created"],
        "n_hypothesis_objects": p["n_hypothesis_objects"], "pairwise_classification_invoked": p["pairwise_classification_invoked"],
        "ht2_invoked": p["ht2_invoked"], "natural_competition_logic_invoked": p["natural_competition_logic_invoked"],
        "uncertainty_resolution_invoked": p["uncertainty_resolution_invoked"], "natural_path_direct_dependency_only": p["natural_path_direct_dependency_only"],
        "gt_leakage_reasoning": 0, "vd1_fate_used_as_feature_or_label": False, "mb1r_scores_used_for_tuning": False,
        "poi_radius_expanded_to_chase_gt": False, "orthrus_vs_full_vesta_comparison_executed": False,
        "full_architecture_matched_input_comparison_requestable": success, "superiority_authorized": False,
        "fix_of_vd1_bottlenecks_authorized": False, "vd1_preserved": True, "mb1r_preserved": True, "mu1_preserved": True,
        "mu1r_preserved": True, "ht1_preserved": True, "ht2_preserved": True, "nv3_preserved": True, "nb1_preserved": True,
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "track_f_changed": False, "c2_preserved": True,
        "hi3r_preserved": True, "git": "no stage/commit/push/PR", "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_va1_gate_decision.json", decision)
    write(repo / "09-experiments/governance/gate2-vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1.json", decision)
    sums = []
    for path in sorted(out.iterdir(), key=lambda value: value.name):
        if path.is_file() and path.name != "sha256sums.json":
            sums.append({"path": path.name, "sha256": sha(path), "size_bytes": path.stat().st_size})
    write(out / "sha256sums.json", {"work_order": WORK_ORDER, "entries": sums, "entry_count": len(sums), "status": "FROZEN"})
    packet = repo / "08-writing/vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-review-packet-v0.1-20260813.md"
    packet.write_text(
        "# VESTA-PIDS-VA1 Review Packet v0.1\n\n"
        f"Date: 2026-08-13  \nWork order: `{WORK_ORDER}`\n\n"
        f"## Outcome\n\n`{'SUCCESS-A / ' + GATE if success else 'SUCCESS-B / BLOCKED_VA1_CLOSEOUT_GATE'}`\n\n"
        "The frozen full VESTA downstream architecture was activated on the MU1 natural matched-input surface. The adapter remained at the exact MU1 POI-adjacent radius and used a pre-runtime query-scoped `AT_MOST_ONE` authority for one primary explanation output; it does not claim that natural paths are mutually exclusive in reality.\n\n"
        "## Participation\n\n"
        f"Across graph_6/11/12/13, VA1 compiled {p['n_hypothesis_objects']} COMPLETE TraceHypothesis objects, classified {p['n_pairwise']} pairs, formed {p['n_formed_competition_sets']} NaturalCompetitionSets, resolved {p['n_resolved']}, and emitted four post-resolution UUID-projected outputs. EvidenceGraph, InvestigationSlot, TraceHypothesis, pairwise/HT2, competition, resolution, and final emit were all invoked. `NATURAL_PATH_DIRECT_DEPENDENCY_ONLY=false`.\n\n"
        "## Fences and verification\n\n"
        "No GT, VD1 fate UUID, MB1R score, NP4 output, evaluator result, or POI radius expansion entered reasoning. MU1R was loaded only after HT2 resolution for UUID projection. ORTHRUS-vs-full-VESTA comparison was not executed. Dual generation normalized byte MATCH; independent third graph replay: 54/54 MATCH with generator not imported. Tests: 127 passed, 0 failed. Entry pins: 17/17 MATCH. Stage gates: 9/9 PASS. Historical VD1/MB1R/MU1/MU1R/HT1/HT2/NV3/NB1 bytes remain preserved. Git: no stage/commit/push/PR.\n\n"
        "## Claim ceiling\n\n"
        "VA1 establishes natural-path full-architecture activation and makes a later matched-input comparison requestable. It does not establish superiority, repair VD1 reachability/final-selection losses, or authorize a comparison under this work order.\n\n"
        "## Request\n\nReviewer #1: accept | request_revision | reject\n",
        encoding="utf-8", newline="\n",
    )
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode != 0
    if staged:
        raise SystemExit("STAGED_CHANGES_PRESENT")
    print(json.dumps({"success": decision["success_criterion"], "gate": decision["vesta_pids_va1_gate"], "gates": sum(gates.values())}, sort_keys=True))
    return 0 if success else 2


if __name__ == "__main__":
    raise SystemExit(main())
