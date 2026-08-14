from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne1-track-n-official-cadets-e3-environment-readiness-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify(out: Path) -> dict[str, Any]:
    checks: list[dict[str, str]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append({"check_id": check_id, "detail": detail, "status": "PASS" if condition else "FAIL"})

    pins = load(out / "entry_pin_validation.json")
    target = load(out / "track_n_target_environment_identity.json")
    census = load(out / "required_stack_satisfaction_census.json")
    preflight = load(out / "official_command_preflight_report.json")
    lock = load(out / "native_dependency_lock.json")
    semantic = load(out / "semantic_non_patch_attestation.json")
    binding = load(out / "n_vs_o_requestability_binding.json")
    runtime = load(out / "runtime_absence_report.json")
    history = load(out / "historical_preservation_report.json")
    replay = load(out / "environment_probe_replay_report.json")
    fence = load(out / "downstream_authorization_fence.json")
    stages = load(out / "stage_gate_report.json")

    check("NE1-V-01", pins["all_match"] is True and pins["n_mismatch"] == 0
          and pins["nb1_inventory"]["status"] == "MATCH", "NB1/HI3R/OP1/C2 pins and NB1 inventory match")
    check("NE1-V-02", target["selection_frozen_before_requirement_probes"] is True
          and target["selection_rule"] == "EXISTING_DEFAULT_WSL_ONLY_NO_FALLBACK_OR_ENVIRONMENT_SHOPPING"
          and target["selected_distribution"] is None, "single target frozen before requirement probes")
    check("NE1-V-03", target["wsl_identity"]["distributions"] == []
          and target["status"] == "FROZEN_TARGET_NOT_INSTANTIATED", "no WSL distribution exists on frozen target")
    check("NE1-V-04", census["n_requirements"] == 11 and census["n_pass"] == 0
          and census["n_fail"] == 11 and census["all_hard_requirements_pass"] is False
          and all(r["status"] == "FAIL" for r in census["rows"]), "complete row-level hard-requirement census fails closed")
    check("NE1-V-05", all(r["host_reachable"] for r in census["host_only_asset_observations"])
          and all(r["target_reachable"] is False for r in census["host_only_asset_observations"])
          and census["host_observations_not_accepted_as_target_satisfaction"] is True,
          "host-visible assets are not misreported as target-visible")
    check("NE1-V-06", preflight["official_command_invoked"] is False
          and preflight["full_native_dry_run_started"] is False
          and preflight["track_n_comparison_runtime_invocations"] == 0
          and preflight["out_of_scope_aborts"] == 0, "preflight stopped before ORTHRUS runtime")
    check("NE1-V-07", lock["network_install_performed"] is False and lock["install_commands"] == []
          and lock["undeclared_package_drift"] is False, "dependency lock discloses zero network mutation")
    check("NE1-V-08", semantic["semantic_patch_applied"] is False
          and semantic["gt_stripping_applied"] is False
          and semantic["orthrus_source_tree_sha_unchanged"] is True
          and semantic["hi3r_gate_meaning_rewritten"] is False
          and semantic["nb1_contracts_changed"] is False, "ORTHRUS source and historical semantics preserved")
    check("NE1-V-09", binding["TRACK_N_ENVIRONMENT_READY"] is False
          and binding["N_VS_O_RUNTIME_REQUESTABLE"] is False
          and binding["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False,
          "requestability binding follows environment readiness")
    check("NE1-V-10", runtime["N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0
          and runtime["N_EVALUATOR_RUNTIME_INVOCATIONS"] == 0
          and runtime["comparison_scores_observed"] is False, "no comparison/evaluator runtime or scores")
    check("NE1-V-11", history["hi3r_preserved"] is True and history["nb1_preserved"] is True
          and history["nv1_preserved"] is True and history["track_f_changed"] is False
          and history["c2_preserved"] is True and history["c2_contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS",
          "HI3R/NB1/NV1/C2/Track F histories preserved")
    check("NE1-V-12", replay["byte_equivalent"] is True and replay["status"] == "MATCH"
          and replay["track_n_runtime_replays"] == 0, "environment blocker replays without scientific runtime")
    check("NE1-V-13", fence["n_vs_o_runtime_requestable"] is False
          and fence["n_vs_o_runtime_authorized"] is False
          and fence["superiority_authorized"] is False, "downstream authority remains closed")
    check("NE1-V-14", stages["n_fail"] == 0 and stages["status"] == "PASS"
          and len(stages["gates"]) == 11, "all stage gates close with honest SUCCESS-B")
    gate_path = out / "vesta_pids_ne1_gate_decision.json"
    if gate_path.is_file():
        gate = load(gate_path)
        check("NE1-V-15", gate["SUCCESS_CRITERION"] == "SUCCESS-B"
              and gate["VESTA_PIDS_NE1_GATE"] == "BLOCKED_TRACK_N_ENVIRONMENT_STILL_NOT_READY"
              and gate["TRACK_N_ENVIRONMENT_READY"] is False
              and gate["N_VS_O_RUNTIME_REQUESTABLE"] is False
              and len(gate["MISSING_STACK_COMPONENTS"]) == 11, "final gate matches complete missing-stack census")

    return {"work_order": WORK_ORDER, "verifier_independent": True, "issuer_module_imported": False,
            "orthrus_module_imported": False, "track_o_module_imported": False, "evaluator_module_imported": False,
            "checks": checks, "n_checks": len(checks), "n_pass": sum(r["status"] == "PASS" for r in checks),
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
    result = verify(out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
