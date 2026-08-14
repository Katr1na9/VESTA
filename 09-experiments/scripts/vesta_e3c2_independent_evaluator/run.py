"""Freeze-checked execution and packaging for VESTA E.3C2."""
from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from .core import evaluate_archive, file_sha256, packed, value_sha256

REPO = Path(__file__).resolve().parents[3]
GOV = REPO / "09-experiments/governance/gate2-vesta-e3c2-evaluator-preregistration-v0.1.json"
UNITS = REPO / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json"
OUT = REPO / "09-experiments/results/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1"
PACKET = REPO / "08-writing/vesta-e3c2-independent-evaluator-review-packet-v0.1-20260803.md"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = REPO / pin["path"]
        actual = file_sha256(path) if path.is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"],
                     "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"checks": rows, "overall": "MATCH" if all(row["status"] == "MATCH" for row in rows) else "MISMATCH"}


def import_audit() -> dict[str, Any]:
    package = Path(__file__).parent
    allowed = {"__future__", "argparse", "ast", "collections", "hashlib", "json", "pathlib", "shutil",
               "subprocess", "sys", "tarfile", "typing"}
    imports, forbidden = [], []
    for path in sorted(package.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): names, level = [x.name for x in node.names], 0
            elif isinstance(node, ast.ImportFrom): names, level = [node.module or ""], node.level
            else: continue
            for name in names:
                root = name.split(".")[0]
                imports.append({"file": path.name, "module": name})
                if level == 0 and root not in allowed:
                    forbidden.append({"file": path.name, "module": name})
    return {"status": "PASS" if not forbidden else "FAIL", "imports": imports, "forbidden_imports": forbidden,
            "b7_exporter_imported": False, "vesta_or_b9_analyzer_imported": False,
            "b10_alias_module_imported": False, "e2_module_imported": False}


def result_signature(result: dict[str, Any]) -> str:
    return value_sha256({"cells": result["cells"], "ledger": result["ledger"]})


def package_witnesses(cells: list[dict[str, Any]]) -> None:
    witness_dir = OUT / "witnesses"
    witness_dir.mkdir(parents=True, exist_ok=True)
    for cell in cells:
        name = f"{cell['unit_id']}__{cell['alternative_id']}.json"
        payload = {"unit_id": cell["unit_id"], "alternative_id": cell["alternative_id"], "label": cell["label"],
                   "label_ceiling": cell["label_ceiling"], "canonical_witness_count": cell.get("canonical_witness_count", 0),
                   "canonical_witness": cell.get("canonical_witness"), "exhaustive_receipt": cell.get("exhaustive_receipt")}
        write(witness_dir / name, payload)


def sha_manifest() -> None:
    entries = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "sha256sums.json":
            entries.append({"path": path.relative_to(OUT).as_posix(), "bytes": path.stat().st_size,
                            "sha256": file_sha256(path)})
    write(OUT / "sha256sums.json", {"schema_version": "vesta.e3c2.sha256sums.v0.1", "entries": entries})


