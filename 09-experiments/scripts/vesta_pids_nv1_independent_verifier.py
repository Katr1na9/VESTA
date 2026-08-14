from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv1-track-n-vs-track-o-privileged-"
    "information-matched-comparison-v0.1"
)
BLOCK_GATE = "BLOCKED_COMPARISON_CORPUS_OR_PROTOCOL_UNDER_SPECIFIED"
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_INFORMATION_"
    "MATCHED_COMPARISON_v0.1"
)


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if condition else "FAIL",
                "detail": detail,
            }
        )

    pins = load(out / "entry_pin_validation.json")
    corpus = load(out / "comparison_corpus_manifest.json")
    surface = load(out / "matched_input_surface_contract.json")
    metrics = load(out / "metric_and_budget_contract.json")
    gt_contract = load(out / "gt_accounting_contract.json")
    blind = load(out / "outcome_blind_protocol_attestation.json")
    phase0 = load(out / "phase0_freeze_decision.json")
    track_n = load(out / "track_n_official_compatibility_report.json")
    track_o = load(out / "track_o_corpus_compatibility_report.json")
    executions = load(out / "comparison_unit_execution_registry.json")
    absence = load(out / "per_unit_output_seal_absence_report.json")
    gt_report = load(out / "gt_available_vs_consumed_report.json")
    table = load(out / "paired_comparison_table.json")
    effects = load(out / "effect_separation_ledger.json")
    replay = load(out / "dual_run_replay_report.json")
    study_a = load(out / "study_a_noninterference_report.json")
    runtime = load(out / "runtime_absence_report.json")
    fence = load(out / "downstream_authorization_fence.json")

    check("NV1-V-01", pins["all_match"] is True, "all entry and transitive pins match")
    check(
        "NV1-V-02",
        corpus["freeze_order"] == "BEFORE_ANY_TRACK_N_OR_TRACK_O_COMPARISON_INVOCATION"
        and corpus["n_candidate_corpora_censused"] == 2
        and corpus["n_comparison_units_registered"] == 0
        and corpus["silent_favorable_subset"] is False,
        "complete outcome-blind corpus census with no subset shopping",
    )
    candidates = {row["candidate_id"]: row for row in corpus["candidate_corpora"]}
    check(
        "NV1-V-03",
        candidates["CANDIDATE_SYNTHETIC_OP3_J01_J20"]["track_o_compatible"] is True
        and candidates["CANDIDATE_SYNTHETIC_OP3_J01_J20"]["track_n_official_compatible"] is False
        and candidates["CANDIDATE_NATURAL_CADETS_E3"]["track_n_official_compatible"] is True
        and candidates["CANDIDATE_NATURAL_CADETS_E3"]["track_o_compatible"] is False,
        "neither candidate corpus is jointly executable",
    )
    check(
        "NV1-V-04",
        surface["track_n_gt_stripping_patch"] == "FORBIDDEN"
        and surface["track_o_op1_gt_availability"]["n_items"] == 5
        and surface["availability_equality_demonstrable_on_registered_units"] is False,
        "matched surface is defined but has no legal instance",
    )
    check(
        "NV1-V-05",
        metrics["frozen_before_outcome"] is True
        and metrics["paired_metrics_computable"] is False
        and metrics["instantiated_budgets"] == [],
        "metric and budget schema frozen without invented instance",
    )
    check(
        "NV1-V-06",
        gt_contract["availability_and_consumption_are_distinct"] is True
        and gt_contract["zero_consumption_count_due_to_no_runtime_is_not_nonuse_evidence"] is True
        and len(gt_contract["op1_item_domain"]) == 5,
        "GT accounting contract separates availability and use",
    )
    check(
        "NV1-V-07",
        blind["comparative_scores_observed_before_freeze"] is False
        and blind["track_n_runtime_invocations_before_freeze"] == 0
        and blind["track_o_runtime_invocations_before_freeze"] == 0,
        "outcome-blind Phase 0",
    )
    check(
        "NV1-V-08",
        phase0["protocol_frozen_before_run"] is True
        and phase0["phase0_executable_protocol_complete"] is False
        and phase0["decision"] == "STOP_BEFORE_RUNTIME"
        and phase0["blocker"] == BLOCK_GATE,
        "mandatory Phase 0 stop",
    )
    check(
        "NV1-V-09",
        track_n["official_semantics_preserved"] is True
        and track_n["semantic_patch_applied"] is False
        and track_n["gt_stripping_patch_applied"] is False
        and track_n["hi3r_gate_preserved"] == "BLOCKED_SEMANTIC_PATCH_REQUIRED"
        and track_n["native_command_executed"] is False,
        "official Track N and HI3R preserved",
    )
    check(
        "NV1-V-10",
        track_o["op3_synthetic_surface_qualified"] is True
        and track_o["cadets_e3_natural_adapter_frozen"] is False
        and track_o["natural_runtime_executed"] is False,
        "Track O natural gap is explicit",
    )
    check(
        "NV1-V-11",
        executions["n_registered"] == 0
        and executions["n_executed"] == 0
        and executions["silent_skips"] == 0
        and absence["fabricated_empty_outputs"] == 0,
        "no execution, silent skip, or fabricated output",
    )
    check(
        "NV1-V-12",
        gt_report["track_o"]["n_available"] == 5
        and gt_report["track_o"]["consumption_status"] == "NOT_OBSERVED_RUNTIME_NOT_EXECUTED"
        and gt_report["track_n"]["consumption_status"] == "NOT_OBSERVED_RUNTIME_NOT_EXECUTED"
        and gt_report["gt_available_vs_consumed_complete_for_executed_units"] is False,
        "GT use is not inferred from availability or zero runtime",
    )
    check(
        "NV1-V-13",
        table["rows"] == []
        and table["metrics_computed"] is False
        and table["zero_scores_imputed"] is False,
        "no fabricated paired comparison",
    )
    check(
        "NV1-V-14",
        effects["gt_privilege_effect"] == "NOT_OBSERVED"
        and effects["shared_observable_effect"] == "NOT_EVALUATED_NO_COMMON_CORPUS"
        and effects["vesta_mechanism_effect"] == "NOT_EVALUATED_NO_COMPARISON_RUN"
        and effects["superiority_claimed"] is False,
        "effect separation ledger is honest",
    )
    check(
        "NV1-V-15",
        replay["status"] == "BLOCKER_REPLAY_MATCH"
        and replay["byte_exact"] is True
        and replay["track_n_runtime_replays"] == 0
        and replay["track_o_runtime_replays"] == 0,
        "static blocker replay matches",
    )
    check(
        "NV1-V-16",
        study_a["track_f_changed"] is False
        and study_a["c2_preserved"] is True
        and study_a["contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
        and study_a["ei1_requestable"] is False
        and study_a["hi4f_t_r3_requestable"] is False,
        "Study A remains frozen",
    )
    check(
        "NV1-V-17",
        runtime["N_TRACK_N_RUNTIME_INVOCATIONS"] == 0
        and runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0
        and runtime["N_EVALUATOR_RUNTIME_INVOCATIONS"] == 0
        and runtime["COMPARISON_EXECUTED"] is False,
        "no scientific comparison runtime",
    )
    check(
        "NV1-V-18",
        fence["superiority_authorized"] is False
        and fence["study_a_reopen_authorized"] is False
        and fence["commit_push_pr_authorized"] is False,
        "downstream authorization ceiling enforced",
    )

    return {
        "work_order": WORK_ORDER,
        "verifier_independent": True,
        "issuer_module_imported": False,
        "track_n_runtime_module_imported": False,
        "track_o_runtime_module_imported": False,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(row["status"] == "PASS" for row in checks),
        "n_fail": sum(row["status"] == "FAIL" for row in checks),
        "status": "MATCH" if all(row["status"] == "PASS" for row in checks) else "MISMATCH",
    }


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
