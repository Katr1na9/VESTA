#!/usr/bin/env python3
"""Independent auditor for the forward-only pre-U4 freeze reaffirmation."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-pre-u4-freeze-reaffirmation-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_pre_u4_freeze_reaffirmation.py"
ISO_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_ISO_POSTRI_HELD_OUT_CONFIRMATORY_ISOLATION_v0.1"
PSF_GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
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


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    stack = load(result_root / "stack_content_reaffirmation.json")
    declaration = load(result_root / "authoritative_freeze_declaration.json")
    future = load(result_root / "future_timeline_constraints.json")
    u3 = load(result_root / "u3_nonrehabilitation_pin.json")
    psf_report = load(result_root / "historical_psf_declared_timestamp_immutability.json")
    iso_report = load(result_root / "iso_rejection_preservation_report.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json")
    lint = load(result_root / "antipattern_lint_report.json")
    pins = load(result_root / "pin_validation.json")
    iso_gate = load(ISO_ROOT / "sds3_iso_postri_gate_decision.json")
    iso_timeline = load(ISO_ROOT / "timeline_integrity_report.json")
    psf = load(PSF_GOV)
    pin_matches = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        pin_matches.append(path.is_file() and file_hash(path) == pin["sha256"])
    t0 = parse_time(declaration["T0"])
    started = parse_time(gov["work_order_started_at"])
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    forbidden = ("vesta_sds3_post_ri_pre_u4_freeze_reaffirmation",
                 "vesta_sds2_support_discrimination_mechanism",
                 "vesta_sds3_ri2_natural_rule_instance_compiler")
    checks = {
        "governance_frozen_before_result_emission": gov["results_observed_before_freeze"] is False,
        "independent_pins_16_of_16": len(pin_matches) == 16 and all(pin_matches),
        "issuer_pin_report_16_of_16": pins["pin_count"] == 16 and pins["all_match"],
        "iso_success_b_preserved": iso_gate["SUCCESS_CRITERION"] == "SUCCESS-B",
        "iso_rejection_preserved": iso_gate["SDS3_ISO_POSTRI_GATE"] == "ISOLATION_REJECTED",
        "iso_n_zero_preserved": iso_gate["N_CONFIRMATORY_UNITS_REGISTERED"] == 0,
        "iso_failure_code_preserved": iso_timeline["failure_code"] == "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE",
        "declared_timeline_authority_preserved": iso_timeline["timeline_authority"] == "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY",
        "psf_timestamp_unrewritten": psf["frozen_at"] == psf_report["historical_declared_frozen_at"] == "2026-08-04T23:00:00+08:00",
        "mtime_nonoverriding": psf_report["FILE_MTIME_USED_TO_OVERRIDE_DECLARED_TIMELINE"] is False,
        "stack_id_exact": stack["STACK_ID"] == "VESTA-POST-RI-STACK-v1",
        "stack_manifest_hash_exact": stack["STACK_MANIFEST_HASH"] == "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        "stack_content_unchanged": stack["STACK_CONTENT_CHANGED"] is False,
        "component_pins_four": len(stack["component_pins"]) == 4,
        "endpoint_and_channels_preserved": stack["PRIMARY_ENDPOINT"] == "CARD_SHRINK" and set(stack["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_and_fifth_channel_closed": stack["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT" and stack["NO_FIFTH_CHANNEL"],
        "t0_timezone_explicit": t0.utcoffset() is not None,
        "t0_after_work_order_start": t0 > started,
        "iso_accept_precedes_wo": gov["iso_postri_accept_order_evidence"] == "ACCEPT_PRECEDES_THIS_WORK_ORDER",
        "future_only": declaration["applies_to"] == "FUTURE_CAPTURES_ONLY",
        "declaration_id_exact": declaration["declaration_id"] == "VESTA-POST-RI-STACK-v1-PRE-U4-REAFFIRMATION",
        "future_order_exact": future["required_order"] == ["T0", "T1_U4_PROTOCOL_FREEZE", "T2_U4_CAPTURE", "T3_U4_RAW_SEAL"],
        "future_constraints_true": future["U4_PROTOCOL_FREEZE_MUST_BE_AFTER_T0"] and future["U4_CAPTURE_MUST_BE_AFTER_PROTOCOL_FREEZE"],
        "u3_rehabilitation_forbidden": u3["U3_CONFIRMATORY_REHABILITATION_FORBIDDEN"],
        "u3_raw_reuse_forbidden": u3["U3_RAW_REUSE_FOR_U4_FORBIDDEN"],
        "u3_recut_and_reregister_forbidden": u3["U3_BLOCK_RECUT_FORBIDDEN"] and u3["U3_RENAME_REREGISTER_FORBIDDEN"],
        "u3_status_and_credit_preserved": u3["status"] == ["ACQUIRED_CLEAN", "ISOLATION_REJECTED_TIMELINE"] and not u3["POST_RI_CONFIRMATORY_CREDIT"],
        "u3_role_ceiling": u3["allowed_roles"] == ["ENGINEERING_REGRESSION", "DIAGNOSTIC", "PROCESS_FIXTURE"],
        "no_u4_protocol_or_capture": not future["U4_PROTOCOL_FREEZE_PERFORMED"] and not future["U4_CAPTURE_PERFORMED"] and future["U4_UNIT_ID"] == "NONE",
        "all_fence_bits_false": parallel["all_fence_bits_false"],
        "all_authorization_bits_false": parallel["all_authorization_bits_false"],
        "no_sds_sat_or_shrink": not parallel["SDS_ENGINE_RUN"] and not parallel["SAT_SETS_RESCORED"] and not parallel["CARD_SHRINK_SCORED"],
        "ledger_preserves_nonclaims": ledger["POST_RI_NATURAL_CARD_SHRINK"] == "NOT_TESTED" and ledger["R13"] == "CLOSED" and ledger["R30"] == "CLOSED",
        "lint_pass": lint["pass"],
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for name in own_imports for fragment in forbidden),
        "issuer_does_not_import_sds_or_ri2": not any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_ri2_natural_rule_instance_compiler" in name for name in issuer_imports),
    }
    return {
        "schema_version": "vesta.sds3.pre-u4-reaffirmation.independent-auditor.v0.1",
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "issuer_module_imported": False,
        "sds_engine_imported": False,
        "ri2_compiler_imported": False,
        "t0_recomputed": declaration["T0"],
        "pin_count_recomputed": len(pin_matches),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root)
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
