#!/usr/bin/env python3
"""Independent auditor for the VESTA U5 ES-aware protocol freeze."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-capture-protocol-freeze-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_capture_protocol_freeze.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8")); result: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            result.append(node.module)
    return result


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV); t0 = load(result_root / "authoritative_t0_declaration.json")
    stack = load(result_root / "stack_content_reaffirmation.json")
    declaration = load(result_root / "u5_protocol_freeze_declaration.json")
    capture = load(result_root / "capture_protocol_charter.json")
    sensor = load(result_root / "sensor_coverage_retention_schema.json")
    block = load(result_root / "block_partition_protocol.json")
    fields = load(result_root / "es_aware_field_acquisition_protocol.json")
    versions = load(result_root / "pinned_analysis_version_set.json")
    anti = load(result_root / "anti_retry_and_shopping_fences.json")
    nonreuse = load(result_root / "historical_nonreuse_pin.json")
    timeline = load(result_root / "future_capture_timeline_constraints.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json")
    lint = load(result_root / "antipattern_lint_report.json")
    pin_report = load(result_root / "pin_validation.json")
    t0_dt = datetime.fromisoformat(t0["timestamp"]); t1_dt = datetime.fromisoformat(declaration["T1"])
    package_bytes = json.dumps(declaration["protocol_package"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    package_sha = hashlib.sha256(package_bytes).hexdigest()
    pin_checks = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]; actual = file_hash(path) if path.is_file() else None
        pin_checks.append(actual == pin["sha256"])
    own_imports = imports(Path(__file__)); issuer_imports = imports(ISSUER)
    forbidden = ("vesta_sds3_u5_es_aware_capture_protocol_freeze", "vesta_sds3_es4_es_aware_candidate_generator",
                 "vesta_sds3_es2_explanation_unit_compiler", "vesta_sds3_ri2_natural_rule_instance_compiler",
                 "vesta_sds2_support_discrimination_mechanism")
    forbidden_issuer = forbidden[1:]
    expected_version_pins = {"ES3-CAP","ES3-SCH","ES3-PROV","ES3-ANTI","ES4-GEN","ES4-VER","ES4-GATE",
                             "ES2-CMP","ES1-PROT","SDS2-EXE","SDS2-VER","RI2-EXE","RI2-VER"}
    checks = {
        "governance_before_results": not gov["results_observed_before_protocol_freeze"] and not gov["future_u5_bytes_observed_before_protocol_freeze"],
        "entry_pins_28": len(pin_checks) == 28 and pin_report["pin_count"] == 28,
        "entry_pins_independently_match": all(pin_checks),
        "issuer_pin_report_match": pin_report["all_match"] and pin_report["mismatch_count"] == 0,
        "t0_timezone": t0_dt.utcoffset() is not None,
        "t1_timezone": t1_dt.utcoffset() is not None,
        "t1_after_t0": t1_dt > t0_dt and declaration["T1_AFTER_T0"] and timeline["T1_AFTER_T0"],
        "t0_source_honest": t0["source_pin_id"] == "ESF-GOV" and not t0["backdated_or_invented"],
        "t0_future_only": t0["applies_to"] == "FUTURE_U5_CAPTURES_ONLY" and not t0["rehabilitates_prior_capture"],
        "stack_identity": stack["stack_id"] == "VESTA-ES-AWARE-STACK-v1",
        "stack_manifest_unchanged": stack["stack_manifest_hash"] == "702467c5fe2ec5f1338f14b0ca364f5284d06a820d9a30f69c2ca64144e9b2aa",
        "stack_content_unchanged": stack["pass"] and not stack["STACK_CONTENT_CHANGED"],
        "package_hash_recomputed": package_sha == declaration["protocol_package_sha256"],
        "capture_protocol_id": capture["protocol_id"] == "VESTA-SDS3-U5-ESAWARE-CAPTURE-v1",
        "new_capture_route": capture["route"] == "NEW_CONTROLLED_NATURALISTIC_CAPTURE_ONLY",
        "single_attempt": capture["attempts_allowed"] == 1,
        "no_retry_on_outcome": capture["recapture_on_failure_or_outcome"] == "FORBIDDEN",
        "no_retry_on_completeness": capture["retry_conditioned_on_es_completeness"] == "FORBIDDEN",
        "no_retry_or_peek_on_sets": capture["retry_conditioned_on_competition_sets"] == "FORBIDDEN" and capture["inspection_of_competition_sets_before_seal"] == "FORBIDDEN",
        "sensor_scope_ceiling": not sensor["completeness_claimed"] and "open_world_complete" in sensor["excluded_or_unclaimed"],
        "retention_policy": sensor["retention"] == "IMMUTABLE_BY_CONVENTION_AFTER_SHA256_SEAL" and sensor["seal_algorithm"] == "SHA-256",
        "one_capture_one_block": block["ONE_CAPTURE_ONE_BLOCK_FIXED_BEFORE_CAPTURE"],
        "new_unit_id": block["reserved_unit_id"] == "SDS3U5-ESAWARE-CTRL-BLOCK-0001" and nonreuse["pass"],
        "es_fields_complete": len(fields["required_fields"]) == 13,
        "field_provenance_required": fields["field_provenance_record_required"],
        "silent_defaults_forbidden": fields["silent_defaults"] == "FORBIDDEN",
        "outcome_fields_forbidden": fields["outcome_conditioned_field_generation"] == "FORBIDDEN",
        "missing_fields_fail_closed": fields["missing_required_field_action"] == "INCOMPLETE_FAIL_CLOSED",
        "analysis_pin_set_complete": {pin["pin_id"] for pin in versions["component_pins"]} == expected_version_pins,
        "analysis_not_executed": versions["all_versions_pinned_not_executed"],
        "channels_exact": set(versions["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_no_effect": versions["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT",
        "no_fifth_channel": versions["NO_FIFTH_CHANNEL"],
        "historical_u4_u3_nonreuse": not nonreuse["u4_reused"] and not nonreuse["u3_reused"],
        "fixture_noncredit": not nonreuse["fixtures_reused"] and nonreuse["fixture_natural_credit"] == "FORBIDDEN",
        "anti_retry_shopping_closed": anti["all_forbidden_paths_false"],
        "claim_ledger_immutable": ledger["pass"] and ledger["U3_ISOLATION_REJECTED_TIMELINE_PRESERVED"],
        "capture_not_performed": not declaration["U5_CAPTURE_PERFORMED"] and not parallel["U5_CAPTURE_PERFORMED"],
        "capture_not_authorized": not declaration["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and not parallel["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"],
        "isolation_not_authorized": not parallel["ISOLATION_AUTHORIZED_BY_THIS_RESULT"],
        "authority_not_authorized": not parallel["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"],
        "no_downstream_execution": parallel["all_execution_bits_false"] and not parallel["SDS_ENGINE_RUN"],
        "no_downstream_authorization": parallel["all_downstream_authorization_bits_false"],
        "sds_engine_frozen": parallel["SDS_ENGINE_FROZEN"],
        "lint_pass": lint["pass"],
        "auditor_import_independent": not any(fragment in name for name in own_imports for fragment in forbidden),
        "issuer_does_not_import_frozen_engines": not any(fragment in name for name in issuer_imports for fragment in forbidden_issuer),
    }
    return {"schema_version": "vesta.sds3.u5.independent-auditor.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_module_imported": False,
            "frozen_engine_modules_imported": False, "pin_count_recomputed": len(pin_checks),
            "protocol_package_sha256_recomputed": package_sha}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args(); report = audit(args.result_root)
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
