#!/usr/bin/env python3
"""Independent, fail-closed verifier for VESTA-X.4 certificate envelopes.

This module deliberately does not import the X.4 issuer/execution module.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def verify(certificate: Dict[str, Any], policy: Dict[str, Any]) -> Dict[str, Any]:
    failures: List[str] = []
    if not isinstance(certificate, dict) or not isinstance(certificate.get("core"), dict):
        return {"verifier_accept": "REJECT", "failures": ["MALFORMED_CERTIFICATE"]}
    core = certificate["core"]
    if certificate.get("seal_sha256") != canonical_hash(core):
        failures.append("CERTIFICATE_SEAL_MISMATCH")

    receipt = core.get("closure_receipt")
    if not isinstance(receipt, dict):
        failures.append("CLOSURE_RECEIPT_MISSING")
    else:
        if core.get("closure_receipt_sha256") != canonical_hash(receipt):
            failures.append("CLOSURE_RECEIPT_HASH_MISMATCH")
        if receipt.get("enumeration_complete") is not True:
            failures.append("ENUMERATION_NOT_COMPLETE")
        if receipt.get("scan_row_count", 0) <= 0:
            failures.append("EMPTY_ENUMERATION_SURFACE")

    returned_set = core.get("returned_set")
    if not isinstance(returned_set, list):
        failures.append("RETURNED_SET_MISSING")
    elif core.get("returned_set_commitment") != canonical_hash(returned_set):
        failures.append("RETURNED_SET_COMMITMENT_MISMATCH")

    exact = {
        "unit_id": policy["unit_id"],
        "alternative_id": policy["alternative_id"],
        "partition_sha256": policy["partition_sha256"],
        "query_definition_sha256": policy["query_definition_sha256"],
        "authority_scope_sha256": policy["authority_scope_sha256"],
        "lineage_id": policy["lineage_id"],
        "scope_epoch": policy["current_scope_epoch"],
    }
    for key, expected in exact.items():
        if core.get(key) != expected:
            failures.append(f"{key.upper()}_MISMATCH")
    if core.get("authority_scope") != policy["authority_scope"]:
        failures.append("AUTHORITY_SCOPE_MISMATCH")
    elif canonical_hash(core["authority_scope"]) != core.get("authority_scope_sha256"):
        failures.append("AUTHORITY_SCOPE_HASH_MISMATCH")

    alias = core.get("alias_claim", {"mapping_class": "NOT_USED", "source_mapping_class": "NOT_USED", "certificate_path_eligible": False})
    if alias.get("mapping_class") == "EXACT_ONE_TO_ONE" and alias.get("source_mapping_class") != "EXACT_ONE_TO_ONE":
        failures.append("FORCED_ALIAS_ONE_TO_ONE")
    if alias.get("certificate_path_eligible") and alias.get("source_mapping_class") != "EXACT_ONE_TO_ONE":
        failures.append("HEURISTIC_ALIAS_ENTERED_CERTIFICATE_PATH")

    accepted = not failures
    return {
        "verifier_accept": "ACCEPT" if accepted else "REJECT",
        "authority_state_after": "AUTHORIZED" if accepted else "REVOKED",
        "candidate_state": "DELETED" if accepted else "RESTORED",
        "decision_recovery": "NO_CHANGE" if accepted else "RESTORED_DELETED_CANDIDATES",
        "failures": sorted(set(failures)),
        "independent_verifier": True,
    }


def evaluate_bundle(bundle: Dict[str, Any]) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for unit in bundle["baseline_units"]:
        baseline = verify(unit["certificate"], unit["verifier_policy"])
        rows.append({"unit_id": unit["unit_id"], "case_id": "BASELINE", **baseline})
        for case in unit["attack_cases"]:
            result = verify(case["verifier_input"], unit["verifier_policy"])
            rows.append({
                "unit_id": unit["unit_id"],
                "case_id": case["attack_id"],
                "issuer_claim": case["issuer_claim"],
                **result,
            })
    attack_rows = [r for r in rows if r["case_id"] != "BASELINE"]
    baseline_rows = [r for r in rows if r["case_id"] == "BASELINE"]
    status = "PASS" if (
        all(r["verifier_accept"] == "ACCEPT" for r in baseline_rows)
        and all(r["verifier_accept"] == "REJECT" for r in attack_rows)
        and all(r["decision_recovery"] == "RESTORED_DELETED_CANDIDATES" for r in attack_rows)
    ) else "FAIL"
    return {
        "schema_version": "vesta.x4.independent-verifier-report.v0.1",
        "status": status,
        "issuer_module_imported": False,
        "independent_verifier": True,
        "baseline_case_count": len(baseline_rows),
        "attack_case_count": len(attack_rows),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = evaluate_bundle(load_json(args.input))
    write_json(args.output, report)
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