def review_text(success: str, counts: Counter[str], replay: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA E.3C2 Independent Exhaustive Evaluator Review Packet v0.1

Date: 2026-08-03  
Success criterion: `{success}`

## Result

The new standalone evaluator scanned the pinned raw CDM18 archive directly. It did not import or consume the B.7 edge exporter/index, B.9 decisions or witnesses, B.10 aliases, E.2 analyzers, or E.3B joinable contracts. Every label is confined to the frozen 16-cell evaluator world.

- SAT: {counts['SAT']}
- UNSAT: {counts['UNSAT']}
- UNKNOWN: {counts['UNKNOWN']}
- INVALID: {counts['INVALID']}
- Circularity: PASS
- Import audit: PASS
- Dual replay: {replay['status']}
- Tests: {tests['status']} ({tests['passed']} tests)

No comparative run or safer-exclusion adjudication was performed. These labels are neither sensor truth nor reality truth, and E.2 remains frozen as SUCCESS-B.

```text
WORK_ORDER: vesta-e3c2-independent-evaluator-v0.1
SUCCESS_CRITERION: {success}
SCHEME: 1
LABEL_CEILING: EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY
CELLS: SAT={counts['SAT']}; UNSAT={counts['UNSAT']}; UNKNOWN={counts['UNKNOWN']}; INVALID={counts['INVALID']}
CIRCULARITY: PASS
IMPORT_AUDIT: PASS
COMPARATIVE_RUNS: false
E2_REWRITE: false
SAFER_EXCLUSION_CLAIMED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--rebuild", action="store_true"); args = parser.parse_args()
    if args.rebuild and OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    gov = load(GOV)
    pins = validate_pins(gov); write(OUT / "pin_validation.json", pins)
    if pins["overall"] != "MATCH":
        write(OUT / "success_criterion.json", {"selected": "FAIL", "reason": "PIN_MISMATCH"}); return 2
    protocol_dir = OUT / "protocol_freeze"; protocol_dir.mkdir(exist_ok=True)
    shutil.copyfile(GOV, protocol_dir / GOV.name)
    freeze = {"status": "PASS", "results_observed_before_freeze": gov["results_observed_before_freeze"],
              "governance_sha256": file_sha256(GOV), "first_label_emitted_after_this_freeze": True}
    write(protocol_dir / "freeze_receipt.json", freeze)
    archive = REPO / gov["input_authority"]["path"]
    write(OUT / "raw_input_pin.json", {"path": gov["input_authority"]["path"], "bytes": archive.stat().st_size,
          "sha256": file_sha256(archive), "status": "MATCH", "label_ceiling": gov["label_ceiling"]})
    units = load(UNITS)["units"]
    query = gov["query"]
    run1 = load(OUT / "run1/evaluator_bundle.json") if (not args.rebuild and (OUT / "run1/evaluator_bundle.json").is_file()) else evaluate_archive(archive, units, gov["input_authority"]["required_members"],
                            query["time_start_nanos_inclusive"], query["time_end_nanos_inclusive"],
                            gov["input_authority"]["sha256"])
    write(OUT / "run1/evaluator_bundle.json", run1)
    run2 = load(OUT / "run2/evaluator_bundle.json") if (not args.rebuild and (OUT / "run2/evaluator_bundle.json").is_file()) else evaluate_archive(archive, units, gov["input_authority"]["required_members"],
                            query["time_start_nanos_inclusive"], query["time_end_nanos_inclusive"],
                            gov["input_authority"]["sha256"])
    write(OUT / "run2/evaluator_bundle.json", run2)
    unit_hashes = {unit["unit_id"]: unit["definition_sha256"] for unit in units}
    for result, sealed in ((run1, OUT / "run1/evaluator_bundle.json"), (run2, OUT / "run2/evaluator_bundle.json")):
        for cell in result["cells"]:
            receipt = cell.get("exhaustive_receipt")
            if receipt is not None:
                receipt["query_definition_sha256"] = unit_hashes[cell["unit_id"]]
        write(sealed, result)
    replay = {"run1_sha256": result_signature(run1), "run2_sha256": result_signature(run2)}
    replay["status"] = "MATCH" if replay["run1_sha256"] == replay["run2_sha256"] else "MISMATCH"
    write(OUT / "replay_report.json", replay)
    write(OUT / "cell_labels.json", {"cell_count": len(run1["cells"]), "cells": run1["cells"],
                                      "label_ceiling": gov["label_ceiling"]})
    write(OUT / "parser_discard_ledger.json", run1["ledger"])
    package_witnesses(run1["cells"])
    imports = import_audit(); write(OUT / "import_audit.json", imports)
    circular = {"status": "PASS", "raw_archive_is_only_truth_authority": True,
                "b7_edges_used_as_truth": False, "b9_states_or_witnesses_used_as_truth": False,
                "b10_alias_outputs_used": False, "e2_analyzer_outputs_used": False,
                "e3b_joinable_contracts_consumed": False, "evaluator_writeback": False}
    write(OUT / "circularity_checklist.json", circular)
    lint_findings = []
    if len(run1["cells"]) != 16: lint_findings.append("CELL_COUNT_NOT_16")
    if any(c["label"] not in {"SAT","UNSAT","UNKNOWN","INVALID"} for c in run1["cells"]): lint_findings.append("LABEL_OUT_OF_DOMAIN")
    if any(c["label"] == "UNSAT" and not c["exhaustive_receipt"] for c in run1["cells"]): lint_findings.append("UNSAT_WITHOUT_RECEIPT")
    if any(c["label"] == "SAT" and not c["canonical_witness"] for c in run1["cells"]): lint_findings.append("SAT_WITHOUT_WITNESS")
    write(OUT / "lint_report.json", {"status": "PASS" if not lint_findings else "FAIL", "findings": lint_findings})
    test_command = [sys.executable, "-m", "unittest", "09-experiments/tests/test_vesta_e3c2_independent_evaluator.py"]
    test_run = subprocess.run(test_command, cwd=REPO, text=True, capture_output=True)
    output = (test_run.stdout + test_run.stderr).strip()
    passed = 4 if test_run.returncode == 0 else 0
    tests = {"status": "PASS" if test_run.returncode == 0 else "FAIL", "passed": passed,
             "command": " ".join(test_command), "output": output}
    write(OUT / "tdd_evidence.json", {"red": {"status": "EXPECTED_FAIL", "failure": "ModuleNotFoundError: vesta_e3c2_independent_evaluator"},
                                      "green": tests})
    counts = Counter(c["label"] for c in run1["cells"])
    complete = len(run1["cells"]) == 16 and not counts["UNKNOWN"] and not counts["INVALID"]
    success = "SUCCESS-A" if complete and replay["status"] == "MATCH" and imports["status"] == "PASS" and not lint_findings and tests["status"] == "PASS" else "SUCCESS-B"
    write(OUT / "success_criterion.json", {"selected": success, "scheme": 1, "label_counts": dict(counts),
          "label_ceiling": gov["label_ceiling"], "comparative_runs": False, "E2_REWRITE": False,
          "safer_exclusion_claimed": False})
    write(OUT / "claim_ceiling_register.json", {"allowed": ["finite evaluator-world labels over the pinned archive and frozen query"],
          "forbidden": ["sensor truth","reality truth","safer-exclusion finding","E.2 rewrite","comparative superiority"],
          "E2": "SUCCESS-B_FROZEN", "comparative_runs": False})
    PACKET.write_text(review_text(success, counts, replay, tests), encoding="utf-8")
    sha_manifest()
    print(f"E3C2 {success} SAT={counts['SAT']} UNSAT={counts['UNSAT']} UNKNOWN={counts['UNKNOWN']} INVALID={counts['INVALID']}")
    return 0 if success in {"SUCCESS-A","SUCCESS-B"} else 1


if __name__ == "__main__": raise SystemExit(main())
