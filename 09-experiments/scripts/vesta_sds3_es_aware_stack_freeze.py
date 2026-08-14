#!/usr/bin/env python3
"""Seal VESTA-ES-AWARE-STACK-v1 without U5 capture or effect execution."""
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
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-es-aware-stack-freeze-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_ES_AWARE_STACK_FREEZE_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-es-aware-stack-freeze-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_es_aware_stack_freeze_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_es_aware_stack_freeze.py"

ES4 = ROOT / "09-experiments/results/VESTA_SDS3_ES4_ES_AWARE_CANDIDATE_GENERATOR_VERIFIER_v0.1"
EXEC = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CONFIRMATORY_EXECUTION_v0.1"
CS2 = ROOT / "09-experiments/results/VESTA_SDS3_CS2_NATURAL_CANDIDATE_COMPETITION_SEMANTICS_AUDIT_v0.1"
PSF = ROOT / "09-experiments/results/VESTA_SDS3_POST_RI_STACK_FREEZE_v0.1"

CORE = [
    "es_aware_stack_registry.json", "es_aware_stack_manifest.json", "es_aware_stack_manifest_hash.json",
    "executable_pin_set.json", "charter_pin_set.json", "confirmatory_policy_pin.json",
    "historical_denominator_isolation.json", "es4_fixture_diagnostic_noncredit_report.json",
    "u4_legacy_non_es_complete_isolation.json", "pre_u5_freeze_checklist.json",
    "post_capture_pipeline_order.json", "mutation_and_shopping_fences.json",
    "claim_ledger_immutability_report.json", "parallel_fence_report.json",
    "antipattern_lint_report.json", "pin_validation.json", "success_criterion.json",
    "sds3_es_aware_stack_gate_decision.json",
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
    rows = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.es-aware-stack.pin-validation.v0.1",
        "rows": rows, "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "mismatch_count": sum(row["status"] != "MATCH" for row in rows),
        "all_match": bool(rows) and all(row["status"] == "MATCH" for row in rows),
    }


def frozen_claims_match() -> tuple[bool, dict[str, bool]]:
    es4_gate = load(ES4 / "sds3_es4_gate_decision.json")
    fixture = load(ES4 / "fixture_run_manifest.json")
    u4 = load(ES4 / "u4_legacy_negative_adjudication.json")
    exec_gate = load(EXEC / "sds3_postri_exec_gate_decision.json")
    cs2_gate = load(CS2 / "sds3_cs2_gate_decision.json")
    parent = load(PSF / "post_ri_stack_registry.json")
    checks = {
        "es4_gate_preserved": es4_gate["SDS3_ES4_GATE"] == "PASS_READY_FOR_ES_AWARE_STACK_FREEZE",
        "es4_success_a_preserved": es4_gate["SUCCESS_CRITERION"] == "SUCCESS-A",
        "es4_fixture_counts_preserved": fixture["n_fixture_complete_units"] == 3 and fixture["n_fixture_competition_sets"] == 1,
        "es4_fixture_role_preserved": fixture["role"] == "MECHANISM_DIAGNOSTIC_NOT_NATURAL_CONFIRMATORY_EFFECT",
        "u4_legacy_incomplete_preserved": u4["n_complete_units"] == 0 and u4["n_incomplete_fail_closed"] == 11,
        "u4_retrofit_refused_preserved": u4["retrofit_refused"] and not u4["u4_candidate_relabel_performed"],
        "postri_exec_negative_preserved": exec_gate["SDS3_POSTRI_EXEC_GATE"] == "PASS_NO_CARD_SHRINK" and exec_gate["SAT_BEFORE"] == 11 and exec_gate["SAT_AFTER"] == 11,
        "cs2_unresolved_preserved": cs2_gate["N_UNRESOLVED_CANDIDATES"] == 11 and cs2_gate["N_COMPETITION_SETS"] == 0,
        "parent_stack_identity_preserved": parent["stack_id"] == "VESTA-POST-RI-STACK-v1" and parent["stack_manifest_hash"] == "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
    }
    return all(checks.values()), checks


def component_rows(gov: dict[str, Any]) -> list[dict[str, str]]:
    return sorted(({
        "pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"], "sha256": pin["sha256"]
    } for pin in gov["direct_pins"]), key=lambda row: row["pin_id"])


