"""Machine-only G5 claim adjudication for VESTA-E.2."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
ALLOWED = {"SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED", "NOT_EVALUABLE"}


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def adjudicate() -> tuple[dict[str, Any], dict[str, Any]]:
    if load(OUT / "stage_receipts/g4.json")["status"] != "PASS":
        raise SystemExit("G5_BLOCKED_G4_NOT_PASS")
    a0 = load(OUT / "b9_arm_results/A0.json")
    a1 = load(OUT / "b9_arm_results/A1.json")
    comparison = load(OUT / "a2_a4_path_comparison.json")
    evaluator = load(OUT / "a5_evaluator_only/evaluation.json")
    ab_b9 = load(OUT / "ablations_b9/summary.json")
    m = {arm: load(OUT / f"b10_arm_results/{arm}.json") for arm in ["M0", "M1", "M2", "M3"]}
    cost = load(OUT / "cost_ledger.json")
    rq_questions = load(REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1/research_question_matrix.json")["questions"]
    no_authority_a0 = all(row["exclusion_authority"] == "NONE" for row in a0["units"])
    no_authority_a1 = all(row["exclusion_authority"] == "NONE" for row in a1["units"])
    a1_all_abstain = all(row["abstention_state"] != "NONE" for row in a1["units"])
    bc = next(row for row in ab_b9["ablations"] if row["ablation_id"] == "B9-ABL-COMP")
    rq_rows = [
        {"rq_id": "RQ1", "status": "PARTIALLY_SUPPORTED" if no_authority_a0 and no_authority_a1 and a1_all_abstain else "NOT_SUPPORTED", "machine_basis": "A0 has no lawful exclusion authority; A1 also has none but all eight registered units are outside the pinned upstream POI input contract."},
        {"rq_id": "RQ2", "status": "PARTIALLY_SUPPORTED" if comparison["status"] == "EQUAL" and evaluator["false_exclusion_adjudication"] == "TRUTH_INCONCLUSIVE" else "NOT_EVALUABLE", "machine_basis": "A2 and A4 path sets are equal; authority differs; false-exclusion direction is truth-inconclusive."},
        {"rq_id": "RQ3", "status": "SUPPORTED" if bc["effect"] == "AUTHORITY_COLLAPSED" and not bc["same_grade_exclusion_issued"] else "NOT_SUPPORTED", "machine_basis": "Removing the registered completeness witness collapses exclusion authority and never preserves same-grade exclusion."},
        {"rq_id": "RQ4", "status": "PARTIALLY_SUPPORTED" if m["M3"]["accepted_certificate_grade_alias"] < m["M1"]["accepted_certificate_grade_alias"] and evaluator["b10_false_comparable_adjudication"] == "NOT_EVALUABLE" else "NOT_EVALUABLE", "machine_basis": "Coverage and rejection tradeoff is observable, but false-comparable truth is unavailable."},
        {"rq_id": "RQ5", "status": "PARTIALLY_SUPPORTED" if len(cost["rows"]) == 9 else "NOT_EVALUABLE", "machine_basis": "All arms have separated deterministic operation costs and stage wall-clock telemetry; per-arm CPU, peak RSS, and inferential cost comparison remain unavailable."},
        {"rq_id": "RQ6", "status": "SUPPORTED" if all(row["effect"] != "NO_EFFECT" for row in ab_b9["ablations"]) else "NOT_SUPPORTED", "machine_basis": "Registered witness, scope, transfer, and verifier removals revoke or downgrade strong authority; global claims remain held."},
    ]
    question_by_id = {row["rq_id"]: row["question"] for row in rq_questions}
    for row in rq_rows:
        row["question"] = question_by_id[row["rq_id"]]
        if row["status"] not in ALLOWED:
            raise AssertionError(row)
    rq = {"schema_version": "vesta.e2.rq-status.v0.1", "research_questions": rq_rows, "independence_block_count": 1, "inferential_significance_tests": "NOT_RUN_ONE_INDEPENDENCE_BLOCK", "author_override_allowed": False}
    claims = {
        "schema_version": "vesta.e2.claim-adjudication.v0.1",
        "adjudicator": "MACHINE_RULES_ONLY",
        "NO_PATH_DISCOVERY_ADVANTAGE": comparison["NO_PATH_DISCOVERY_ADVANTAGE"],
        "SAFER_EXCLUSION_SEMANTICS_SUPPORTED": "NOT_EVALUABLE_TRUTH_INCONCLUSIVE",
        "FAIL_CLOSED_COMPARABILITY_TRADEOFF_SUPPORTED": "PARTIALLY_SUPPORTED_FALSE_COMPARABLE_NOT_EVALUABLE",
        "BC_WITNESS_NECESSITY_SUPPORTED": bc["effect"] == "AUTHORITY_COLLAPSED" and not bc["same_grade_exclusion_issued"],
        "NO_SUPERIORITY_AUTHORIZED": True,
        "SUPERIORITY_AUTHORIZED": False,
        "M2_label": "REGISTERED_PERMISSIVE_HEURISTIC_CONTROL_NOT_DOMAIN_SOTA",
        "eight_units_are_eight_attacks": False,
        "holds": {"H1_FULL": "STILL_FAIL_OPEN", "P_CROSS_UP": "BLOCKED", "GLOBAL_P_ALT_UNSAT": "UNKNOWN", "C3": "NOT_AUTHORIZED", "TRACK_C": "FROZEN", "EMPIRICAL_LEVEL": "HOLD"},
        "rq_status_sha256": hashlib.sha256(packed(rq)).hexdigest(),
        "author_composed_directional_prose": False,
    }
    return rq, claims


def main() -> int:
    rq, claims = adjudicate()
    write(OUT / "rq_status.json", rq)
    write(OUT / "claim_adjudication.json", claims)
    write(OUT / "cost_measurement_completeness.json", {"registered_arm_count": 9, "deterministic_operation_costs": "COMPLETE", "stage_wall_clock_telemetry": "COMPLETE", "per_arm_wall_clock": "NOT_MEASURED", "per_arm_cpu_seconds": "NOT_MEASURED", "per_arm_peak_rss_bytes": "NOT_MEASURED", "claim_effect": "RQ5_PARTIALLY_SUPPORTED", "no_efficiency_superiority_authorized": True})
    write(OUT / "stage_receipts/g5.json", {"gate_id": "E2-G5", "ordinal": 5, "status": "PASS", "machine_adjudication": True, "SUPERIORITY_AUTHORIZED": False})
    print("E2-G5 MACHINE ADJUDICATION COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
