"""Independent P3.3 verifier for R4.2 GammaUNSAT exclusion authority.

This file deliberately does not import the P3.3 executor or the R4.2 issuer.
It reconstructs commitments from the frozen family, complete-world, selective
view, Gamma registry, and R4.2 verifier-input bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


PRIMARY_BLOCKS = [
    "C04-darpa-e3-fivedirections",
    "C06-darpa-e3-cadets-0412",
    "C11-otrf-apt29-day1-scranton-nashua",
    "C12-witfoo-precinct6-f10c7270",
]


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


def verify_block(repo: Path, registry_row: dict[str, Any], unit: dict[str, Any]) -> dict[str, Any]:
    block_id = registry_row["block_id"]
    contract = unit["contract"]
    paths = {
        "view": repo / registry_row["r42_selective_view_path"],
        "gamma": repo / registry_row["r42_gamma_registry_path"],
        "family": repo / unit["source_paths"]["family"],
        "world": repo / unit["source_paths"]["world"],
    }
    failures: list[str] = []
    if any(not path.is_file() for path in paths.values()):
        return {"block_id": block_id, "status": "NOT_EVALUABLE", "failures": ["REQUIRED_PINNED_BYTE_MISSING"]}
    expected_hashes = {
        "view": registry_row["r42_selective_view_sha256"],
        "gamma": registry_row["r42_gamma_registry_sha256"],
        "family": contract["source_family_sha256"],
        "world": contract["source_world_sha256"],
    }
    actual_hashes = {name: file_hash(path) for name, path in paths.items()}
    for name in expected_hashes:
        if actual_hashes[name] != expected_hashes[name]:
            failures.append(f"{name.upper()}_SHA256_MISMATCH")

    view, registry, family, world = (load(paths[name]) for name in ("view", "gamma", "family", "world"))
    alternatives = family.get("alternatives", [])
    support_sets = {tuple(sorted(set(row.get("registered_support_ids", [])))) for row in alternatives}
    registered = sorted(set(contract["registered_support_ids"]))
    if support_sets != {tuple(registered)}:
        failures.append("FAMILY_REGISTERED_SUPPORT_MISMATCH")
    world_ids = sorted(set(world.get("present_support_ids", [])))
    if world_ids != sorted(set(contract["world_present_ids"])):
        failures.append("WORLD_PRESENT_IDS_MISMATCH")

    hot = sorted(set(contract["phi_sat"]["scope_members"]))
    sealed = sorted(set(contract["phi_unsat"]["scope_members"]))
    view_ids = sorted(set(world_ids).difference(hot))
    if not hot or not sealed or set(hot).intersection(sealed):
        failures.append("NONDISJOINT_OR_EMPTY_SCOPE_CONTRACT")
    if view_ids != sorted(set(contract["masked_e_present_ids"])):
        failures.append("CONTRACT_SELECTIVE_VIEW_MISMATCH")
    if view.get("operator") != "M_RETENTION_SHARD_SELECTIVE_LOSS":
        failures.append("VIEW_OPERATOR_MISMATCH")
    if view.get("selection_used_content") is not False or view.get("arm_outputs_read") is not False:
        failures.append("VIEW_SELECTION_FIREWALL_FAILURE")
    if sorted(set(view.get("present_support_ids", []))) != view_ids:
        failures.append("PINNED_VIEW_PRESENT_IDS_MISMATCH")
    if sorted(set(view.get("removed_support_ids", []))) != hot:
        failures.append("PINNED_VIEW_REMOVED_IDS_MISMATCH")

    gammas = {row["gamma_id"]: row for row in registry.get("gammas", [])}
    sat_id, unsat_id = unit["gamma_ids"]["sat"], unit["gamma_ids"]["unsat"]
    if set(gammas) != {sat_id, unsat_id}:
        failures.append("GAMMA_REGISTRY_MISMATCH")
        return {"block_id": block_id, "status": "FAIL", "failures": failures, "actual_hashes": actual_hashes}
    sat, unsat = gammas[sat_id], gammas[unsat_id]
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

    absent = [
        row["alternative_id"] for row in alternatives
        if row.get("query_value") == "ABSENT" and row.get("truth_predicate") == "ALL_REGISTERED_SUPPORT_ABSENT"
    ]
    if len(absent) != 1:
        failures.append("UNIQUE_ABSENT_CANDIDATE_BINDING_MISSING")
    accepted = (
        not failures
        and unsat.get("authority_state") == "AUTHORIZED"
        and unsat.get("completeness_obligation", {}).get("obligation_id") == "FINITE_CLOSURE_AND_EXACT_RETURNED_SET"
        and contract["sealed_completeness_surface"].get("finite_domain") is True
        and bool(sealed)
        and set(sealed).issubset(view_ids)
        and bool(returned)
    )
    return {
        "block_id": block_id,
        "status": "PASS" if accepted else "FAIL",
        "gamma_id": unsat_id,
        "verifier_judgment": "ACCEPT" if accepted else "REJECT",
        "authority_state": "AUTHORIZED" if accepted else "NONE",
        "authorized_exclusion_candidate_ids": absent if accepted else [],
        "bound_decision": unsat.get("dependent_decisions", [None])[0],
        "source_artifact_hashes_match": all(actual_hashes[name] == expected_hashes[name] for name in expected_hashes),
        "recomputed_commitments": {
            "partition_sha256": expected_partitions[unsat_id],
            "domain_sha256": expected_domains[unsat_id],
            "closure_sha256": closure,
            "returned_set_sha256": returned_commitment,
            "witness_sha256": expected_witnesses[unsat_id],
        },
        "actual_hashes": actual_hashes,
        "failures": failures,
        "issuer_module_imported": False,
        "executor_module_imported": False,
        "labels_read": False,
    }


def evaluate(repo: Path) -> dict[str, Any]:
    p32_root = repo / "09-experiments/results/VESTA_P32_SELECTIVE_COMPLETENESS_DECISION_EFFECT_CHARTER_v0.1"
    registry = load(p32_root / "primary_block_registry.json")["rows"]
    units = load(repo / "09-experiments/results/VESTA_R42_PARTITIONED_WITNESS_FEASIBILITY_v0.1/run1/verifier_input.json")["units"]
    registry_by = {row["block_id"]: row for row in registry}
    units_by = {row["block_id"]: row for row in units}
    rows = [verify_block(repo, registry_by[block_id], units_by[block_id]) for block_id in PRIMARY_BLOCKS]
    return {
        "schema_version": "vesta.p33.independent-verifier-report.v0.1",
        "rows": rows,
        "status": "PASS" if len(rows) == 4 and all(row["status"] == "PASS" for row in rows) else "FAIL",
        "independent_verifier": True,
        "issuer_module_imported": False,
        "executor_module_imported": False,
        "labels_read": False,
        "commitments_recomputed_from_pinned_bytes": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    report = evaluate(Path(args.repo).resolve())
    write(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
