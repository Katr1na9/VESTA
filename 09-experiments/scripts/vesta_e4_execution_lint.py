"""Fail-closed lint for a completed VESTA E.4 execution package."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E4_TRUTH_GROUNDED_EXECUTION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e4-truth-grounded-execution-v0.1.json"
PUBLIC_SOURCE = REPO / "09-experiments/scripts/vesta_e4_public_analyzer.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def check() -> dict[str, Any]:
    findings: list[str] = []
    gov = load(GOV)
    for pin in gov["entry_pins"]:
        path = REPO / pin["path"]
        if not path.is_file() or sha(path) != pin["sha256"]:
            findings.append(f"PIN_MISMATCH:{pin['pin_id']}")
    source = PUBLIC_SOURCE.read_text(encoding="utf-8")
    for forbidden in ("vesta_e4_evaluator", "cell_labels.json", "raw_record_locator_audit.json"):
        if forbidden in source:
            findings.append(f"PUBLIC_SOURCE_EVALUATOR_REFERENCE:{forbidden}")
    bundle = load(OUT / "run1/public/public_bundle.json")
    seal = load(OUT / "run1/public/analyzer_seal.json")
    if not seal.get("sealed") or seal.get("public_bundle_sha256") != canonical_hash(bundle):
        findings.append("PUBLIC_SEAL_INVALID")
    a_domain = {"EXCLUDED", "RETAINED", "UNKNOWN_OR_ABSTAIN"}
    if any(row["output"] not in a_domain for row in bundle["track_a"]["rows"]):
        findings.append("TRACK_A_DOMAIN")
    if any(row["output"] != "UNKNOWN_OR_ABSTAIN" for row in bundle["track_a"]["rows"] if row["arm_id"] == "A1"):
        findings.append("TRACK_A_A1_NOT_LEGAL_ABSTAIN")
    if len(bundle["bc_ablations"]["rows"]) != 96 or any(len(row["removed_factors"]) != 1 for row in bundle["bc_ablations"]["rows"]):
        findings.append("BC_ABLATION_NOT_ONE_FACTOR")
    if bundle["track_b"].get("pooled_with_track_a") or bundle["track_b"].get("independent_block_count") != 1:
        findings.append("TRACK_B_DENOMINATOR_POOLING")
    if bundle["track_a"].get("independent_block_count") != 1:
        findings.append("TRACK_A_BLOCK_COUNT")
    if bundle["track_c"].get("scope") != "EVENT_LOCATOR_ONLY" or bundle["track_c"].get("object_identity_accuracy") != "NOT_EVALUABLE":
        findings.append("TRACK_C_SCOPE_UPLIFT")
    if any(row["output"] != "ABSTAIN_NOT_COMPARABLE" for row in bundle["track_c"]["negative_control_rows"]):
        findings.append("TRACK_C_AMBIGUITY_NOT_FAIL_CLOSED")
    evaluation = load(OUT / "evaluator_only/post_seal_evaluation.json")
    if evaluation.get("evaluator_writeback") or evaluation.get("public_analyzer_reexecuted_after_join"):
        findings.append("EVALUATOR_WRITEBACK_OR_REEXECUTION")
    if set(evaluation.get("trq_adjudication", {})) != {f"TRQ{i}" for i in range(1, 7)}:
        findings.append("TRQ_SET_DRIFT")
    if evaluation.get("SUPERIORITY_AUTHORIZED"):
        findings.append("UNAUTHORIZED_SUPERIORITY")
    deletion = load(OUT / "deletion_replay_report.json")
    if deletion.get("status") != "MATCH" or deletion.get("evaluator_roots_read"):
        findings.append("DELETION_REPLAY_FAILURE")
    if sha(REPO / "08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md") != "f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85":
        findings.append("E2_REWRITE")
    return {"status": "PASS" if not findings else "FAIL", "findings": findings, "checks": 14, "object_level_false_comparable_claimed": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.parse_args()
    report = check()
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

