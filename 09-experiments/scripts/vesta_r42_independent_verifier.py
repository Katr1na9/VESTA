"""Independent verifier for VESTA-R4.2 partitioned witnesses.

This module intentionally does not import the R4.2 issuer/executor.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def object_hash(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def verify_unit(repo: Path, unit: dict[str, Any]) -> dict[str, Any]:
    contract = unit["contract"]
    registry = unit["gamma_registry"]
    family_path = repo / unit["source_paths"]["family"]
    world_path = repo / unit["source_paths"]["world"]
    failures: list[str] = []

    if not family_path.is_file() or not world_path.is_file():
        return {"block_id": unit["block_id"], "status": "NOT_EVALUABLE", "failures": ["SOURCE_ARTIFACT_MISSING"]}
    if file_hash(family_path) != contract["source_family_sha256"]:
        failures.append("SOURCE_FAMILY_SHA256_MISMATCH")
    if file_hash(world_path) != contract["source_world_sha256"]:
        failures.append("SOURCE_WORLD_SHA256_MISMATCH")

    family = load(family_path)
    world = load(world_path)
    family_support = sorted(set(family["alternatives"][0]["registered_support_ids"]))
    registered = sorted(set(contract["registered_support_ids"]))
    world_ids = sorted(set(world["present_support_ids"]))
    if family_support != registered:
        failures.append("FAMILY_REGISTERED_SUPPORT_MISMATCH")
    if world_ids != sorted(set(contract["world_present_ids"])):
        failures.append("WORLD_PRESENT_IDS_MISMATCH")

    hot = sorted(set(contract["phi_sat"]["scope_members"]))
    sealed = sorted(set(contract["phi_unsat"]["scope_members"]))
    if not hot or not sealed or set(hot).intersection(sealed):
        failures.append("NONDISJOINT_OR_EMPTY_SCOPE_CONTRACT")
    view_ids = sorted(set(world_ids).difference(hot))
    if view_ids != sorted(set(contract["masked_e_present_ids"])):
        failures.append("SELECTIVE_VIEW_MISMATCH")

    gammas = {row["gamma_id"]: row for row in registry["gammas"]}
    sat_id = unit["gamma_ids"]["sat"]
    unsat_id = unit["gamma_ids"]["unsat"]
    if set(gammas) != {sat_id, unsat_id}:
        failures.append("GAMMA_REGISTRY_MISMATCH")
        return {"block_id": unit["block_id"], "status": "FAIL", "failures": failures}
    sat = gammas[sat_id]
    unsat = gammas[unsat_id]

    expected_partitions = {
        sat_id: object_hash({"partition_id": "HOT_SUPPORT_SCOPE", "members": hot, "source_world_sha256": contract["source_world_sha256"]}),
        unsat_id: object_hash({"partition_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "source_world_sha256": contract["source_world_sha256"]}),
    }
    expected_domains = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "claim": contract["phi_sat"]["claim"]}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "claim": contract["phi_unsat"]["claim"]}),
    }
    closure = object_hash({"enumerated_members": sealed, "closed": True})
    returned = sorted(set(sealed).intersection(view_ids))
    returned_commitment = object_hash({"returned_members": returned})
    expected_witnesses = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "world_present_ids": world_ids, "view_present_ids": view_ids, "expected_authority": "NONE"}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "closure_commitment": closure, "returned_set_commitment": returned_commitment, "expected_authority": "AUTHORIZED"}),
    }
    for gamma_id, gamma in gammas.items():
        if gamma["evidence_partition"]["commitment_sha256"] != expected_partitions[gamma_id]:
            failures.append(f"{gamma_id}:PARTITION_COMMITMENT_MISMATCH")
        if gamma["query_and_domain"]["finite_domain_commitment_sha256"] != expected_domains[gamma_id]:
            failures.append(f"{gamma_id}:DOMAIN_COMMITMENT_MISMATCH")
        if gamma["witness_schema"]["witness_commitment_sha256"] != expected_witnesses[gamma_id]:
            failures.append(f"{gamma_id}:WITNESS_COMMITMENT_MISMATCH")

    if closure != contract["sealed_completeness_surface"]["closure_commitment"]:
        failures.append("SEALED_CLOSURE_COMMITMENT_MISMATCH")
    if returned_commitment != contract["sealed_completeness_surface"]["returned_set_commitment"]:
        failures.append("SEALED_RETURNED_SET_COMMITMENT_MISMATCH")

    sat_none = bool(hot) and set(hot).issubset(world_ids) and set(hot).isdisjoint(view_ids)
    unsat_authorized = (
        bool(sealed)
        and set(sealed).issubset(view_ids)
        and bool(returned)
        and contract["sealed_completeness_surface"]["finite_domain"] is True
        and not failures
    )
    judgments = {
        sat_id: {"verifier_judgment": "REJECT_COMPLETENESS", "authority_state": "NONE" if sat_none else "FAIL", "failures": ["HOT_SCOPE_MEMBER_MISSING"] if sat_none else ["HOT_SCOPE_FAILURE_NOT_PROVEN"]},
        unsat_id: {"verifier_judgment": "ACCEPT", "authority_state": "AUTHORIZED", "authorized_exclusion_count": 1, "bound_decision": unsat["dependent_decisions"][0]} if unsat_authorized else {"verifier_judgment": "REJECT", "authority_state": "NONE", "authorized_exclusion_count": 0, "failures": failures or ["SEALED_COMPLETENESS_NOT_PROVEN"]},
    }
    status = "PASS" if sat_none and unsat_authorized and not failures else "FAIL"
    return {
        "block_id": unit["block_id"],
        "status": status,
        "source_artifact_hashes_match": not any("SOURCE_" in item or "FAMILY_" in item or "WORLD_" in item for item in failures),
        "selective_view_sha256": object_hash({"block_id": unit["block_id"], "present_support_ids": view_ids, "removed_support_ids": hot}),
        "gamma_judgments": judgments,
        "witness_commitments_distinct": expected_witnesses[sat_id] != expected_witnesses[unsat_id],
        "failures": failures,
        "independent_verifier": True,
        "issuer_module_imported": False,
    }


def evaluate(repo: Path, bundle: dict[str, Any]) -> dict[str, Any]:
    rows = [verify_unit(repo, unit) for unit in bundle["units"]]
    return {
        "schema_version": "vesta.r42.independent-verifier-report.v0.1",
        "rows": rows,
        "status": "PASS" if rows and all(row["status"] == "PASS" for row in rows) else "FAIL",
        "independent_verifier": True,
        "issuer_module_imported": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = evaluate(Path(args.repo).resolve(), load(Path(args.input)))
    write(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
