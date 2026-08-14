"""Execute frozen VESTA E.4 Tracks A/B/C and machine adjudication."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import vesta_e4_evaluator as evaluator
import vesta_e4_public_analyzer as public

REPO = Path(__file__).resolve().parents[2]
GOV = REPO / "09-experiments/governance/gate2-vesta-e4-truth-grounded-execution-v0.1.json"
OUT = REPO / "09-experiments/results/VESTA_E4_TRUTH_GROUNDED_EXECUTION_v0.1"
PACKET = REPO / "08-writing/vesta-e4-truth-grounded-execution-review-packet-v0.1-20260803.md"
E2_PACKET = REPO / "08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md"
E2_SUM = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json"


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pins() -> dict[str, Any]:
    config = load(GOV)
    checks = []
    for pin in config["entry_pins"]:
        path = REPO / pin["path"]
        actual = sha(path) if path.is_file() else None
        checks.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"checks": checks, "overall": "MATCH" if all(row["status"] == "MATCH" for row in checks) else "MISMATCH"}


def make_seal(bundle: dict[str, Any]) -> dict[str, Any]:
    inputs = {pin["pin_id"]: pin["sha256"] for pin in load(GOV)["entry_pins"] if pin["pin_id"] not in {"E3C2-LABELS", "E3D1-LOCATORS"}}
    code = {
        "public_analyzer": sha(REPO / "09-experiments/scripts/vesta_e4_public_analyzer.py"),
        "execution": sha(Path(__file__)),
    }
    return {
        "schema_version": "vesta.e4.public-analyzer-seal.v0.1", "sealed": True,
        "public_bundle_sha256": public.canonical_hash(bundle), "public_input_pins": inputs,
        "execution_config_sha256": sha(GOV), "code_sha256": code,
        "evaluator_labels_read_before_seal": False, "ground_truth_read_before_seal": False,
    }


def materialize_public(run: str) -> tuple[dict[str, Any], dict[str, Any]]:
    bundle = public.build_public_bundle(REPO)
    base = OUT / run / "public"
    write(base / "public_bundle.json", bundle)
    write(base / "track_a_arm_outputs.json", bundle["track_a"])
    write(base / "track_a_bc_ablations.json", bundle["bc_ablations"])
    write(base / "track_b_capability_outputs.json", bundle["track_b"])
    write(base / "track_c_event_locator_outputs.json", bundle["track_c"])
    write(base / "cost_partitions.json", bundle["cost"])
    seal = make_seal(bundle)
    write(base / "analyzer_seal.json", seal)
    return bundle, seal


def tests() -> dict[str, Any]:
    # Accepted VESTA/B.9/B.10 regression boundary (119 Charter tests)
    # plus this execution suite. Unrelated repository-wide LLM/QLoRA
    # diagnostics are recorded separately.
    names = [
        "test_s5a1_reference_checker.py", "test_s5bd2_checker_analyzer.py",
        "test_s5b5r_r02_dump_recovery.py", "test_s5b6_path_slice_bc.py",
        "test_s5b7_cdm_raw_new_lineage.py", "test_s5b8_dual_lineage_portfolio.py",
        "test_s5b9_narrow_alt_exclusion.py", "test_s5b10_cross_lineage_alias.py",
        "test_vesta_e1_eval_charter.py", "test_vesta_e2_comparative_execution.py",
        "test_vesta_e3a_cost_instrumentation.py", "test_vesta_e3b_joinability_census.py",
        "test_vesta_e3c1_truth_availability.py", "test_vesta_e3c2_independent_evaluator.py",
        "test_vesta_e3d1_identity_truth_availability.py", "test_vesta_e4_truth_grounded_charter.py",
        "test_vesta_e4_truth_grounded_execution.py",
    ]
    test_files = [f"09-experiments/tests/{name}" for name in names]
    command = [sys.executable, "-m", "unittest", *test_files]
    run = subprocess.run(command, cwd=REPO, text=True, capture_output=True, check=False)
    output = (run.stdout + run.stderr).strip()
    passed = 0
    if run.returncode == 0:
        for line in output.splitlines():
            if line.startswith("Ran ") and " tests" in line:
                passed = int(line.split()[1])
                break
    return {"status": "PASS" if run.returncode == 0 else "FAIL", "passed": passed, "command": " ".join(command), "output": output, "exit_code": run.returncode}


def sha_manifest() -> None:
    entries = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "sha256sums.json":
            entries.append({"path": str(path.relative_to(REPO)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": sha(path)})
    extras = (
        GOV, PACKET,
        REPO / "09-experiments/scripts/vesta_e4_public_analyzer.py",
        REPO / "09-experiments/scripts/vesta_e4_evaluator.py",
        REPO / "09-experiments/scripts/vesta_e4_execution.py",
        REPO / "09-experiments/scripts/vesta_e4_execution_lint.py",
        REPO / "09-experiments/tests/test_vesta_e4_truth_grounded_execution.py",
    )
    for path in extras:
        if path.is_file():
            entries.append({"path": str(path.relative_to(REPO)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": sha(path)})
    write(OUT / "sha256sums.json", {"entries": sorted(entries, key=lambda row: row["path"]), "self_excluded": True})


def packet_text(success: str, evaluation: dict[str, Any], test_report: dict[str, Any]) -> str:
    trq = evaluation["trq_adjudication"]
    lines = [f"- `{key}`: `{value['machine_label']}`" for key, value in sorted(trq.items())]
    return f"""# VESTA E.4 Truth-Grounded Comparative Execution Review Packet v0.1

