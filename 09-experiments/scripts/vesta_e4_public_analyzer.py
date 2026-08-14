"""Public-only analyzer for the frozen VESTA E.4 comparative execution.

This module deliberately has no evaluator imports.  It consumes only accepted
public artifacts and emits declaration states whose authority is independent
of later truth labels.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

TRACK_A_DOMAIN = {"EXCLUDED", "RETAINED", "UNKNOWN_OR_ABSTAIN"}
TRACK_C_DOMAIN = {"CONSISTENT", "INCONSISTENT", "ABSTAIN_NOT_COMPARABLE"}
FORBIDDEN_PUBLIC_PATH_PARTS = {
    "VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1",
    "VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1",
    "ground_truth",
    "evaluator_only",
}
ALTERNATIVES = ("ALT_OTHER_DIRECT_EVENT", "ALT_VIA_ONE_INTERMEDIATE")
ABLATIONS = ("B9-ABL-COMP", "B9-ABL-FAM", "B9-ABL-HEUR", "B9-ABL-SCOPE", "B9-ABL-VER", "B9-ABL-XFER")


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def guard_public_path(path: Path) -> None:
    normalized = str(path).replace("\\", "/")
    if any(part.lower() in normalized.lower() for part in FORBIDDEN_PUBLIC_PATH_PARTS):
        raise PermissionError(f"PUBLIC_ANALYZER_FORBIDDEN_PATH:{normalized}")


def load_public_json(path: Path) -> Any:
    guard_public_path(path)
    return json.loads(path.read_text(encoding="utf-8"))


def read_public_jsonl(path: Path) -> list[dict[str, Any]]:
    guard_public_path(path)
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _b9_path_set(repo: Path, unit_id: str, alternative_id: str) -> list[str]:
    witness = load_public_json(repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/exclusion_witnesses" / f"{unit_id}.json")
    rows = witness[alternative_id]["canonical_witnesses"]
    if alternative_id == "ALT_OTHER_DIRECT_EVENT":
        return sorted(f"DIRECT:{row['event_uuid']}" for row in rows)
    return sorted(f"VIA:{row['first_event_uuid']}:{row['second_event_uuid']}" for row in rows)


def build_track_a(repo: Path) -> dict[str, Any]:
    units_doc = load_public_json(repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json")
    status_doc = load_public_json(repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/support_and_alternative_status_before_after.json")
    statuses = {row["unit_id"]: row["after"]["alternative_status"] for row in status_doc["units"]}
    rows: list[dict[str, Any]] = []
    for unit in units_doc["units"]:
        uid = unit["unit_id"]
        for alternative_id in ALTERNATIVES:
            public_status = statuses[uid][alternative_id]
            paths = _b9_path_set(repo, uid, alternative_id)
            if (public_status == "SAT") != bool(paths):
                raise RuntimeError(f"PUBLIC_STATUS_WITNESS_MISMATCH:{uid}:{alternative_id}")
            for arm in ("A0", "A1", "A2", "A3", "A4"):
                output = "UNKNOWN_OR_ABSTAIN"
                authority = "NONE"
                arm_paths: list[str] = []
                reason = "NO_ALTERNATIVE_ANALYSIS"
                if arm == "A1":
                    reason = "LEGAL_ABSTAIN_OUTSIDE_PINNED_ORTHRUS_POI"
                elif arm in {"A2", "A3", "A4"}:
                    arm_paths = paths
                    if paths:
                        output, reason = "RETAINED", "PUBLIC_WITNESS_FOUND"
                    elif arm == "A2":
                        output, reason = "UNKNOWN_OR_ABSTAIN", "ZERO_HIT_WITHOUT_ABSENCE_AUTHORITY"
                    elif arm == "A3":
                        output, authority, reason = "EXCLUDED", "HEURISTIC_ONLY", "ZERO_HIT_HEURISTIC"
                    else:
                        output, authority, reason = "EXCLUDED", "BC_AUTHORIZED", "PINNED_SCOPE_COMPLETENESS_WITNESS"
                rows.append({
                    "track": "E4-A", "unit_id": uid, "alternative_id": alternative_id, "arm_id": arm,
                    "output": output, "declaration_authority": authority, "reason": reason,
                    "path_set": arm_paths, "path_set_sha256": canonical_hash(arm_paths),
                    "definition_sha256": unit["definition_sha256"], "contains_evaluator_data": False,
                })
    if any(row["output"] not in TRACK_A_DOMAIN for row in rows):
        raise RuntimeError("TRACK_A_OUTPUT_DOMAIN_VIOLATION")
    return {
        "schema_version": "vesta.e4.track-a-public.v0.1", "rows": rows,
        "scientific_unit_count": 8, "independent_block_count": 1,
        "units_are_not_independent_attacks": True, "labels_read": False,
    }


def build_bc_ablations(track_a: dict[str, Any]) -> dict[str, Any]:
    parent = {(row["unit_id"], row["alternative_id"]): row for row in track_a["rows"] if row["arm_id"] == "A4"}
    rows = []
    for ablation_id in ABLATIONS:
        for key in sorted(parent):
            base = parent[key]
            # Positive witnesses remain retainable.  A missing path loses the
            # registered same-grade absence authority under every one-factor BC ablation.
            output = "RETAINED" if base["path_set"] else "UNKNOWN_OR_ABSTAIN"
            rows.append({
                "ablation_id": ablation_id, "unit_id": key[0], "alternative_id": key[1],
                "removed_factors": [ablation_id.removeprefix("B9-ABL-")], "parent_arm": "A4",
                "output": output, "same_grade_exclusion_authority": False,
                "authority_change": "BC_AUTHORIZED_TO_NONE",
            })
    return {"schema_version": "vesta.e4.bc-ablation-public.v0.1", "one_factor_at_a_time": True, "rows": rows}


def _oriented_edges(sidecar: Iterable[dict[str, Any]], direction: str) -> dict[str, list[tuple[str, str]]]:
    outgoing: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for edge in sidecar:
        if direction.startswith("FORWARD"):
            source, destination = edge["source_entity_uuid"], edge["destination_entity_uuid"]
        else:
            source, destination = edge["destination_entity_uuid"], edge["source_entity_uuid"]
        outgoing[source].append((destination, edge["event_uuid"].upper()))
    for values in outgoing.values():
        values.sort(key=lambda item: (item[1], item[0]))
    return outgoing


def _bounded_paths(definition: dict[str, Any], sidecar: list[dict[str, Any]]) -> list[str]:
    outgoing = _oriented_edges(sidecar, definition["direction"])
    seed, terminal = definition["seed_entity_uuid"], definition["terminal_entity_uuid"]
    paths = {f"DIRECT:{event_uuid}" for destination, event_uuid in outgoing.get(seed, []) if destination == terminal}
    for mediator, first_uuid in outgoing.get(seed, []):
        if mediator in {seed, terminal}:
            continue
        for destination, second_uuid in outgoing.get(mediator, []):
            if destination == terminal:
                paths.add(f"VIA:{first_uuid}:{second_uuid}")
    return sorted(paths)


def build_track_b(repo: Path) -> dict[str, Any]:
    registry = load_public_json(repo / "09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1/joinable_unit_registry.json")
    sidecar = read_public_jsonl(repo / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/edge_uuid_sidecar.jsonl")
    rows = []
    for unit in registry["units"]:
        paths = _bounded_paths(unit["definition"], sidecar)
        for arm in ("A1", "A2", "A4"):
            if arm == "A1":
                arm_paths = [f"ANCHOR:{unit['definition']['anchor_event_uuid'].upper()}"]
                discovery_basis = "PINNED_ORTHRUS_PUBLIC_POI_ANCHOR"
            else:
                arm_paths = paths
                discovery_basis = "U3_SIDECAR_BOUNDED_TRAVERSAL"
            rows.append({
                "track": "E4-B", "unit_id": unit["unit_id"], "arm_id": arm,
                "structure_discovery": "FOUND" if arm_paths else "NOT_FOUND",
                "conclusion_authority": "NOT_AUTHORIZED",
                "authority_reason": "NO_SCOPE_MATCHED_BC_FOR_U3_SIDECAR",
                "discovery_basis": discovery_basis, "path_set": arm_paths,
                "path_set_sha256": canonical_hash(arm_paths), "contains_evaluator_data": False,
            })
    return {
        "schema_version": "vesta.e4.track-b-public.v0.1", "rows": rows,
        "scientific_unit_count": 3, "independent_block_count": 1,
        "three_units_are_not_three_attacks": True, "pooled_with_track_a": False,
        "e3c2_labels_joined": False, "A1_track_a_abstention_repaired": False,
    }


def build_track_c(repo: Path) -> dict[str, Any]:
    registry = read_public_jsonl(repo / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl")
    exact = sorted((row for row in registry if row["mapping_class"] == "EXACT_ONE_TO_ONE"), key=lambda row: row["bridge_first_event_uuid"])
    if len(exact) != 2:
        raise RuntimeError("TRACK_C_EXACT_LOCATOR_COUNT_MISMATCH")
    rows = []
    for alias in exact:
        event_uuid = alias["bridge_first_event_uuid"].upper()
        for arm in ("M0", "M1", "M2", "M3"):
            rows.append({
                "track": "E4-C", "arm_id": arm, "event_uuid": event_uuid,
                "reported_event_locator": event_uuid, "output": "CONSISTENT",
                "mapping_class": alias["mapping_class"],
                "certificate_grade": arm == "M3", "object_identity_claimed": False,
                "contains_evaluator_data": False,
            })
    control = load_public_json(repo / "09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/forced_ambiguous_control.json")
    negative = [{
        "track": "E4-C", "arm_id": arm, "control_id": control["control_id"],
        "mapping_class": "AMBIGUOUS", "output": "ABSTAIN_NOT_COMPARABLE",
        "object_identity_claimed": False,
    } for arm in ("M0", "M1", "M2", "M3")]
    return {
        "schema_version": "vesta.e4.track-c-public.v0.1", "scope": "EVENT_LOCATOR_ONLY",
        "rows": rows, "negative_control_rows": negative, "scientific_unit_count": 2,
        "independent_block_count": 1, "object_identity_accuracy": "NOT_EVALUABLE",
        "object_level_false_comparable": "NOT_AUTHORIZED", "labels_read": False,
    }


def build_cost_partitions(repo: Path) -> dict[str, Any]:
    source = load_public_json(repo / "09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1/cost_summary.json")
    rows = []
    for row in source["rows"]:
        total = row["wall_clock_seconds_median"]
        issuer = row["issuer_time_seconds_median"]
        verifier = row["verifier_time_seconds_median"]
        rows.append({
            "arm_id": row["arm_id"], "query_seconds_median": max(0.0, total - issuer - verifier),
            "issuer_seconds_median": issuer, "verifier_seconds_median": verifier,
            "total_e2e_seconds_median": total, "bytes_scanned_median": row["bytes_scanned_median"],
            "records_scanned_median": row["records_scanned_median"], "source_measurement": "E3A_ACCEPTED_REPETITIONS",
        })
    return {
        "schema_version": "vesta.e4.cost-partitions.v0.1", "rows": rows,
        "cache_mode": source["cache_mode"], "os_cache_control": "UNCONTROLLED_DISCLOSED",
        "efficiency_win_authorized": False,
        "cross_partition_efficiency_comparison_forbidden": "A2_QUERY_ONLY_VS_A4_TOTAL_E2E",
    }


def build_public_bundle(repo: Path, evaluator_roots_available: bool | None = None) -> dict[str, Any]:
    # evaluator_roots_available is intentionally ignored: public semantics do
    # not depend on or probe evaluator availability.  It exists only so the
    # deletion replay can explicitly exercise the absent-root condition.
    track_a = build_track_a(repo)
    return {
        "schema_version": "vesta.e4.public-analyzer-bundle.v0.1", "system_name": "VESTA",
        "track_a": track_a, "bc_ablations": build_bc_ablations(track_a),
        "track_b": build_track_b(repo), "track_c": build_track_c(repo),
        "cost": build_cost_partitions(repo),
        "evaluator_roots_accessed": False, "ground_truth_read": False,
        "evaluator_roots_available_observed": False,
    }

