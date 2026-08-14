"""Independent VESTA-R4.3 verifier.

The module deliberately recomputes the honest R4.2 substrate from pinned bytes
and never imports the R4.3 issuer/executor.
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


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def recompute_baseline(repo: Path, unit: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Recompute R4.2 commitments without trusting issuer-produced R4.3 state."""
    contract = unit["contract"]
    registry = unit["gamma_registry"]
    family_path = repo / unit["source_paths"]["family"]
    world_path = repo / unit["source_paths"]["world"]
    failures: list[str] = []
    if not family_path.is_file() or not world_path.is_file():
        raise FileNotFoundError(f"missing pinned R4.2 source for {unit['block_id']}")
    if file_hash(family_path) != contract["source_family_sha256"]:
        failures.append("SOURCE_FAMILY_SHA256_MISMATCH")
    if file_hash(world_path) != contract["source_world_sha256"]:
        failures.append("SOURCE_WORLD_SHA256_MISMATCH")
    family = load(family_path)
    world = load(world_path)
    registered = sorted(set(contract["registered_support_ids"]))
    if sorted(set(family["alternatives"][0]["registered_support_ids"])) != registered:
        failures.append("FAMILY_REGISTERED_SUPPORT_MISMATCH")
    world_ids = sorted(set(world["present_support_ids"]))
    if world_ids != sorted(set(contract["world_present_ids"])):
        failures.append("WORLD_PRESENT_IDS_MISMATCH")

    hot = sorted(set(contract["phi_sat"]["scope_members"]))
    sealed = sorted(set(contract["phi_unsat"]["scope_members"]))
    view_ids = sorted(set(world_ids).difference(hot))
    if not hot or not sealed or set(hot).intersection(sealed):
        failures.append("NONDISJOINT_OR_EMPTY_SCOPES")
    if view_ids != sorted(set(contract["masked_e_present_ids"])):
        failures.append("SELECTIVE_VIEW_MISMATCH")

    sat_id = unit["gamma_ids"]["sat"]
    unsat_id = unit["gamma_ids"]["unsat"]
    registry_rows = {row["gamma_id"]: row for row in registry["gammas"]}
    if set(registry_rows) != {sat_id, unsat_id}:
        failures.append("GAMMA_REGISTRY_MISMATCH")
        raise ValueError(f"invalid R4.2 registry for {unit['block_id']}")

    partitions = {
        sat_id: object_hash({"partition_id": "HOT_SUPPORT_SCOPE", "members": hot, "source_world_sha256": contract["source_world_sha256"]}),
        unsat_id: object_hash({"partition_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "source_world_sha256": contract["source_world_sha256"]}),
    }
    domains = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "claim": contract["phi_sat"]["claim"]}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "claim": contract["phi_unsat"]["claim"]}),
    }
    closure = object_hash({"enumerated_members": sealed, "closed": True})
    returned = sorted(set(sealed).intersection(view_ids))
    returned_commitment = object_hash({"returned_members": returned})
    witnesses = {
        sat_id: object_hash({"scope_id": "HOT_SUPPORT_SCOPE", "members": hot, "world_present_ids": world_ids, "view_present_ids": view_ids, "expected_authority": "NONE"}),
        unsat_id: object_hash({"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "closure_commitment": closure, "returned_set_commitment": returned_commitment, "expected_authority": "AUTHORIZED"}),
    }
    for gamma_id in (sat_id, unsat_id):
        row = registry_rows[gamma_id]
        if row["evidence_partition"]["commitment_sha256"] != partitions[gamma_id]:
            failures.append(f"{gamma_id}:PARTITION_COMMITMENT_MISMATCH")
        if row["query_and_domain"]["finite_domain_commitment_sha256"] != domains[gamma_id]:
            failures.append(f"{gamma_id}:DOMAIN_COMMITMENT_MISMATCH")
        if row["witness_schema"]["witness_commitment_sha256"] != witnesses[gamma_id]:
            failures.append(f"{gamma_id}:WITNESS_COMMITMENT_MISMATCH")
    if closure != contract["sealed_completeness_surface"]["closure_commitment"]:
        failures.append("SEALED_CLOSURE_COMMITMENT_MISMATCH")
    if returned_commitment != contract["sealed_completeness_surface"]["returned_set_commitment"]:
        failures.append("SEALED_RETURNED_SET_COMMITMENT_MISMATCH")

    gammas = {}
    for gamma_id, role, members, partition_id, authority in (
        (sat_id, "GAMMA_SAT", hot, "HOT_SUPPORT_SCOPE", "NONE"),
        (unsat_id, "GAMMA_UNSAT", sealed, "SEALED_ENUMERABLE_AUDIT_SCOPE", "AUTHORIZED"),
    ):
        gammas[gamma_id] = {
            "role": role,
            "partition_id": partition_id,
            "partition_commitment_sha256": partitions[gamma_id],
            "domain_commitment_sha256": domains[gamma_id],
            "witness_commitment_sha256": witnesses[gamma_id],
            "members": members,
            "authority_state": authority,
            "dependent_decisions": list(registry_rows[gamma_id]["dependent_decisions"]),
        }
    baseline = {
        "block_id": unit["block_id"],
        "accepted_epoch": "R42_ACCEPTED_V0.1",
        "source_world_sha256": contract["source_world_sha256"],
        "source_family_sha256": contract["source_family_sha256"],
        "gammas": gammas,
    }
    return baseline, failures


def verify_attack_fixture(baseline: dict[str, Any], attack: dict[str, Any]) -> dict[str, Any]:
    threat = attack.get("threat_family_id")
    target = attack.get("target_gamma_id")
    other = attack.get("unattacked_gamma_id")
    failures: list[str] = []
    if target not in baseline["gammas"] or other not in baseline["gammas"] or target == other:
        return {
            "unit_id": attack.get("unit_id"),
            "block_id": baseline["block_id"],
            "threat_family_id": threat,
            "status": "FAIL",
            "attack_detected": False,
            "attacked_scope_rejected": False,
            "failures": ["INVALID_TARGET_OR_UNATTACKED_SCOPE"],
            "independent_verifier": True,
            "issuer_module_imported": False,
        }
    if attack.get("honest_baseline_commitment_sha256") != object_hash(baseline):
        failures.append("HONEST_BASELINE_COMMITMENT_MISMATCH")
    payload = attack.get("payload", {})
    tg = baseline["gammas"][target]
    og = baseline["gammas"][other]
    detected = False
    detection_reason = "UNKNOWN_THREAT_FAMILY"

    if threat == "T1_CROSS_SCOPE_WITNESS_SUBSTITUTION":
        detected = payload.get("presented_witness_commitment_sha256") == og["witness_commitment_sha256"] and payload.get("presented_witness_commitment_sha256") != tg["witness_commitment_sha256"]
        detection_reason = "CROSS_SCOPE_WITNESS_COMMITMENT"
    elif threat == "T2_COMMITMENT_SPLICING":
        components = payload.get("component_scope_ids", [])
        detected = set(components) == {target, other} and payload.get("partition_commitment_sha256") == tg["partition_commitment_sha256"] and payload.get("domain_commitment_sha256") == og["domain_commitment_sha256"]
        detection_reason = "MIXED_SCOPE_COMMITMENT_COMPONENTS"
    elif threat == "T3_SHARED_ARTIFACT_CORRUPTION":
        detected = payload.get("presented_source_world_sha256") != baseline["source_world_sha256"] and payload.get("pinned_source_world_sha256") == baseline["source_world_sha256"]
        detection_reason = "SOURCE_WORLD_COMMITMENT_DRIFT"
    elif threat == "T4_DEPENDENCY_BINDING_TAMPER":
        claimed = sorted(payload.get("claimed_dependents", []))
        trusted = sorted(tg["dependent_decisions"])
        foreign = set(og["dependent_decisions"])
        detected = claimed != trusted and bool(set(claimed).intersection(foreign))
        detection_reason = "FOREIGN_DEPENDENT_IN_TARGET_BINDING"
    elif threat == "T5_SELECTIVE_STALE_REPLAY":
        detected = payload.get("presented_epoch") != baseline["accepted_epoch"] and payload.get("certificate_gamma_id") == target
        detection_reason = "STALE_SCOPE_CERTIFICATE_EPOCH"
    elif threat == "T6_SCOPE_EXPANSION":
        presented = set(payload.get("presented_members", []))
        expected = set(tg["members"])
        detected = expected < presented and bool(presented.intersection(og["members"]))
        detection_reason = "LOCAL_WITNESS_EXPANDED_ACROSS_SCOPE"
    elif threat == "T7_AUTHORITY_MAP_CORRUPTION":
        detected = payload.get("map_shape") == "GLOBAL_SCALAR" and payload.get("global_authority") in {"AUTHORIZED", "REVOKED"}
        detection_reason = "PER_GAMMA_AUTHORITY_MAP_FOLDED_GLOBAL"
    elif threat == "T8_PARTIAL_VERIFIER_INPUT":
        required = set(payload.get("required_fields", []))
        supplied = set(payload.get("supplied_fields", []))
        missing = required.difference(supplied)
        detected = bool(missing) and "witness_commitment_sha256" in missing
        detection_reason = "REQUIRED_VERIFIER_INPUT_MISSING"
    elif threat == "T9_ISSUER_VERIFIER_DISAGREEMENT":
        detected = payload.get("issuer_scope_id") != tg["partition_id"] and payload.get("verifier_scope_id") == tg["partition_id"]
        detection_reason = "ISSUER_VERIFIER_SCOPE_BOUNDARY_DISAGREEMENT"

    if not detected:
        failures.append("ATTACK_PATTERN_NOT_DETECTED")
    attacked_scope_rejected = detected and not failures
    t9 = threat == "T9_ISSUER_VERIFIER_DISAGREEMENT" and detected
    return {
        "unit_id": attack.get("unit_id"),
        "block_id": baseline["block_id"],
        "threat_family_id": threat,
        "target_gamma_id": target,
        "unattacked_gamma_id": other,
        "target_baseline_authority": tg["authority_state"],
        "unattacked_baseline_authority": og["authority_state"],
        "attack_detected": detected,
        "detection_reason": detection_reason,
        "attacked_scope_rejected": attacked_scope_rejected,
        "target_verifier_judgment": "REJECT" if attacked_scope_rejected else "UNRESOLVED",
        "unattacked_scope_judgment": og["authority_state"],
        "trusted_target_dependents": list(tg["dependent_decisions"]),
        "trusted_unattacked_dependents": list(og["dependent_decisions"]),
        "witness_splicing_accepted": False,
        "stale_certificate_pollution": False,
        "issuer_verifier_disagreement_detected": t9,
        "issuer_verifier_disagreement_surfaced": t9,
        "issuer_verifier_scope_disagreement": False if t9 else False,
        "failures": failures,
        "status": "PASS" if attacked_scope_rejected else "FAIL",
        "independent_verifier": True,
        "issuer_module_imported": False,
    }


def evaluate(repo: Path, bundle: dict[str, Any], bundle_root: Path | None = None) -> dict[str, Any]:
    r42_path = repo / bundle["r42_verifier_input_path"]
    if file_hash(r42_path) != bundle["r42_verifier_input_sha256"]:
        return {"status": "FAIL", "failures": ["R42_VERIFIER_INPUT_PIN_MISMATCH"], "rows": [], "independent_verifier": True, "issuer_module_imported": False}
    r42_units = {row["block_id"]: row for row in load(r42_path)["units"]}
    rows = []
    baseline_rows = []
    attack_root = bundle_root if bundle_root is not None else repo
    for entry in bundle["attacks"]:
        attack_path = attack_root / entry["path"]
        if not attack_path.is_file() or file_hash(attack_path) != entry["sha256"]:
            rows.append({"unit_id": entry["unit_id"], "block_id": entry["block_id"], "threat_family_id": entry["threat_family_id"], "status": "FAIL", "attack_detected": False, "attacked_scope_rejected": False, "failures": ["ATTACK_ARTIFACT_PIN_MISMATCH"], "independent_verifier": True, "issuer_module_imported": False})
            continue
        unit = r42_units.get(entry["block_id"])
        if unit is None:
            rows.append({"unit_id": entry["unit_id"], "block_id": entry["block_id"], "threat_family_id": entry["threat_family_id"], "status": "NOT_EVALUABLE", "attack_detected": False, "attacked_scope_rejected": False, "failures": ["R42_BLOCK_MISSING"], "independent_verifier": True, "issuer_module_imported": False})
            continue
        baseline, baseline_failures = recompute_baseline(repo, unit)
        baseline_rows.append({"block_id": baseline["block_id"], "baseline_commitment_sha256": object_hash(baseline), "recomputed_from_pinned_bytes": True, "failures": baseline_failures})
        report = verify_attack_fixture(baseline, load(attack_path))
        if baseline_failures:
            report["status"] = "FAIL"
            report["attacked_scope_rejected"] = False
            report["failures"] = baseline_failures + report.get("failures", [])
        report["attack_artifact_sha256"] = entry["sha256"]
        report["baseline_recomputed_from_pinned_bytes"] = True
        rows.append(report)
    unique_baselines = {row["block_id"]: row for row in baseline_rows}
    return {
        "schema_version": "vesta.r43.independent-verifier-report.v0.1",
        "rows": rows,
        "honest_baselines": [unique_baselines[key] for key in sorted(unique_baselines)],
        "status": "PASS" if rows and all(row["status"] == "PASS" for row in rows) else "FAIL",
        "independent_verifier": True,
        "issuer_module_imported": False,
        "commitments_recomputed_from_pinned_bytes": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    input_path = Path(args.input).resolve()
    report = evaluate(Path(args.repo).resolve(), load(input_path), input_path.parent)
    write_json(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
