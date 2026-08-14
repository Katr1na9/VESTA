#!/usr/bin/env python3
"""Independent SDS.3-U3 auditor; deliberately never imports the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u3-post-ri-held-out-controlled-naturalistic-capture-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ohash(value: Any) -> str:
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    out = args.result_root.resolve()
    gov = load(GOV)
    capture = load(out / "capture_execution_record.json")
    identity = load(out / "acquired_unit_identity.json")
    seal = load(out / "raw_hash_seal.json")
    freeze = load(out / "pre_capture_protocol_freeze.json")
    stack = load(out / "stack_pin_at_capture.json")
    sensor = load(out / "sensor_coverage_retention_freeze.json")
    block = load(out / "block_partition_freeze.json")
    prior = load(out / "prior_use_and_contamination_census.json")
    historical = load(out / "historical_ctrl_nonreuse_report.json")
    non_eval = load(out / "effect_non_evaluation_report.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    pins = load(out / "pin_validation.json")
    marker = load(out / "capture_attempt_marker.json")
    replay = load(out / "replay_report.json")
    tests = load(out / "test_report.json")

    pin_checks = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        actual = fhash(path) if path.is_file() else None
        pin_checks.append({
            "pin_id": pin["pin_id"],
            "expected": pin["sha256"],
            "actual": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })

    raw = ROOT / capture["raw_path"]
    raw_present = raw.is_file()
    raw_hash = fhash(raw) if raw_present else None
    raw_rows = rows(raw) if raw_present else []
    allowed = set(gov["sensor"]["event_families"]) | {"capture_summary"}
    protocol_hashes_match = all(
        gov["protocol_hashes"][name] == ohash(gov["protocols"][name])
        for name in gov["required_before_capture"]
    )
    freeze_time = datetime.fromisoformat(gov["freeze_timestamp"])
    capture_time = datetime.fromisoformat(capture["capture_started_at"])

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_u3_post_ri_held_out_controlled_naturalistic_capture") for name in imports)

    forbidden_names = {
        "confirmatory_unit_register.jsonl",
        "candidate_domain.jsonl",
        "rule_instances.jsonl",
        "channel_applicability.json",
        "sds_engine_output.json",
        "sat_before.json",
        "sat_after.json",
        "card_shrink.json",
    }
    present_names = {path.name for path in out.rglob("*") if path.is_file()}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "all_entry_pins_independently_match": bool(pin_checks) and all(row["status"] == "MATCH" for row in pin_checks),
        "issuer_pin_matches": ISSUER.is_file() and fhash(ISSUER) == gov["sensor"]["issuer_source_sha256"],
        "issued_pin_report_matches": pins["all_match"] and pins["mismatch_count"] == 0 and pins["pin_count"] == len(pin_checks),
        "stack_identity_match": stack["stack_id"] == gov["stack_id"] and stack["stack_manifest_hash"] == gov["stack_manifest_hash"],
        "protocol_set_complete": set(freeze["required_before_capture"]) == set(gov["required_before_capture"]),
        "protocol_hashes_independently_match": protocol_hashes_match and freeze["validation"]["hashes_match"],
        "freeze_precedes_capture": freeze_time < capture_time and not gov["results_observed_before_protocol_freeze"],
        "single_attempt_marker": marker["attempt_ordinal"] == 1 and marker["attempts_allowed"] == 1 and marker["no_retry_even_on_failure"],
        "capture_one_attempt": capture["capture_attempt_count"] == 1 and capture["controlled_capture_executed"] and not capture["recapture_executed"],
        "new_unit_not_historical": identity["unit_id"] == gov["capture"]["unit_id"] and identity["unit_id"] != "SDS3U2-CTRL-BLOCK-0001",
        "one_capture_one_block": block["one_capture_one_block_fixed_before_capture"] and block["attempts_allowed"] == 1 and identity["unit_id"] == identity["block_id"],
        "raw_present_nonempty": raw_present and raw.stat().st_size > 0,
        "raw_sha256_match": raw_hash == capture["raw_sha256"] == identity["raw_sha256"] == seal["raw_sha256"],
        "raw_byte_count_match": raw_present and raw.stat().st_size == capture["byte_count"] == identity["byte_count"] == seal["byte_count"],
        "raw_event_count_match": len(raw_rows) == capture["event_count"] == identity["event_count"] == seal["event_count"],
        "raw_event_ordinals_contiguous": [row.get("event_ordinal") for row in raw_rows] == list(range(1, len(raw_rows) + 1)),
        "raw_event_families_registered": bool(raw_rows) and all(row.get("event_family") in allowed for row in raw_rows),
        "raw_contains_no_ground_truth": bool(raw_rows) and all(row.get("contains_ground_truth") is False for row in raw_rows),
        "sensor_and_retention_frozen": sensor["sensor"] == gov["sensor"] and sensor["retention"] == gov["retention"],
        "raw_seal_complete": seal["seal_complete"] and seal["immutable_by_convention_after_seal"],
        "prior_use_unused": prior["prior_use_census"] == "UNUSED_FOR_POST_RI_CONFIRMATORY" and not prior["historical_or_development_overlap"],
        "historical_ctrl_not_reused": historical["pass"] and not historical["historical_ctrl_reused"],
        "no_effect_evaluation": non_eval["pass"] and not non_eval["effect_evaluation_performed"] and non_eval["post_RI_natural_CARD_SHRINK"] == "NOT_TESTED",
        "claim_ledger_immutable": ledger["pass"] and ledger["post_RI_natural_CARD_SHRINK"] == "NOT_TESTED",
        "all_noncontinuation_bits_false": fences["all_noncontinuation_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "dual_metadata_replay_match": replay["status"] == "MATCH" and replay["byte_exact"] and not replay["recapture_performed"],
        "tests_green_and_capture_free": tests["pass"] and not tests["u3_real_capture_invoked_by_tests"],
        "no_forbidden_effect_or_register_files": not forbidden_names & present_names,
    }
    passed = all(checks.values())
    report = {
        "schema_version": "vesta.sds3.u3-independent-auditor.v0.1",
        "status": "MATCH" if passed else "MISMATCH",
        "issuer_module_imported": issuer_imported,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(checks.values()),
        "pin_checks": pin_checks,
        "pin_count_recomputed": len(pin_checks),
        "pin_match_count_recomputed": sum(row["status"] == "MATCH" for row in pin_checks),
        "raw_hash_expected": capture["raw_sha256"],
        "raw_hash_recomputed": raw_hash,
        "raw_hash_status": "MATCH" if raw_hash == capture["raw_sha256"] else "MISMATCH",
        "event_count_recomputed": len(raw_rows),
        "acquisition_label": capture["acquisition_label"],
        "N_CAPTURE_ATTEMPTS": 1,
        "CONFIRMATORY_UNIT_REGISTERED": False,
        "ISOLATION_PERFORMED": False,
        "CANDIDATES_MATERIALIZED": False,
        "RULE_INSTANCES_MATERIALIZED": False,
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
    }
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