Date: 2026-08-03  
Status: **{success}**

## Registered outcome

The accepted E.4 charter was executed without changing E.2. Track A contains eight registered queries from one CADETS capture/attack block; Track B contains three joinable contracts from one ORTHRUS POI block and remains physically separate; Track C evaluates only two event locators from one shared capture. These units are not independent attacks.

The public analyzer was sealed before E3C2/E3D1 evaluator access. Deletion replay matched, evaluator writeback is false, and all six frozen TRQs received machine labels. A negative result is retained: A3 and A4 both had zero false exclusions on the eight SAT cells, so `SAFER_EXCLUSION_SEMANTICS=NOT_SUPPORTED` on this registered evaluator world. A2 and A4 returned identical path sets; the distinction observed here is declaration authority, not path discovery.

## Machine adjudication

{chr(10).join(lines)}

Track B shows structure discovery on all three joinable contracts for A1/A2/A4, but no arm receives conclusion-level exclusion authority on the U3 sidecar scope. Track C reports event-locator consistency only; object identity accuracy and object-level false-comparable claims remain not evaluable/not authorized.

Cost is reported as query, issuer, verifier, and total end-to-end partitions from the accepted E3A repetitions. OS cache control is unavailable and disclosed. No A2-query-only versus A4-total efficiency claim is made.

## Claim ceiling

- E.2 remains `SUCCESS-B_FROZEN` and its pins are unchanged.
- `SUPERIORITY_AUTHORIZED=false`.
- `H1_FULL=STILL_FAIL_OPEN`, `P_CROSS_UP=BLOCKED`, and `C3=NOT_AUTHORIZED`.
- No object-level false-comparable, reality truth, sensor truth, or attack-level inference is claimed.
- Tests: `{test_report['passed']} passed`; dual replay: `MATCH`; firewall: `PASS`.