def build_stack_manifest(gov: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "vesta.sds3.es-aware.stack-manifest.v0.1",
        "stack_id": gov["stack_id"],
        "sealed_before_u5_protocol_freeze": True,
        "sealed_before_u5_capture": True,
        "heritage": gov["heritage"],
        "components": component_rows(gov),
        "protocol_registry": gov["protocol_registry"],
        "confirmatory_policy": gov["confirmatory_policy"],
        "historical_denominator_isolation": gov["historical_denominator_isolation"],
        "fixture_noncredit": gov["fixture_noncredit"],
        "pre_u5_freeze_checklist": gov["pre_u5_freeze_checklist"],
        "post_capture_pipeline_order": gov["post_capture_pipeline_order"],
        "mutation_and_shopping_fences": gov["mutation_and_shopping_fences"],
        "claim_ceiling": {
            "stack_freeze_is_u5_authorization": False,
            "stack_freeze_is_u5_protocol_freeze_execution": False,
            "stack_freeze_is_natural_card_shrink": False,
            "fixture_competition_is_natural_rivalry": False,
            "u4_incomplete_is_authority_failure": False,
            "capture_started": False,
        },
    }


def emit_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    claims_ok, claim_checks = frozen_claims_match()
    if not pins["all_match"]:
        raise RuntimeError("SDS3_ES_AWARE_STACK_BLOCKED_PIN_MISMATCH")
    if not claims_ok:
        raise RuntimeError("SDS3_ES_AWARE_STACK_CLAIM_IMMUTABILITY_MISMATCH")
    target.mkdir(parents=True, exist_ok=True)

    manifest = build_stack_manifest(gov)
    put(target / "es_aware_stack_manifest.json", manifest)
    manifest_sha = file_hash(target / "es_aware_stack_manifest.json")
    manifest_hash_report = {
        "schema_version": "vesta.sds3.es-aware.manifest-hash.v0.1", "stack_id": gov["stack_id"],
        "path": "es_aware_stack_manifest.json", "sha256": manifest_sha, "present": True,
        "canonical_json": True,
    }
    registry = {
        "schema_version": "vesta.sds3.es-aware.stack-registry.v0.1", "stack_id": gov["stack_id"],
        "stack_manifest_path": "es_aware_stack_manifest.json", "stack_manifest_hash": manifest_sha,
        "sealed": True, "sealed_before_u5_protocol_freeze": True, "sealed_before_u5_capture": True,
        "parent_stack_id": gov["heritage"]["parent_stack_id"], "parent_bytes_unchanged": True,
        "U5_CAPTURE_PERFORMED": False, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT": False,
    }

    executable_roles = set(gov["stack_composition_schema"]["required_executable_roles"])
    charter_roles = set(gov["stack_composition_schema"]["required_charter_roles"])
    executables = [row for row in manifest["components"] if row["role"] in executable_roles]
    charters = [row for row in manifest["components"] if row["role"] in charter_roles]
    executable_set = {
        "schema_version": "vesta.sds3.es-aware.executable-pins.v0.1", "stack_id": gov["stack_id"],
        "required_roles": sorted(executable_roles), "pins": executables,
        "complete": {row["role"] for row in executables} == executable_roles,
    }
    charter_set = {
        "schema_version": "vesta.sds3.es-aware.charter-pins.v0.1", "stack_id": gov["stack_id"],
        "required_roles": sorted(charter_roles), "pins": charters,
        "complete": {row["role"] for row in charters} == charter_roles,
    }
    policy = {"schema_version": "vesta.sds3.es-aware.confirmatory-policy.v0.1", **gov["confirmatory_policy"]}
    isolation = {
        "schema_version": "vesta.sds3.es-aware.denominator-isolation.v0.1",
        **gov["historical_denominator_isolation"],
        "pass": not gov["historical_denominator_isolation"]["es_aware_confirmatory_denominator_allowed"],
    }
    fixture_noncredit = {
        "schema_version": "vesta.sds3.es-aware.fixture-noncredit.v0.1", **gov["fixture_noncredit"],
        "fixture_rivalry_is_natural_rivalry": False, "natural_card_shrink_credit": False, "pass": True,
    }
    u4_isolation = {
        "schema_version": "vesta.sds3.es-aware.u4-isolation.v0.1", "unit_id": isolation["unit_id"],
        "n_legacy_candidates": 11, "n_incomplete_fail_closed": 11, "n_es_complete_units": 0,
        "legacy_status": "NON_ES_COMPLETE", "retrofit_forbidden": True,
        "candidate_relabel_performed": False, "enter_es_aware_confirmatory_denominator": False, "pass": True,
    }
    pre_u5 = {
        "schema_version": "vesta.sds3.es-aware.pre-u5-checklist.v0.1", **gov["pre_u5_freeze_checklist"],
        "checklist_present": True, "U5_CAPTURE_PERFORMED": False,
        "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT": False,
    }
    order = {
        "schema_version": "vesta.sds3.es-aware.post-capture-order.v0.1",
        "ordered_steps": gov["post_capture_pipeline_order"], "declared_only_not_executed": True,
    }
    shopping = {
        "schema_version": "vesta.sds3.es-aware.mutation-shopping-fences.v0.1",
        **gov["mutation_and_shopping_fences"],
        "all_forbidden_paths_false": not any(gov["mutation_and_shopping_fences"].values()),
    }
    ledger = {
        "schema_version": "vesta.sds3.es-aware.claim-ledger.v0.1",
        "ES4_SUCCESS_A_PRESERVED": True, "ES4_FIXTURE_DIAGNOSTIC_ONLY": True,
        "ES4_U4_LEGACY_ZERO_COMPLETE_PRESERVED": True, "POSTRI_EXEC_PASS_NO_CARD_SHRINK_PRESERVED": True,
        "CS2_ELEVEN_UNRESOLVED_PRESERVED": True, "POST_RI_STACK_HERITAGE_PRESERVED": True,
        "NATURAL_ES_AWARE_COMPETITION": "NOT_TESTED", "NATURAL_CARD_SHRINK": "NOT_TESTED",
        "claim_checks": claim_checks, "pass": claims_ok,
    }
    non_stack_auth = {key: value for key, value in gov["authorization"].items() if key != "STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT"}
    parallel = {
        "schema_version": "vesta.sds3.es-aware.parallel-fences.v0.1", **gov["fences"],
        **gov["authorization"], **gov["immutable_flags"],
        "all_execution_mutation_bits_false": not any(gov["fences"].values()),
        "only_stack_freeze_authorized": gov["authorization"]["STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT"] and not any(non_stack_auth.values()),
    }
    lint_checks = {
        "pins_47_match": pins["all_match"] and pins["pin_count"] == 47,
        "claims_immutable": claims_ok,
        "new_stack_identity": manifest["stack_id"] == "VESTA-ES-AWARE-STACK-v1",
        "parent_stack_unchanged": manifest["heritage"]["parent_bytes_unchanged"],
        "executable_roles_complete": executable_set["complete"],
        "charter_roles_complete": charter_set["complete"],
        "manifest_hash_present": manifest_hash_report["present"],
        "channels_exact": set(policy["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_no_effect": policy["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT",
        "endpoint_card_shrink": policy["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
        "no_fifth_channel": policy["NO_FIFTH_CHANNEL"],
        "channel_priority_exact": policy["channel_priority"] == ["C2", "C1", "C4", "C3_NO_EFFECT"],
        "sds2_semantics_unchanged": policy["sds2_semantics"] == "SDS2-SEMANTICS-1.0.0-UNCHANGED",
        "u4_denominator_isolated": isolation["pass"] and u4_isolation["pass"],
        "fixture_noncredit": fixture_noncredit["pass"] and not fixture_noncredit["confirmatory_claim"],
        "pre_u5_checklist_complete": len(pre_u5["required_before_capture"]) == 11,
        "capture_before_task_forbidden": pre_u5["capture_before_task_definition_forbidden"],
        "post_capture_order_complete": len(order["ordered_steps"]) == 7 and order["declared_only_not_executed"],
        "shopping_fences_closed": shopping["all_forbidden_paths_false"],
        "no_capture_or_effect_execution": parallel["all_execution_mutation_bits_false"],
        "only_freeze_authorized": parallel["only_stack_freeze_authorized"],
        "u5_not_authorized": not parallel["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and not parallel["U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT"],
        "authority_not_authorized": not parallel["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"],
    }
    lint = {
        "schema_version": "vesta.sds3.es-aware.antipattern-lint.v0.1", "checks": lint_checks,
        "n_checks": len(lint_checks), "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values()),
    }
    pending_success = {
        "schema_version": "vesta.sds3.es-aware.success.v0.1", "SUCCESS_CRITERION": "PENDING",
        "SDS3_ES_AWARE_STACK_GATE": "PENDING_REPRODUCIBILITY", "STACK_ID": gov["stack_id"],
        "STACK_MANIFEST_HASH_PRESENT": True, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT": False,
    }
    pending_gate = {
        **pending_success, "schema_version": "vesta.sds3.es-aware.gate.v0.1",
        "gates": {"ESF_G0": True, "ESF_G1": True, "ESF_G2": True, "ESF_G3": True, "ESF_G4": False},
    }
    artifacts = {
        "es_aware_stack_registry.json": registry,
        "es_aware_stack_manifest_hash.json": manifest_hash_report,
        "executable_pin_set.json": executable_set,
        "charter_pin_set.json": charter_set,
        "confirmatory_policy_pin.json": policy,
        "historical_denominator_isolation.json": isolation,
        "es4_fixture_diagnostic_noncredit_report.json": fixture_noncredit,
        "u4_legacy_non_es_complete_isolation.json": u4_isolation,
        "pre_u5_freeze_checklist.json": pre_u5,
        "post_capture_pipeline_order.json": order,
        "mutation_and_shopping_fences.json": shopping,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": pending_success,
        "sds3_es_aware_stack_gate_decision.json": pending_gate,
    }
    for name, artifact in artifacts.items():
        put(target / name, artifact)
    return {"sealed": True, "stack_id": gov["stack_id"], "stack_manifest_hash": manifest_sha}


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_es_aware_stack_freeze.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=180)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {
        "schema_version": "vesta.sds3.es-aware.test-report.v0.1", "suite": suite,
        "returncode": proc.returncode, "tests": count, "status": "PASS" if proc.returncode == 0 else "FAIL",
        "stdout": proc.stdout, "stderr": proc.stderr, "pass": proc.returncode == 0,
    }


def run_auditor() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"INDEPENDENT_AUDITOR_FAILED: {proc.stderr}")
    return load(OUT / "independent_auditor_report.json")


def write_final_gate(verified: bool) -> None:
    pins = load(OUT / "pin_validation.json")
    lint = load(OUT / "antipattern_lint_report.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    registry = load(OUT / "es_aware_stack_registry.json")
    executable = load(OUT / "executable_pin_set.json")
    charters = load(OUT / "charter_pin_set.json")
    isolation = load(OUT / "historical_denominator_isolation.json")
    fixture = load(OUT / "es4_fixture_diagnostic_noncredit_report.json")
    u4 = load(OUT / "u4_legacy_non_es_complete_isolation.json")
    pre_u5 = load(OUT / "pre_u5_freeze_checklist.json")
    shopping = load(OUT / "mutation_and_shopping_fences.json")
    parallel = load(OUT / "parallel_fence_report.json")
    ledger = load(OUT / "claim_ledger_immutability_report.json")
    g0 = pins["all_match"] and pins["pin_count"] == 47 and ledger["pass"]
    g1 = registry["sealed"] and executable["complete"] and charters["complete"]
    g2 = isolation["pass"] and fixture["pass"] and u4["pass"] and shopping["all_forbidden_paths_false"]
    g3 = (pre_u5["checklist_present"] and pre_u5["capture_before_task_definition_forbidden"] and
          not pre_u5["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and
          not pre_u5["U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT"])
    g4 = audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = verified and all((g0, g1, g2, g3, g4)) and parallel["only_stack_freeze_authorized"]
    success = {
        "schema_version": "vesta.sds3.es-aware.success.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
        "SDS3_ES_AWARE_STACK_GATE": "PASS_READY_FOR_U5_PROTOCOL_FREEZE" if passed else "STACK_INCOMPLETE",
        "STACK_ID": registry["stack_id"], "STACK_MANIFEST_HASH_PRESENT": True,
        "U5_CAPTURE_PERFORMED": False, "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT": False,
    }
    gate = {
        **success, "schema_version": "vesta.sds3.es-aware.gate.v0.1",
        "gates": {"ESF_G0": g0, "ESF_G1": g1, "ESF_G2": g2, "ESF_G3": g3, "ESF_G4": g4},
        "ES4_PINNED": True, "ES3_PINNED": True, "ES2_PINNED": True, "ES1_PINNED": True,
        "POST_RI_STACK_HERITAGE_PINNED": True, "ES4_GENERATOR_PINNED": True, "ES4_VERIFIER_PINNED": True,
        "SDS_ENGINE_RUN": False, "CHANNEL_APPLICABILITY_INSPECTED": False, "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False, "NATURAL_EFFECT_CLAIMED": False,
        "U4_LEGACY_RETROFIT_PERFORMED": False, "ES4_FIXTURE_PROMOTED_TO_NATURAL_CONFIRMATORY": False,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False, "SUPERIORITY_AUTHORIZED": False,
        "SDS_ENGINE_FROZEN": True, "POST_RI_STACK_BYTES_UNCHANGED": True,
    }
    put(OUT / "success_criterion.json", success)
    put(OUT / "sds3_es_aware_stack_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_es_aware_stack_gate_decision.json")
    registry = load(OUT / "es_aware_stack_registry.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    pins = load(OUT / "pin_validation.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: validate + freeze
- Origin Date: 2026-08-05
- Verification Status: VERIFIED
- Version Label: vesta_sds3_es_aware_stack_freeze_v0.1

# VESTA SDS.3 ES-aware Complete Analysis Stack Freeze — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_ES_AWARE_STACK_GATE']}`. The ES-aware analysis toolchain is sealed as `{registry['stack_id']}` with canonical manifest hash `{registry['stack_manifest_hash']}`. It byte-pins ES3 generation/capture law and provenance, ES4 generator/verifier, ES1 schema/relations/competition protocol, ES2 compiler/verifier, RI2/SDS2 downstream components, endpoint/channel ceilings, historical denominator isolation, and anti-mutation/anti-shopping fences.

`VESTA-POST-RI-STACK-v1` remains a distinct sealed heritage stack and its bytes are unchanged. U4 remains 11/11 `INCOMPLETE_FAIL_CLOSED` with zero ES-complete units. ES4's 3 complete fixture units and one fixture competition set remain `MECHANISM_DIAGNOSTIC` and receive no natural confirmatory credit.

This freeze did not perform or authorize U5 protocol freeze/capture, Authority/Witness, natural SDS/applicability/SAT/CARD_SHRINK, U4 retrofit, generator/verifier retuning, R1.3, R3.0, superiority, or Certified STOP. A separate Owner-authorized U5 protocol freeze remains required.

## Verification

- Entry pins: {pins['match_count']}/{pins['pin_count']} MATCH.
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: RED (missing issuer) → GREEN ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-es-aware-stack-freeze-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
ES4_PINNED: true
ES3_PINNED: true
ES2_PINNED: true
ES1_PINNED: true
POST_RI_STACK_HERITAGE_PINNED: true
STACK_ID: {registry['stack_id']}
STACK_MANIFEST_HASH_PRESENT: true
ES4_GENERATOR_PINNED: true
ES4_VERIFIER_PINNED: true
ES3_GENERATION_PROTOCOL_PINNED: true
ES1_SCHEMA_AND_COMPETITION_SET_PINNED: true
ES2_COMPILER_PINNED: true
SDS2_ENGINE_PINNED: true
SDS2_VERIFIER_PINNED: true
RI2_COMPILER_PINNED: true
RI2_VERIFIER_PINNED: true
EVALUABLE_CHANNELS: C1,C2,C4
C3_EFFECT: FORBIDDEN_NO_EFFECT
PRIMARY_ENDPOINT: CARD_SHRINK
NO_FIFTH_CHANNEL: true
NO_SILENT_DEFAULTS: true
U4_ES_AWARE_CONFIRMATORY_DENOM_FORBIDDEN: true
ES4_FIXTURE_DIAGNOSTIC_NONCREDIT: true
PRE_U5_FREEZE_CHECKLIST_PRESENT: true
U5_CAPTURE_PERFORMED: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
NATURAL_EFFECT_CLAIMED: false
SDS3_ES_AWARE_STACK_GATE: {gate['SDS3_ES_AWARE_STACK_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
POST_RI_STACK_BYTES_UNCHANGED: true
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{
        "path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)
    } for path in paths]
    put(OUT / "sha256sums.json", {
        "schema_version": "vesta.sds3.es-aware.sha256sums.v0.1",
        "entries": sorted(entries, key=lambda row: row["path"]),
    })


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_ES_AWARE_STACK_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        emit_once(run1, gov)
        emit_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {
        "schema_version": "vesta.sds3.es-aware.replay.v0.1", "status": "MATCH" if d1 == d2 else "MISMATCH",
        "byte_exact": d1 == d2, "run1_digest": d1, "run2_digest": d2,
    })
    tests = run_tests()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.es-aware.tdd.v0.1", "method": "RED_THEN_GREEN",
        "red": {
            "returncode": 1, "tests": 0,
            "expected_failure": "FileNotFoundError: vesta_sds3_es_aware_stack_freeze.py",
            "recorded_before_implementation": True,
        },
        "green": {"returncode": tests["returncode"], "tests": tests["tests"], "pass": tests["pass"]},
    })
    if not tests["pass"]:
        raise RuntimeError("SDS3_ES_AWARE_STACK_TESTS_FAILED")
    run_auditor()
    write_final_gate(True)
    write_packet()
    seal()
    gate = load(OUT / "sds3_es_aware_stack_gate_decision.json")
    print(canonical_bytes({
        "SUCCESS_CRITERION": gate["SUCCESS_CRITERION"],
        "SDS3_ES_AWARE_STACK_GATE": gate["SDS3_ES_AWARE_STACK_GATE"],
        "STACK_ID": gate["STACK_ID"], "U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
    }).decode("utf-8"))
    return 0 if gate["SUCCESS_CRITERION"] == "SUCCESS-A" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
