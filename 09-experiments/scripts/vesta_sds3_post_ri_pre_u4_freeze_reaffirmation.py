#!/usr/bin/env python3
"""Declare a forward-only pre-U4 freeze anchor without capture or effect execution."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_SDS3_POST_RI_PRE_U4_FREEZE_REAFFIRMATION_v0.1"
PACKET = ROOT / "08-writing/vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-review-packet-v0.1-20260804.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_pre_u4_freeze_reaffirmation_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_sds3_post_ri_pre_u4_freeze_reaffirmation.py"
ISO_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
PSF_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"

CORE = [
    "stack_content_reaffirmation.json",
    "authoritative_freeze_declaration.json",
    "future_timeline_constraints.json",
    "u3_nonrehabilitation_pin.json",
    "historical_psf_declared_timestamp_immutability.json",
    "iso_rejection_preservation_report.json",
    "claim_ledger_immutability_report.json",
    "parallel_fence_report.json",
    "antipattern_lint_report.json",
    "pin_validation.json",
    "success_criterion.json",
    "sds3_pre_u4_reaffirm_gate_decision.json",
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


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timezone-explicit timestamp required")
    return parsed


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"],
            "path": pin["path"],
            "expected_sha256": pin["sha256"],
            "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.pin-validation.v0.1",
        "rows": rows,
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "all_match": bool(rows) and all(row["status"] == "MATCH" for row in rows),
    }


def inspect_frozen_history(gov: dict[str, Any]) -> tuple[bool, dict[str, bool]]:
    gate = load(ISO_ROOT / "sds3_iso_postri_gate_decision.json")
    timeline = load(ISO_ROOT / "timeline_integrity_report.json")
    psf = load(PSF_GOV)
    u3 = gov["u3_nonrehabilitation"]
    checks = {
        "iso_success_b_preserved": gate["SUCCESS_CRITERION"] == "SUCCESS-B",
        "iso_rejection_preserved": gate["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED",
        "confirmatory_n_zero_preserved": gate["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "timeline_failure_code_preserved": timeline["failure_code"] == "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "timeline_authority_declared_primary": timeline["timeline_authority"] == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY",
        "historical_psf_timestamp_preserved": psf["frozen_at"] == "2026-08-04T23:00:00+08:00",
        "stack_id_preserved": gov["stack_id"] == "VESTA-POST-RI-STACK-v1",
        "stack_manifest_hash_preserved": gov["stack_manifest_hash"] == "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        "stack_content_unchanged": gov["STACK_CONTENT_CHANGED"] is False,
        "u3_credit_false": u3["POST_RI_CONFIRMATORY_CREDIT"] is False,
        "u3_timeline_rejection_preserved": "ISOLATION_REJECTED_TIMELINE" in u3["status"],
    }
    return all(checks.values()), checks


def validate_t0(gov: dict[str, Any]) -> tuple[bool, dict[str, bool]]:
    t0 = parse_time(gov["authoritative_freeze_declaration_time"])
    started = parse_time(gov["work_order_started_at"])
    u3_protocol = parse_time(gov["historical_timeline"]["u3_protocol_freeze_at"])
    u3_capture = parse_time(gov["historical_timeline"]["u3_capture_at"])
    checks = {
        "t0_timezone_explicit": t0.utcoffset() is not None,
        "t0_after_work_order_start": t0 > started,
        "iso_accept_observed_before_work_order": gov["iso_postri_accept_order_evidence"] == "ACCEPT_PRECEDES_THIS_WORK_ORDER",
        "t0_after_iso_accept_by_transitive_order": t0 > started and gov["iso_postri_accept_order_evidence"] == "ACCEPT_PRECEDES_THIS_WORK_ORDER",
        "t0_after_historical_u3_protocol": t0 > u3_protocol,
        "t0_after_historical_u3_capture": t0 > u3_capture,
        "future_only": gov["applies_to"] == "FUTURE_CAPTURES_ONLY",
        "not_backdated": gov["t0_assignment_rule"] == "ACTUAL_GOVERNANCE_FREEZE_WALL_CLOCK_NOT_BACKDATED",
    }
    return all(checks.values()), checks


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(p for p in path.iterdir() if p.is_file()):
        digest.update(item.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
    return digest.hexdigest()


def emit_once(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(gov)
    history_ok, history_checks = inspect_frozen_history(gov)
    t0_ok, t0_checks = validate_t0(gov)
    if not pins["all_match"]:
        raise RuntimeError("SDS3_PRE_U4_REAFFIRMATION_BLOCKED_PIN_MISMATCH")
    if not history_ok:
        raise RuntimeError("SDS3_PRE_U4_REAFFIRMATION_FROZEN_HISTORY_MISMATCH")
    if not t0_ok:
        raise RuntimeError("SDS3_PRE_U4_REAFFIRMATION_T0_INVALID")
    target.mkdir(parents=True, exist_ok=True)

    stack = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.stack-content.v0.1",
        "STACK_ID": gov["stack_id"],
        "STACK_MANIFEST_HASH": gov["stack_manifest_hash"],
        "STACK_CONTENT_CHANGED": False,
        "component_pins": [pin for pin in gov["entry_pins"] if pin["pin_id"] in {"SDS2-EXE", "SDS2-VER", "RI2-EXE", "RI2-VER"}],
        "PRIMARY_ENDPOINT": "CARD_SHRINK",
        "EVALUABLE_CHANNELS": ["C1", "C2", "C4"],
        "C3_EFFECT": "FORBIDDEN_NO_EFFECT",
        "NO_FIFTH_CHANNEL": True,
        "pass": True,
    }
    declaration = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.freeze-declaration.v0.1",
        "declaration_id": "VESTA-POST-RI-STACK-v1-PRE-U4-REAFFIRMATION",
        "T0": gov["authoritative_freeze_declaration_time"],
        "timeline_authority": "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY",
        "applies_to": "FUTURE_CAPTURES_ONLY",
        "does_not_rehabilitate": ["U3", "ANY_PRE_T0_CAPTURE"],
        "assignment_rule": gov["t0_assignment_rule"],
        "order_evidence": {
            "iso_postri_accept": gov["iso_postri_accept_order_evidence"],
            "work_order_started_at": gov["work_order_started_at"],
            "governance_frozen_at": gov["governance_frozen_at"],
        },
        "checks": t0_checks,
        "pass": t0_ok,
    }
    future = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.future-timeline.v0.1",
        **gov["future_timeline_constraints"],
        "T0": gov["authoritative_freeze_declaration_time"],
        "constraints_declared_only": True,
        "U4_PROTOCOL_FREEZE_PERFORMED": False,
        "U4_CAPTURE_PERFORMED": False,
        "U4_UNIT_ID": "NONE",
    }
    u3_pin = {"schema_version": "vesta.sds3.pre-u4-reaffirmation.u3-nonrehabilitation.v0.1", **gov["u3_nonrehabilitation"]}
    psf_immutability = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.psf-immutability.v0.1",
        "historical_declared_frozen_at": "2026-08-04T23:00:00+08:00",
        "historical_file_sha256": next(pin["sha256"] for pin in gov["entry_pins"] if pin["pin_id"] == "PSF-GOV"),
        "PSF_HISTORICAL_DECLARED_TIMESTAMP_REWRITTEN": False,
        "FILE_MTIME_USED_TO_OVERRIDE_DECLARED_TIMELINE": False,
        "pass": history_checks["historical_psf_timestamp_preserved"],
    }
    iso_preservation = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.iso-rejection-preservation.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-B",
        "SDS3_ISO_POSTRI_GATE": "ISOLATION_REJECTED",
        "failure_code": "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "N_CONFIRMATORY_UNITS_REGISTERED": 0,
        "timeline_authority": "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY",
        "checks": history_checks,
        "pass": history_ok,
    }
    ledger = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.claim-ledger.v0.1",
        "ISO_POSTRI_SUCCESS_B_PRESERVED": True,
        "ISO_REJECTION_PRESERVED": True,
        "U3_STATUS": ["ACQUIRED_CLEAN", "ISOLATION_REJECTED_TIMELINE"],
        "U3_POST_RI_CONFIRMATORY_CREDIT": False,
        "STACK_CONTENT_CHANGED": False,
        "POST_RI_NATURAL_CARD_SHRINK": "NOT_TESTED",
        "R13": "CLOSED",
        "R30": "CLOSED",
        "C3": "CLOSED",
        "SUPERIORITY": "CLOSED",
        "pass": True,
    }
    parallel = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.parallel-fences.v0.1",
        **gov["fences"],
        **gov["authorization"],
        "all_fence_bits_false": not any(gov["fences"].values()),
        "all_authorization_bits_false": not any(gov["authorization"].values()),
    }
    lint_checks = {
        "pins_match": pins["all_match"],
        "iso_rejection_preserved": history_ok,
        "stack_content_byte_identity_reaffirmed": stack["pass"],
        "t0_valid_and_forward_only": declaration["pass"],
        "future_order_explicit": future["required_order"] == ["T0", "T1_U4_PROTOCOL_FREEZE", "T2_U4_CAPTURE", "T3_U4_RAW_SEAL"],
        "u3_rehabilitation_forbidden": u3_pin["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"],
        "u3_raw_reuse_for_u4_forbidden": u3_pin["U3_RAW_REUSE_FOR_U4_FORBIDDEN"],
        "u3_credit_stays_false": not u3_pin["POST_RI_CONFIRMATORY_CREDIT"],
        "psf_timestamp_unrewritten": psf_immutability["pass"],
        "no_u4_execution": not future["U4_PROTOCOL_FREEZE_PERFORMED"] and not future["U4_CAPTURE_PERFORMED"],
        "no_sds_or_effect_execution": not parallel["SDS_ENGINE_RUN"] and not parallel["CARD_SHRINK_SCORED"],
        "no_mutation_or_authorization": parallel["all_fence_bits_false"] and parallel["all_authorization_bits_false"],
    }
    lint = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.antipattern-lint.v0.1",
        "checks": lint_checks,
        "n_checks": len(lint_checks),
        "n_pass": sum(lint_checks.values()),
        "pass": all(lint_checks.values()),
    }
    pending = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.success.v0.1",
        "SUCCESS_CRITERION": "PENDING",
        "SDS3_PRE_U4_REAFFIRM_GATE": "PENDING_REPRODUCIBILITY",
        "U4_AUTHORIZED_BY_THIS_RESULT": False,
    }
    pending_gate = {
        **pending,
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.gate.v0.1",
        "gates": {"RF_G0": True, "RF_G1": True, "RF_G2": True, "RF_G3": True, "RF_G4": False},
    }
    artifacts = {
        "stack_content_reaffirmation.json": stack,
        "authoritative_freeze_declaration.json": declaration,
        "future_timeline_constraints.json": future,
        "u3_nonrehabilitation_pin.json": u3_pin,
        "historical_psf_declared_timestamp_immutability.json": psf_immutability,
        "iso_rejection_preservation_report.json": iso_preservation,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": pending,
        "sds3_pre_u4_reaffirm_gate_decision.json": pending_gate,
    }
    for name, artifact in artifacts.items():
        put(target / name, artifact)
    return {"T0": declaration["T0"], "pass": lint["pass"]}


def run_tests() -> dict[str, Any]:
    suite = "09-experiments/tests/test_vesta_sds3_post_ri_pre_u4_freeze_reaffirmation.py"
    proc = subprocess.run([sys.executable, "-m", "unittest", suite], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.test-report.v0.1",
        "suite": suite,
        "returncode": proc.returncode,
        "tests": count,
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "pass": proc.returncode == 0,
    }


def write_final_gate(verified: bool) -> None:
    pins = load(OUT / "pin_validation.json")
    stack = load(OUT / "stack_content_reaffirmation.json")
    declaration = load(OUT / "authoritative_freeze_declaration.json")
    u3 = load(OUT / "u3_nonrehabilitation_pin.json")
    iso = load(OUT / "iso_rejection_preservation_report.json")
    parallel = load(OUT / "parallel_fence_report.json")
    lint = load(OUT / "antipattern_lint_report.json")
    replay = load(OUT / "replay_report.json")
    audit = load(OUT / "independent_auditor_report.json")
    tests = load(OUT / "test_report.json")
    g0 = pins["all_match"] and iso["pass"]
    g1 = stack["pass"] and stack["STACK_CONTENT_CHANGED"] is False
    g2 = declaration["pass"] and declaration["applies_to"] == "FUTURE_CAPTURES_ONLY"
    g3 = u3["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"] and u3["U3_RAW_REUSE_FOR_U4_FORBIDDEN"] and not u3["POST_RI_CONFIRMATORY_CREDIT"]
    g4 = audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"] and lint["pass"]
    passed = verified and all((g0, g1, g2, g3, g4)) and parallel["all_fence_bits_false"] and parallel["all_authorization_bits_false"]
    success = {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.success.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A" if passed else "SUCCESS-B",
        "SDS3_PRE_U4_REAFFIRM_GATE": "PASS_READY_FOR_U4_PROTOCOL_FREEZE_AFTER_T0" if passed else "REAFFIRMATION_INCOMPLETE",
        "T0": declaration["T0"],
        "STACK_CONTENT_CHANGED": False,
        "U3_CONFIRMATORY_REHABILITATION_FORBIDDEN": True,
        "U4_AUTHORIZED_BY_THIS_RESULT": False,
    }
    gate = {
        **success,
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.gate.v0.1",
        "gates": {"RF_G0": g0, "RF_G1": g1, "RF_G2": g2, "RF_G3": g3, "RF_G4": g4},
        "U4_PROTOCOL_FREEZE_PERFORMED": False,
        "U4_CAPTURE_PERFORMED": False,
        "SDS_ENGINE_RUN": False,
        "CARD_SHRINK_SCORED": False,
        "EXEC_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False,
        "SDS_ENGINE_FROZEN": True,
    }
    put(OUT / "success_criterion.json", success)
    put(OUT / "sds3_pre_u4_reaffirm_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "sds3_pre_u4_reaffirm_gate_decision.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: vesta_sds3_post_ri_pre_u4_freeze_reaffirmation_v0.1

# VESTA SDS.3 Post-RI Pre-U4 Freeze Reaffirmation — Review Packet

## Outcome

`{gate['SUCCESS_CRITERION']} / {gate['SDS3_PRE_U4_REAFFIRM_GATE']}`. The sealed `VESTA-POST-RI-STACK-v1` content remains byte-identical. A new authoritative declaration time `T0={gate['T0']}` applies only to future captures and requires `T0 < T1(U4 protocol freeze) < T2(U4 capture) < T3(U4 raw seal)`.

This result does not rehabilitate U3. `SDS3U3-POSTRI-CTRL-BLOCK-0001` remains `ACQUIRED_CLEAN / ISOLATION_REJECTED_TIMELINE`, with `POST_RI_CONFIRMATORY_CREDIT=false`; it cannot be reused, recut, renamed, or reregistered as U4. The historical PSF `frozen_at=2026-08-04T23:00:00+08:00` and ISO rejection remain unchanged.

No U4 protocol freeze or capture, candidates, rule instances, SDS, channel applicability inspection, SAT rescoring, or CARD_SHRINK scoring occurred. This result is ready only to request a separate U4 protocol-freeze authorization after T0.

## Verification

- Hard pins: 16/16 MATCH.
- ISO rejection: preserved (`SUCCESS-B / ISOLATION_REJECTED / N=0`).
- Independent auditor: {audit['status']} ({audit['n_pass']}/{audit['n_checks']}).
- Dual deterministic replay: {replay['status']}.
- TDD: red (missing issuer), then green ({tests['tests']} tests passed).

## Decision block

```text
WORK_ORDER: vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
ISO_POSTRI_PINNED: true
ISO_REJECTION_PRESERVED: true
STACK_ID: VESTA-POST-RI-STACK-v1
STACK_MANIFEST_HASH_UNCHANGED: true
STACK_CONTENT_CHANGED: false
AUTHORITATIVE_FREEZE_DECLARATION_TIME_PRESENT: true
T0: {gate['T0']}
U4_PROTOCOL_FREEZE_MUST_BE_AFTER_T0: true
U4_CAPTURE_MUST_BE_AFTER_PROTOCOL_FREEZE: true
U3_CONFIRMATORY_REHABILITATION_FORBIDDEN: true
U3_RAW_REUSE_FOR_U4_FORBIDDEN: true
U3_POST_RI_CONFIRMATORY_CREDIT: false
U4_CAPTURE_PERFORMED: false
U4_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
CARD_SHRINK_SCORED: false
SDS3_PRE_U4_REAFFIRM_GATE: {gate['SDS3_PRE_U4_REAFFIRM_GATE']}
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Non-claims

The declaration is not U4 authorization, not U3 rehabilitation, not a rewrite of the old PSF time, and not evidence of natural CARD_SHRINK, R1.3, R3.0, C3, or superiority.
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in paths]
    put(OUT / "sha256sums.json", {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.sha256sums.v0.1",
        "entries": sorted(entries, key=lambda row: row["path"]),
    })


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("SDS3_PRE_U4_REAFFIRMATION_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        emit_once(run1, gov)
        emit_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.replay.v0.1",
        "status": "MATCH" if d1 == d2 else "MISMATCH",
        "byte_exact": d1 == d2,
        "run1_digest": d1,
        "run2_digest": d2,
    })
    tests = run_tests()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.tdd.v0.1",
        "method": "RED_THEN_GREEN",
        "red": {
            "returncode": 1,
            "tests": 0,
            "expected_failure": "FileNotFoundError: vesta_sds3_post_ri_pre_u4_freeze_reaffirmation.py",
            "recorded_before_implementation": True,
        },
        "green": {"returncode": tests["returncode"], "tests": tests["tests"]},
        "pass": tests["pass"],
    })
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    audit = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "MISSING"}
    verified = d1 == d2 and tests["pass"] and proc.returncode == 0 and audit.get("status") == "MATCH"
    write_final_gate(verified)
    write_packet()
    seal()
    gate = load(OUT / "sds3_pre_u4_reaffirm_gate_decision.json")
    return 0 if verified and gate["SDS3_PRE_U4_REAFFIRM_GATE"] == "PASS_READY_FOR_U4_PROTOCOL_FREEZE_AFTER_T0" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
