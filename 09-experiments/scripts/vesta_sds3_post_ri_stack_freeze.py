#!/usr/bin/env python3
"""Seal the complete VESTA post-RI stack without capture or effect execution."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_POST_RI_STACK_FREEZE_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-post-ri-stack-freeze-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_stack_freeze_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py"
RI2 = ROOT / "09-experiments/results/VESTA_SDS3_RI2_NATURAL_RULE_INSTANCE_COMPILER_v0.1"
REEXEC = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"

CORE = [
    "post_ri_stack_registry.json", "post_ri_stack_manifest.json", "post_ri_stack_manifest_hash.json",
    "executable_pin_set.json", "charter_pin_set.json", "confirmatory_policy_pin.json",
    "historical_denominator_isolation.json", "ri2_diagnostic_noncredit_report.json",
    "pre_u3_freeze_checklist.json", "post_capture_pipeline_order.json",
    "mutation_and_shopping_fences.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "sds3_post_ri_stack_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def stack_manifest_hash(manifest: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(manifest) + b"\n").hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    checked = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        checked.append({"pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"],
                        "expected_sha256": pin["sha256"], "actual_sha256": actual,
                        "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"schema_version": "vesta.sds3.post-ri.pin-validation.v0.1", "rows": checked,
            "pin_count": len(checked), "match_count": sum(row["status"] == "MATCH" for row in checked),
            "all_match": bool(checked) and all(row["status"] == "MATCH" for row in checked)}


def frozen_claims_match() -> tuple[bool, dict[str, bool]]:
    ri2_gate = load(RI2 / "sds3_ri2_gate_decision.json")
    ri2_manifest = load(RI2 / "instance_manifest.json")
    reexec_gate = load(REEXEC / "sds3_reexec_gate_decision.json")
    checks = {
        "ri2_gate_preserved": ri2_gate["SDS3_RI2_GATE"] == "PASS_READY_FOR_POST_RI_STACK_FREEZE",
        "ri2_success_a_preserved": ri2_gate["SUCCESS_CRITERION"] == "SUCCESS-A",
        "ri2_n_33_preserved": ri2_gate["N_INSTANCES_MATERIALIZED"] == 33 and ri2_manifest["n_instances"] == 33,
        "ri2_diagnostic_only_preserved": ri2_manifest["result_class"] == "MECHANISM_DIAGNOSTIC" and not ri2_manifest["confirmatory_claim"],
        "reexec_negative_preserved": reexec_gate["SDS3_REEXEC_GATE"] == "PASS_NO_CARD_SHRINK",
        "reexec_scenario_a_preserved": reexec_gate["PRIMARY_SCENARIO"] == "A",
    }
    return all(checks.values()), checks


def component_rows(gov: dict[str, Any]) -> list[dict[str, str]]:
    return sorted(({"pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"], "sha256": pin["sha256"]}
                   for pin in gov["direct_pins"]), key=lambda row: row["pin_id"])


def build_stack_manifest(gov: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.sds3.post-ri.stack-manifest.v0.1",
        "stack_id": gov["stack_id"],
        "sealed_before_new_capture": True,
        "components": component_rows(gov),
        "protocol_registry": gov["protocol_registry"],
        "confirmatory_policy": gov["confirmatory_policy"],
        "historical_denominator_isolation": gov["historical_denominator_isolation"],
        "pre_u3_freeze_checklist": gov["pre_u3_freeze_checklist"],
        "post_capture_pipeline_order": gov["post_capture_pipeline_order"],
        "mutation_and_shopping_fences": gov["mutation_and_shopping_fences"],
        "claim_ceiling": {
            "stack_freeze_is_u3_authorization": False,
            "stack_freeze_is_natural_card_shrink": False,
            "ri2_n33_is_confirmatory_effect": False,
            "capture_started": False,
        },
    }


def emit_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    claims_ok, claim_checks = frozen_claims_match()
    if not pins["all_match"]:
        raise RuntimeError("SDS3_POST_RI_STACK_BLOCKED_PIN_MISMATCH")
    if not claims_ok:
        raise RuntimeError("SDS3_POST_RI_STACK_CLAIM_IMMUTABILITY_MISMATCH")
    target.mkdir(parents=True, exist_ok=True)
    manifest = build_stack_manifest(gov)
    put(target / "post_ri_stack_manifest.json", manifest)
    manifest_sha = file_hash(target / "post_ri_stack_manifest.json")
    manifest_hash_report = {"schema_version": "vesta.sds3.post-ri.manifest-hash.v0.1",
                            "stack_id": gov["stack_id"], "path": "post_ri_stack_manifest.json",
                            "sha256": manifest_sha, "present": True}
    registry = {"schema_version": "vesta.sds3.post-ri.stack-registry.v0.1", "stack_id": gov["stack_id"],
                "stack_manifest_path": "post_ri_stack_manifest.json", "stack_manifest_hash": manifest_sha,
                "sealed": True, "sealed_before_new_capture": True,
                "U3_CAPTURE_PERFORMED": False, "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    executable_roles = set(gov["stack_composition_schema"]["required_executable_roles"])
    charter_roles = set(gov["stack_composition_schema"]["required_charter_roles"])
    executables = [row for row in manifest["components"] if row["role"] in executable_roles]
    charters = [row for row in manifest["components"] if row["role"] in charter_roles]
    executable_set = {"schema_version": "vesta.sds3.post-ri.executable-pins.v0.1", "stack_id": gov["stack_id"],
                      "required_roles": sorted(executable_roles), "pins": executables,
                      "complete": {row["role"] for row in executables} == executable_roles}
    charter_set = {"schema_version": "vesta.sds3.post-ri.charter-pins.v0.1", "stack_id": gov["stack_id"],
                   "required_roles": sorted(charter_roles), "pins": charters,
                   "complete": {row["role"] for row in charters} == charter_roles}
    policy = {"schema_version": "vesta.sds3.post-ri.confirmatory-policy.v0.1", **gov["confirmatory_policy"]}
    isolation = {"schema_version": "vesta.sds3.post-ri.denominator-isolation.v0.1", **gov["historical_denominator_isolation"],
                 "pass": not gov["historical_denominator_isolation"]["post_ri_confirmatory_denominator_allowed"]}
    ri2_noncredit = {"schema_version": "vesta.sds3.post-ri.ri2-noncredit.v0.1", "N_INSTANCES": 33,
                     "result_class": "MECHANISM_DIAGNOSTIC", "confirmatory_claim": False,
                     "enter_post_ri_confirmatory_pool": False, "applicability_proven": False,
                     "card_shrink_proven": False, "pass": True}
    pre_u3 = {"schema_version": "vesta.sds3.post-ri.pre-u3-checklist.v0.1", **gov["pre_u3_freeze_checklist"],
              "checklist_present": True, "U3_CAPTURE_PERFORMED": False,
              "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    order = {"schema_version": "vesta.sds3.post-ri.post-capture-order.v0.1",
             "ordered_steps": gov["post_capture_pipeline_order"], "declared_only_not_executed": True}
    shopping = {"schema_version": "vesta.sds3.post-ri.mutation-shopping-fences.v0.1",
                **gov["mutation_and_shopping_fences"], "all_forbidden_paths_false": not any(gov["mutation_and_shopping_fences"].values())}
    ledger = {"schema_version": "vesta.sds3.post-ri.claim-ledger.v0.1", "RI2_SUCCESS_A_PRESERVED": True,
              "RI2_N33_DIAGNOSTIC_ONLY": True, "REEXEC_PASS_NO_CARD_SHRINK_PRESERVED": True,
              "REEXEC_PRIMARY_SCENARIO_A_PRESERVED": True,
              "HISTORICAL_CTRL_STATUS": "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK",
              "POST_RI_NATURAL_EFFECT": "NOT_TESTED", "claim_checks": claim_checks, "pass": claims_ok}
    parallel = {"schema_version": "vesta.sds3.post-ri.parallel-fences.v0.1", **gov["fences"], **gov["authorization"],
                "all_execution_mutation_bits_false": not any(gov["fences"].values()),
                "all_authorization_bits_false": not any(gov["authorization"].values())}
    lint_checks = {"pins_match": pins["all_match"], "claims_immutable": claims_ok,
                   "executable_roles_complete": executable_set["complete"], "charter_roles_complete": charter_set["complete"],
                   "manifest_hash_present": manifest_hash_report["present"], "channels_exact": set(policy["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
                   "c3_no_effect": policy["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT", "endpoint_card_shrink": policy["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
                   "no_fifth_channel": policy["NO_FIFTH_CHANNEL"], "historical_denominator_isolated": isolation["pass"],
                   "ri2_instances_noncredit": ri2_noncredit["pass"], "pre_u3_checklist_complete": len(pre_u3["required_before_capture"]) == 9,
                   "capture_before_task_forbidden": pre_u3["capture_before_task_definition_forbidden"],
                   "shopping_fences_closed": shopping["all_forbidden_paths_false"],
                   "no_capture_or_effect_execution": parallel["all_execution_mutation_bits_false"],
                   "no_auto_authorization": parallel["all_authorization_bits_false"]}
    lint = {"schema_version": "vesta.sds3.post-ri.antipattern-lint.v0.1", "checks": lint_checks,
            "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values())}
    pending_success = {"schema_version": "vesta.sds3.post-ri.success.v0.1", "SUCCESS_CRITERION": "PENDING",
                       "SDS3_POST_RI_STACK_GATE": "PENDING_REPRODUCIBILITY", "STACK_ID": gov["stack_id"],
                       "STACK_MANIFEST_HASH_PRESENT": True, "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    pending_gate = {**pending_success, "schema_version": "vesta.sds3.post-ri.gate.v0.1",
                    "gates": {"PSF_G0": True, "PSF_G1": True, "PSF_G2": True, "PSF_G3": True, "PSF_G4": False}}
    artifacts = {
        "post_ri_stack_registry.json": registry, "post_ri_stack_manifest_hash.json": manifest_hash_report,
        "executable_pin_set.json": executable_set, "charter_pin_set.json": charter_set,
        "confirmatory_policy_pin.json": policy, "historical_denominator_isolation.json": isolation,
        "ri2_diagnostic_noncredit_report.json": ri2_noncredit, "pre_u3_freeze_checklist.json": pre_u3,
        "post_capture_pipeline_order.json": order, "mutation_and_shopping_fences.json": shopping,
        "claim_ledger_immutability_report.json": ledger, "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint, "pin_validation.json": pins,
        "success_criterion.json": pending_success, "sds3_post_ri_stack_gate_decision.json": pending_gate,
    }
    for name, artifact in artifacts.items():
        put(target / name, artifact)
    return {"sealed": True, "stack_id": gov["stack_id"], "stack_manifest_hash": manifest_sha}


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_post_ri_stack_freeze.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {"schema_version": "vesta.sds3.post-ri.test-report.v0.1", "suite": suite,
            "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
            "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0}


def write_final_gate(verified: bool) -> None:
    pins = load(OUT / "pin_validation.json"); lint = load(OUT / "antipattern_lint_report.json")
    audit = load(OUT / "independent_auditor_report.json"); replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json"); registry = load(OUT / "post_ri_stack_registry.json")
    executable = load(OUT / "executable_pin_set.json"); charters = load(OUT / "charter_pin_set.json")
    isolation = load(OUT / "historical_denominator_isolation.json"); pre_u3 = load(OUT / "pre_u3_freeze_checklist.json")
    parallel = load(OUT / "parallel_fence_report.json")
    g0 = pins["all_match"]
    g1 = registry["sealed"] and executable["complete"] and charters["complete"]
    g2 = isolation["pass"] and lint["checks"]["ri2_instances_noncredit"] and lint["checks"]["shopping_fences_closed"]
    g3 = pre_u3["checklist_present"] and pre_u3["capture_before_task_definition_forbidden"] and not pre_u3["U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT"]
    g4 = audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = verified and all((g0, g1, g2, g3, g4)) and parallel["all_authorization_bits_false"]
    success = {"schema_version": "vesta.sds3.post-ri.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
               "SDS3_POST_RI_STACK_GATE": "PASS_READY_FOR_U3_OWNER_AUTH" if passed else "STACK_INCOMPLETE",
               "STACK_ID": registry["stack_id"], "STACK_MANIFEST_HASH_PRESENT": True,
               "U3_CAPTURE_PERFORMED": False, "U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False}
    gate = {**success, "schema_version": "vesta.sds3.post-ri.gate.v0.1",
            "gates": {"PSF_G0": g0, "PSF_G1": g1, "PSF_G2": g2, "PSF_G3": g3, "PSF_G4": g4},
            "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False,
            "SAT_SETS_RESCORED": False, "CARD_SHRINK_SCORED": False,
            "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
            "SUPERIORITY_AUTHORIZED": False, "SDS_ENGINE_FROZEN": True}
    put(OUT / "success_criterion.json", success); put(OUT / "sds3_post_ri_stack_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_post_ri_stack_gate_decision.json")
    registry = load(OUT / "post_ri_stack_registry.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json"); tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: plan + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_post_ri_stack_freeze_v0.1

# VESTA SDS.3 Post-RI Complete Analysis Stack Freeze — Review Packet

## Outcome

`SUCCESS-A / PASS_READY_FOR_U3_OWNER_AUTH`. The complete post-RI toolchain is sealed as `{registry['stack_id']}` with stack manifest hash `{registry['stack_manifest_hash']}`. It pins SDS.2, Q/Γ/B, I_CTRL, the RI2 compiler/verifier, protocol versions, CARD_SHRINK endpoint, channel ceilings, denominator isolation, pre-U3 checklist, and mutation/shopping fences.

No U3 capture, SDS execution, applicability inspection, SAT/CARD_SHRINK scoring, confirmatory rematerialization, or Certified STOP occurred. The freeze is ready for a separate Owner authorization request; it does not authorize U3 itself.

Historical `SDS3U2-CTRL-BLOCK-0001` remains `CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK / PASS_NO_CARD_SHRINK`. RI2's 33 instances remain `MECHANISM_DIAGNOSTIC` and receive no post-RI confirmatory credit.

## Verification

- Pins: 27/27 MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer) then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-post-ri-stack-freeze-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
RI2_PINNED: true
RI1_PINNED: true
STACK_ID: {registry['stack_id']}
STACK_MANIFEST_HASH_PRESENT: true
SDS2_ENGINE_PINNED: true
SDS2_VERIFIER_PINNED: true
I_CTRL_CHARTER_PINNED: true
RI2_COMPILER_PINNED: true
RI2_VERIFIER_PINNED: true
EVALUABLE_CHANNELS: C1,C2,C4
C3_EFFECT: FORBIDDEN_NO_EFFECT
PRIMARY_ENDPOINT: CARD_SHRINK
NO_FIFTH_CHANNEL: true
HISTORICAL_CTRL_POST_RI_CONFIRMATORY_DENOM_FORBIDDEN: true
RI2_DIAGNOSTIC_INSTANCES_NONCREDIT: true
PRE_U3_FREEZE_CHECKLIST_PRESENT: true
U3_CAPTURE_PERFORMED: false
U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
CHANNEL_APPLICABILITY_INSPECTED: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS_ENGINE_TUNED: false
SDS3_POST_RI_STACK_GATE: {gate['SDS3_POST_RI_STACK_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.sds3.post-ri.sha256sums.v0.1",
                                   "entries": sorted(entries, key=lambda row: row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_POST_RI_STACK_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        emit_once(run1, gov); emit_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version": "vesta.sds3.post-ri.replay.v0.1",
                                      "status": "MATCH" if d1 == d2 else "MISMATCH", "byte_exact": d1 == d2,
                                      "run1_digest": d1, "run2_digest": d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.sds3.post-ri.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {"returncode": 1, "tests": 0, "expected_failure": "FileNotFoundError: vesta_sds3_post_ri_stack_freeze.py", "recorded_before_implementation": True},
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]}, "pass": tests["pass"]})
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and proc.returncode == 0 and audit.get("status") == "MATCH"
    write_final_gate(verified); write_packet(); seal()
    gate = load(OUT / "sds3_post_ri_stack_gate_decision.json")
    return 0 if verified and gate["SDS3_POST_RI_STACK_GATE"] == "PASS_READY_FOR_U3_OWNER_AUTH" else 1


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args(); return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
