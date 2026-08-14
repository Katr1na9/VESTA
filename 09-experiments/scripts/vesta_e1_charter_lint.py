"""Independent structural lint for VESTA-E.1; intentionally imports no issuer code."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json"
REQUIRED = [
    "naming_freeze.json", "external_authority_bibliography.json", "research_question_matrix.json",
    "information_access_matrix.json", "comparison_arms_b9.json", "comparison_arms_b10.json",
    "ablation_register_b9.json", "ablation_register_b10.json", "metric_registry_layered.json",
    "tuning_and_seed_protocol.json", "gt_oracle_firewall.json", "cost_measurement_protocol.json",
    "negative_result_retention_rules.json", "expected_comparison_thesis.json",
    "claim_ceiling_for_evaluation_claims.json", "pin_validation.json", "success_criterion.json",
    "gate_report.json", "harness_report.json", "test_report.json",
]
FORBIDDEN_RESULT_KEYS = {
    "winner", "winning_arm", "observed_value", "effect_size", "p_value", "confidence_interval",
    "metric_result", "selected_best_arm", "superiority_conclusion", "comparison_outcome",
}
FORBIDDEN_CONCLUSION_PHRASES = ["vesta outperforms", "vesta is superior", "vesta 优于", "vesta 胜出"]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def walk(value: Any, path: str = "$") -> list[str]:
    findings: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN_RESULT_KEYS:
                findings.append(f"FORBIDDEN_RESULT_KEY:{path}.{key}")
            if key == "results_observed_before_freeze" and child is not False:
                findings.append(f"FREEZE_FLAG_NOT_FALSE:{path}.{key}")
            findings.extend(walk(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(walk(child, f"{path}[{index}]"))
    elif isinstance(value, str):
        low = value.lower()
        for phrase in FORBIDDEN_CONCLUSION_PHRASES:
            if phrase in low:
                findings.append(f"FORBIDDEN_CONCLUSION:{path}:{phrase}")
    return findings


def lint() -> dict[str, Any]:
    findings: list[str] = []
    for name in REQUIRED:
        path = OUT / name
        if not path.is_file():
            findings.append(f"MISSING:{name}")
            continue
        try:
            findings.extend(walk(load(path), name))
        except Exception as exc:
            findings.append(f"INVALID_JSON:{name}:{type(exc).__name__}")
    if not GOV.is_file():
        findings.append("MISSING:GOVERNANCE_CHARTER")
    else:
        charter = load(GOV)
        findings.extend(walk(charter, "governance"))
        if charter.get("system_name") != "VESTA": findings.append("SYSTEM_NAME_NOT_VESTA")
        if charter.get("formal_comparative_runs_authorized") is not False: findings.append("RUNS_NOT_HELD")
    if (OUT / "research_question_matrix.json").is_file():
        ids = [row.get("rq_id") for row in load(OUT / "research_question_matrix.json").get("questions", [])]
        if ids != [f"RQ{i}" for i in range(1, 7)]: findings.append("RQ_SET_NOT_EXACT")
    if (OUT / "comparison_arms_b9.json").is_file():
        ids = [row.get("arm_id") for row in load(OUT / "comparison_arms_b9.json").get("arms", [])]
        if ids != [f"A{i}" for i in range(6)]: findings.append("B9_ARM_SET_NOT_EXACT")
    if (OUT / "comparison_arms_b10.json").is_file():
        ids = [row.get("arm_id") for row in load(OUT / "comparison_arms_b10.json").get("arms", [])]
        if ids != [f"M{i}" for i in range(4)]: findings.append("B10_ARM_SET_NOT_EXACT")
    if (OUT / "information_access_matrix.json").is_file():
        for row in load(OUT / "information_access_matrix.json").get("rows", []):
            if row.get("execution_surface") == "PUBLIC_SYSTEM" and row.get("ground_truth_access") is not False:
                findings.append(f"GT_PUBLIC_ACCESS:{row.get('arm_id')}")
    if (OUT / "pin_validation.json").is_file() and load(OUT / "pin_validation.json").get("overall") != "MATCH":
        findings.append("PIN_MISMATCH")
    return {"schema_version": "vesta.e1.independent-lint.v0.1", "issuer_helper_imported": False, "checked_files": REQUIRED + [str(GOV.relative_to(REPO)).replace("\\", "/")], "findings": sorted(findings), "status": "PASS" if not findings else "FAIL", "formal_comparative_runs_executed": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.parse_args()
    report = lint()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lint_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(report["status"])
    for finding in report["findings"]: print(finding)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
