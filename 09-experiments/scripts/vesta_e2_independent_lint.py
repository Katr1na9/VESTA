"""Independent E.2 compliance lint; imports no analyzer, issuer, or adjudicator."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
FORBIDDEN_ANALYZER_KEYS = {"ground_truth", "y_true", "malicious", "benign", "truth_label", "attack_label"}
FORBIDDEN_PROSE = ["vesta is better", "vesta outperforms", "vesta is superior", "beats orthrus", "beats bfs"]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def walk_keys(value: Any, path: str = "$") -> list[str]:
    findings = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN_ANALYZER_KEYS:
                findings.append(f"ANALYZER_FORBIDDEN_KEY:{path}.{key}")
            findings.extend(walk_keys(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            findings.extend(walk_keys(child, f"{path}[{index}]"))
    return findings


def lint() -> dict[str, Any]:
    findings: list[str] = []
    required = [OUT / "run_manifest.json", OUT / "analyzer_seal.json", OUT / "a5_evaluator_only/evaluation.json", OUT / "claim_adjudication.json", OUT / "rq_status.json", OUT / "negative_retention_report.json", OUT / "cost_ledger.json"]
    required += [OUT / f"stage_receipts/g{i}.json" for i in range(6)]
    required += [OUT / f"b9_arm_results/A{i}.json" for i in range(5)]
    required += [OUT / f"b10_arm_results/M{i}.json" for i in range(4)]
    for path in required:
        if not path.is_file(): findings.append(f"MISSING:{path.relative_to(REPO)}")
    if findings:
        return {"schema_version": "vesta.e2.independent-lint.v0.1", "issuer_imported": False, "findings": sorted(findings), "status": "FAIL"}
    manifest = load(OUT / "run_manifest.json")
    if manifest["RESULT_FIELDS_PRESENT_BEFORE_RUN"] is not False: findings.append("G0_RESULT_FIELDS_NOT_FALSE")
    if manifest["GT_MOUNTED_TO_ANALYZERS"] is not False: findings.append("G0_GT_MOUNTED")
    receipts = [load(OUT / f"stage_receipts/g{i}.json") for i in range(6)]
    if [row["ordinal"] for row in receipts] != list(range(6)): findings.append("GATE_ORDER_INVALID")
    if any(row["status"] != "PASS" for row in receipts): findings.append("GATE_NOT_PASS")
    analyzer_files = []
    for directory in ["b9_arm_results", "b10_arm_results", "ablations_b9", "ablations_b10"]:
        analyzer_files.extend((OUT / directory).glob("*.json"))
    for path in analyzer_files:
        findings.extend(walk_keys(load(path), str(path.relative_to(OUT)).replace("\\", "/")))
    seal = load(OUT / "analyzer_seal.json")
    if seal["ANALYZER_GT_READ"] is not False or seal["GT_MOUNTED_TO_ANALYZERS"] is not False: findings.append("ANALYZER_GT_FIREWALL_FAIL")
    evaluator = load(OUT / "a5_evaluator_only/evaluation.json")
    if evaluator["EVALUATOR_WRITEBACK"] is not False or evaluator["public_outputs_modified"]: findings.append("EVALUATOR_WRITEBACK")
    retention = load(OUT / "negative_retention_report.json")
    if retention["simple_arms_dropped"] or not retention["a3_retained"] or not retention["m2_retained"]: findings.append("SIMPLE_ARM_DROPPED")
    if retention["ablations_skipped"]: findings.append("ABLATION_SKIPPED")
    if len(load(OUT / "ablations_b9/summary.json")["ablations"]) != 6: findings.append("B9_ABLATION_COUNT")
    if len(load(OUT / "ablations_b10/summary.json")["ablations"]) != 7: findings.append("B10_ABLATION_COUNT")
    comparison = load(OUT / "a2_a4_path_comparison.json")
    if comparison["status"] == "EQUAL" and not comparison["NO_PATH_DISCOVERY_ADVANTAGE"]: findings.append("PATH_EQUALITY_OVERCLAIM")
    claims = load(OUT / "claim_adjudication.json")
    if claims["SUPERIORITY_AUTHORIZED"] is not False: findings.append("SUPERIORITY_AUTHORIZED")
    text = json.dumps(claims, ensure_ascii=False).lower()
    for phrase in FORBIDDEN_PROSE:
        if phrase in text: findings.append(f"FORBIDDEN_PROSE:{phrase}")
    # C3 is allowed only as a required hold; no paper contribution IDs C1-C5 are allowed.
    scrubbed = text.replace('"c3": "not_authorized"', "")
    if re.search(r'"(?:contribution_id|design_id|finding_id)"\s*:\s*"c[1-5]"', scrubbed): findings.append("FORBIDDEN_C_NOMENCLATURE")
    rq = load(OUT / "rq_status.json")
    if [row["rq_id"] for row in rq["research_questions"]] != [f"RQ{i}" for i in range(1, 7)]: findings.append("RQ_SET_CHANGED")
    if any(row["status"] not in {"SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED", "NOT_EVALUABLE"} for row in rq["research_questions"]): findings.append("RQ_LABEL_INVALID")
    cost = load(OUT / "cost_ledger.json")
    for row in cost["rows"]:
        if not {"query_cost", "certification_overhead", "verification_overhead", "total_e2e_cost"} <= set(row): findings.append(f"COST_COLUMNS:{row.get('arm_id')}")
    return {"schema_version": "vesta.e2.independent-lint.v0.1", "issuer_imported": False, "adjudicator_imported": False, "analyzer_files_checked": len(analyzer_files), "findings": sorted(set(findings)), "status": "PASS" if not findings else "FAIL"}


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
