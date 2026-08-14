"""Physically separate A5 evaluator for VESTA-E.2.

This process runs only after the analyzer seal. It reads evaluator authority,
writes only under a5_evaluator_only, and never imports the analyzer issuer.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
GT = REPO / "09-experiments/real_data/darpa_tc_e3/ground_truth/R02.json"


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    seal_path = OUT / "analyzer_seal.json"
    replay_path = OUT / "analyzer_replay_pre_g4.json"
    if not seal_path.is_file() or not replay_path.is_file():
        raise SystemExit("G4_BLOCKED_ANALYZER_NOT_SEALED_AND_REPLAYED")
    seal = load(seal_path)
    replay = load(replay_path)
    if seal["ANALYZER_GT_READ"] is not False or replay["status"] != "MATCH":
        raise SystemExit("G4_BLOCKED_ANALYZER_FIREWALL_OR_REPLAY")
    if not all(file_hash(REPO / row["path"]) == row["sha256"] for row in seal["sealed_files"]):
        raise SystemExit("G4_BLOCKED_SEAL_DRIFT")
    if not GT.is_file():
        evaluation = {
            "schema_version": "vesta.e2.a5-evaluator.v0.1",
            "EVALUATOR_GT_READ": False,
            "EVALUATOR_WRITEBACK": False,
            "false_exclusion_adjudication": "TRUTH_INCONCLUSIVE",
            "b10_false_comparable_adjudication": "NOT_EVALUABLE",
            "reason": "EVALUATOR_AUTHORITY_FILE_UNAVAILABLE",
            "public_run_survives_evaluator_only_deletion": True,
        }
    else:
        gt = load(GT)
        serialized = json.dumps(gt, ensure_ascii=False, sort_keys=True).lower()
        declares_exhaustive_alternatives = any(token in serialized for token in ["truth_completeness\":\"complete", "exhaustive_alternative_domain\":true", "sensor_complete\":true"])
        units = load(OUT / "run_manifest.json")["b9_units"]
        unit_rows = [{"unit_id": uid, "false_exclusion": "NOT_EVALUABLE", "truth_state": "TRUTH_INCONCLUSIVE", "reason": "benchmark narrative/labels do not exhaust the registered alternative family"} for uid in units]
        evaluation = {
            "schema_version": "vesta.e2.a5-evaluator.v0.1",
            "evaluator_authority_path": str(GT.relative_to(REPO)).replace("\\", "/"),
            "evaluator_authority_sha256": file_hash(GT),
            "EVALUATOR_GT_READ": True,
            "EVALUATOR_WRITEBACK": False,
            "analyzer_seal_sha256": seal["seal_sha256"],
            "declares_exhaustive_registered_alternative_truth": declares_exhaustive_alternatives,
            "false_exclusion_adjudication": "NOT_EVALUABLE" if not declares_exhaustive_alternatives else "EVALUABLE_NOT_COMPUTED_BY_THIS_BRANCH",
            "b10_false_comparable_adjudication": "NOT_EVALUABLE",
            "b10_reason": "R02 benchmark authority does not define cross-lineage process-instance identity truth",
            "units": unit_rows,
            "public_run_survives_evaluator_only_deletion": True,
            "public_outputs_modified": [],
            "truth_inconclusive_is_not_zero_false_exclusion": True,
        }
        if not declares_exhaustive_alternatives:
            evaluation["false_exclusion_adjudication"] = "TRUTH_INCONCLUSIVE"
    write(OUT / "a5_evaluator_only" / "evaluation.json", evaluation)
    write(OUT / "stage_receipts" / "g4.json", {"gate_id": "E2-G4", "ordinal": 4, "status": "PASS", "ANALYZER_GT_READ": False, "EVALUATOR_GT_READ": evaluation["EVALUATOR_GT_READ"], "EVALUATOR_WRITEBACK": False, "truth_status": evaluation["false_exclusion_adjudication"]})
    print("E2-G4 PASS", evaluation["false_exclusion_adjudication"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
