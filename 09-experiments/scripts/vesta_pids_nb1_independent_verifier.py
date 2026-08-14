from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-nb1-cadets-e3-natural-common-corpus-protocol-bridge-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, str]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append({"check_id": check_id, "detail": detail, "status": "PASS" if condition else "FAIL"})

    pins = load(out / "entry_pin_validation.json")
    track_n = load(out / "track_n_official_cadets_e3_input_surface.json")
    adapter = load(out / "track_o_cadets_e3_natural_adapter_contract.json")
    binding = load(out / "track_o_cadets_e3_binding_map.json")
    units = load(out / "comparison_unit_registry.json")
    held = load(out / "held_out_protocol.json")
    join = load(out / "output_join_contract.json")
    evaluator = load(out / "common_evaluator_contract.json")
    env = load(out / "track_n_environment_readiness_census.json")
    gt = load(out / "op1_natural_gt_availability_map.json")
    blind = load(out / "outcome_blind_freeze_attestation.json")
    runtime = load(out / "runtime_absence_report.json")
    study = load(out / "study_a_noninterference_report.json")
    nv1 = load(out / "nv1_preservation_report.json")
    replay = load(out / "protocol_replay_report.json")
    fence = load(out / "downstream_authorization_fence.json")
    stages = load(out / "stage_gate_report.json")

    check("NB1-V-01", pins["all_match"] is True and pins["n_mismatch"] == 0,
          "all NV1/OP/HI3A-R1/HI3R/C2/science pins match")
    check("NB1-V-02", track_n["canonical_target_id"] == "CADETS_E3"
          and track_n["system_id"] == "ORTHRUS-NATIVE-FIDELITY"
          and track_n["semantic_patch_applied"] is False
          and track_n["gt_stripping_applied"] is False
          and track_n["native_runtime_executed"] is False,
          "official Track N surface frozen without patch or runtime")
    check("NB1-V-03", adapter["adapter_status"] == "DRY_BIND_VALIDATED"
          and adapter["natural_records_parsed"] == 0
          and adapter["natural_reconstruction_executed"] is False
          and adapter["earlier_or_extra_gt"] == "FORBIDDEN",
          "Track O natural adapter is identity/path dry bind only")
    check("NB1-V-04", binding["n_rows"] == 9 and binding["n_mismatch"] == 0
          and sum(r["role"] == "SHARED_RAW_JSON_CAPTURE" for r in binding["rows"]) == 3,
          "all nine official objects bind and three JSON bundles form shared raw capture")
    unit = units["registered_units"][0]
    check("NB1-V-05", units["n_registered_units"] == 1
          and units["silent_favorable_subset"] is False
          and unit["member_graph_partitions"] == ["graph_6", "graph_11", "graph_12", "graph_13"]
          and unit["semantic_patch_required_for_binding"] is False,
          "whole official test split registered without subset shopping")
    check("NB1-V-06", held["frozen_before_comparative_runtime"] is True
          and held["held_out_outputs_observed"] is False
          and held["held_out_partitions"] == unit["member_graph_partitions"]
          and set(held["development_partitions"]).isdisjoint(held["held_out_partitions"]),
          "held-out protocol frozen outcome-blind and disjoint")
    check("NB1-V-07", join["frozen"] is True and join["imputed_zeros"] is False
          and join["paired_evaluation_requires_both_output_seals"] is True
          and join["join_failure"] == "ABSTAIN_JOIN_FAILURE",
          "output join is fail-closed with no zero imputation")
    check("NB1-V-08", evaluator["frozen"] is True and evaluator["runtime_invocations"] == 0
          and evaluator["evaluation_order"] == "AFTER_BOTH_ARM_OUTPUT_SEALS_ONLY"
          and evaluator["track_n_gt_stripping"] == "FORBIDDEN"
          and evaluator["zero_imputation"] == "FORBIDDEN",
          "common evaluator and budgets frozen but not run")
    check("NB1-V-09", env["TRACK_N_ENVIRONMENT_READY"] is False
          and env["remaining_blocker"] == "TRACK_N_ENVIRONMENT_NOT_READY"
          and env["native_preflight_or_runtime_executed"] is False,
          "Track N environment gap is explicit")
    check("NB1-V-10", gt["op1_item_count"] == 5 and gt["registered_unit_count"] == 1
          and all(r["earlier_track_o_access"] == "FORBIDDEN" for r in gt["rows"])
          and all(r["consumption"] == "NOT_OBSERVED_NO_RUNTIME" for r in gt["rows"]),
          "five OP1 items mapped with availability distinct from consumption")
    check("NB1-V-11", blind["comparative_scores_observed"] is False
          and blind["track_n_runtime_invocations"] == 0
          and blind["track_o_runtime_invocations"] == 0
          and blind["evaluator_runtime_invocations"] == 0,
          "freeze precedes every scientific runtime")
    check("NB1-V-12", runtime["N_TRACK_N_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_EVALUATOR_RUNTIME_INVOCATIONS"] == 0
          and runtime["paired_scores_present"] is False,
          "no N/O/evaluator runtime or fabricated score")
    check("NB1-V-13", study["track_f_changed"] is False and study["c2_preserved"] is True
          and study["contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
          and study["ei1_requestable"] is False and study["hi4f_t_r3_requestable"] is False,
          "Study A remains frozen")
    check("NB1-V-14", nv1["nv1_gate_preserved"] == "BLOCKED_COMPARISON_CORPUS_OR_PROTOCOL_UNDER_SPECIFIED"
          and nv1["nv1_historically_rewritten"] is False,
          "NV1 historical SUCCESS-B is preserved")
    check("NB1-V-15", replay["run1_digest"] == replay["run2_digest"]
          and replay["status"] == "MATCH"
          and replay["track_n_runtime_replays"] == 0 and replay["track_o_runtime_replays"] == 0,
          "static protocol replay is deterministic")
    check("NB1-V-16", fence["n_vs_o_runtime_requestable"] is False
          and fence["reason"] == "TRACK_N_ENVIRONMENT_NOT_READY"
          and fence["n_vs_o_runtime_authorized_by_this_result"] is False
          and fence["superiority_authorized"] is False,
          "environment blocks requestability and NB1 grants no runtime or superiority")
    check("NB1-V-17", stages["n_fail"] == 0 and stages["status"] == "PASS"
          and len(stages["gates"]) == 12,
          "all NB1 stage gates close with explicit environment ceiling")
    gate_path = out / "vesta_pids_nb1_gate_decision.json"
    if gate_path.is_file():
        gate = load(gate_path)
        check("NB1-V-18", gate["SUCCESS_CRITERION"] == "SUCCESS-A"
              and gate["N_COMPARISON_UNITS_REGISTERED"] == 1
              and gate["TRACK_N_ENVIRONMENT_READY"] is False
              and gate["N_VS_O_RUNTIME_REQUESTABLE"] is False
              and gate["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False,
              "SUCCESS-A bridge is separated from runtime readiness and authority")

    return {"work_order": WORK_ORDER, "verifier_independent": True,
            "issuer_module_imported": False, "track_n_runtime_module_imported": False,
            "track_o_runtime_module_imported": False, "evaluator_module_imported": False,
            "checks": checks, "n_checks": len(checks),
            "n_pass": sum(r["status"] == "PASS" for r in checks),
            "n_fail": sum(r["status"] == "FAIL" for r in checks),
            "status": "MATCH" if all(r["status"] == "PASS" for r in checks) else "MISMATCH"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    report = args.report.resolve() if args.report else out / "independent_verifier_report.json"
    result = verify(repo, out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