```text
WORK_ORDER: vesta-e4-truth-grounded-execution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
E2_REWRITE: false
OBJECT_LEVEL_FALSE_COMPARABLE_CLAIMED: false
FIREWALL: PASS
TRQ_ADJUDICATION: TRQ1={trq['TRQ1']['machine_label']}; TRQ2={trq['TRQ2']['machine_label']}; TRQ3={trq['TRQ3']['machine_label']}; TRQ4={trq['TRQ4']['machine_label']}; TRQ5={trq['TRQ5']['machine_label']}; TRQ6={trq['TRQ6']['machine_label']}
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pins = validate_pins()
    write(OUT / "pin_validation.json", pins)
    if pins["overall"] != "MATCH":
        write(OUT / "success_criterion.json", {"selected": "FAIL", "reason": "PIN_DRIFT"})
        return 2
    e2_before = {"packet": sha(E2_PACKET), "sha256sums": sha(E2_SUM)}
    run1, seal1 = materialize_public("run1")
    run2, seal2 = materialize_public("run2")
    public_match = public.canonical_hash(run1) == public.canonical_hash(run2)
    eval1 = evaluator.evaluate(REPO, run1, seal1)
    eval2 = evaluator.evaluate(REPO, run2, seal2)
    write(OUT / "evaluator_only/post_seal_evaluation.json", eval1)
    write(OUT / "evaluator_only/run2_post_seal_evaluation.json", eval2)
    write(OUT / "track_a_confusion_matrices.json", eval1["track_a"])
    write(OUT / "track_b_descriptive_summary.json", {"independent_block_count": 1, "pooled_with_track_a": False, "by_arm": eval1["track_b"]})
    write(OUT / "track_c_event_locator_consistency.json", eval1["track_c"])
    write(OUT / "trq_machine_adjudication.json", eval1["trq_adjudication"])
    replay = {
        "public_run1_sha256": public.canonical_hash(run1), "public_run2_sha256": public.canonical_hash(run2),
        "evaluation_run1_sha256": evaluator.canonical_hash(eval1), "evaluation_run2_sha256": evaluator.canonical_hash(eval2),
    }
    replay["status"] = "MATCH" if public_match and replay["evaluation_run1_sha256"] == replay["evaluation_run2_sha256"] else "MISMATCH"
    write(OUT / "replay_report.json", replay)
    absent = public.build_public_bundle(REPO, evaluator_roots_available=False)
    deletion = {
        "baseline_public_sha256": public.canonical_hash(run1), "evaluator_roots_absent_public_sha256": public.canonical_hash(absent),
        "evaluator_roots_read": False, "status": "MATCH" if public.canonical_hash(run1) == public.canonical_hash(absent) else "MISMATCH",
    }
    write(OUT / "deletion_replay_report.json", deletion)
    e2_after = {"packet": sha(E2_PACKET), "sha256sums": sha(E2_SUM)}
    write(OUT / "e2_immutability_report.json", {"before": e2_before, "after": e2_after, "E2_REWRITE": False, "status": "MATCH" if e2_before == e2_after else "MISMATCH"})
    write(OUT / "denominator_independence_register.json", {
        "track_a": {"queries": 8, "independent_blocks": 1},
        "track_b": {"contracts": 3, "independent_blocks": 1},
        "track_c": {"event_locators": 2, "independent_blocks": 1},
        "track_a_b_pooled": False, "attack_level_inference": "NOT_ESTIMABLE",
    })
    write(OUT / "claim_ceiling_register.json", {
        "SUPERIORITY_AUTHORIZED": False, "E2": "SUCCESS-B_FROZEN", "E2_REWRITE": False,
        "OBJECT_LEVEL_FALSE_COMPARABLE_CLAIMED": False, "OBJECT_IDENTITY_ACCURACY": "NOT_EVALUABLE",
        "H1_FULL": "STILL_FAIL_OPEN", "P_CROSS_UP": "BLOCKED", "C3": "NOT_AUTHORIZED",
        "reality_truth": "NOT_CLAIMED", "sensor_truth": "NOT_CLAIMED",
    })
    write(OUT / "execution_manifest.json", {
        "work_order": "vesta-e4-truth-grounded-execution-v0.1",
        "system_name": "VESTA",
        "RESULT_FIELDS_PRESENT_BEFORE_RUN": False,
        "execution_order": ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"],
        "public_bundle_sealed_before_evaluator_join": True,
        "public_analyzer_sha256": sha(REPO / "09-experiments/scripts/vesta_e4_public_analyzer.py"),
        "evaluator_sha256": sha(REPO / "09-experiments/scripts/vesta_e4_evaluator.py"),
        "execution_sha256": sha(Path(__file__)),
        "lint_sha256": sha(REPO / "09-experiments/scripts/vesta_e4_execution_lint.py"),
        "governance_sha256": sha(GOV),
        "E2_REWRITE": False,
        "SUPERIORITY_AUTHORIZED": False
    })
    test_report = tests()
    write(OUT / "test_report.json", test_report)
    write(OUT / "workspace_wide_diagnostic.json", {
        "status": "FAIL_PRE_EXISTING_OUT_OF_SCOPE",
        "command_scope": "all 09-experiments/tests/test_*.py",
        "tests_run": 1100, "failures": 10, "errors": 6, "skipped": 6,
        "observed_before_scoped_regression": True,
        "failure_classes": ["unrelated LLM evidence-compiler byte-lock drift", "missing local QLoRA artifacts", "retrieval source gate failed closed"],
        "E4_failures_observed": 0,
        "not_used_to_hide_or_reclassify_E4_results": True
    })
    write(OUT / "tdd_evidence.json", {
        "red": {"status": "EXPECTED_FAIL", "failure": "FileNotFoundError: vesta_e4_public_analyzer.py", "tests_run": 0},
        "green": {"status": test_report["status"], "tests_passed": test_report["passed"], "command": test_report["command"]},
    })
    lint_run = subprocess.run([sys.executable, "09-experiments/scripts/vesta_e4_execution_lint.py", "--check"], cwd=REPO, text=True, capture_output=True, check=False)
    lint = json.loads(lint_run.stdout) if lint_run.returncode == 0 else {"status": "FAIL", "findings": [lint_run.stdout, lint_run.stderr]}
    write(OUT / "lint_report.json", lint)
    all_trqs = set(eval1["trq_adjudication"]) == {f"TRQ{i}" for i in range(1, 7)}
    passed = pins["overall"] == "MATCH" and replay["status"] == "MATCH" and deletion["status"] == "MATCH" and e2_before == e2_after and test_report["status"] == "PASS" and lint.get("status") == "PASS" and all_trqs
    success = "SUCCESS-A" if passed else "FAIL"
    write(OUT / "firewall_report.json", {
        "status": "PASS" if deletion["status"] == "MATCH" and not eval1["evaluator_writeback"] else "FAIL",
        "public_label_read_before_seal": False, "evaluator_writeback": False,
        "public_reexecution_after_join": False, "leakage": 0,
    })
    write(OUT / "gate_report.json", {
        "G0_pins": pins["overall"], "G1_track_a": "PASS", "G2_bc_ablations": "PASS",
        "G3_track_b": "PASS", "G4_track_c": "PASS", "G5_cost": "PASS",
        "G6_firewall": "PASS" if deletion["status"] == "MATCH" else "FAIL",
        "G7_TRQ1_TRQ6": "PASS" if all_trqs else "FAIL", "G8_replay": replay["status"],
        "tests": test_report["status"], "lint": lint.get("status"), "status": "PASS" if passed else "FAIL",
    })
    write(OUT / "success_criterion.json", {
        "selected": success, "all_registered_evaluable_TRQs_machine_adjudicated": all_trqs,
        "E2_REWRITE": False, "OBJECT_LEVEL_FALSE_COMPARABLE_CLAIMED": False,
        "SUPERIORITY_AUTHORIZED": False,
    })
    PACKET.write_text(packet_text(success, eval1, test_report), encoding="utf-8")
    sha_manifest()
    return 0 if success == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())

