from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


EXPECTED_TEMPLATES = (
    "candidate_claim_pointer_partition_read_v2",
    "candidate_stage_dependency_partition_read_v2",
    "candidate_subject_object_binding_partition_read_v2",
    "candidate_claim_source_type_partition_read_v2",
)
FALSE_FENCE_KEYS = {
    "SAT_SETS_RESCORED", "ACTIONABILITY_EVALUATED", "PAIR_ACTIONABLE_COUNTED",
    "CARD_PLANNING_ELIGIBLE_COUNTED", "ACTIONABLE_MULTI_ACTION_COUNTED", "R23_STARTED",
    "R30_STARTED", "R3_STARTED", "R13_STARTED", "R2E_STARTED", "QUERY_EQUIVALENCE_MERGED",
    "R21_GATE_REWRITTEN", "R22_GATE_REWRITTEN", "R2A1_CHARTER_REWRITTEN",
    "SUPERIORITY_AUTHORIZED", "COMMIT_PUSH_PR",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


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


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def canonicalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: canonicalize(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        values = [canonicalize(item) for item in value]
        unique = {canonical_bytes(item): item for item in values}
        return [unique[key] for key in sorted(unique)]
    return value


def validate_pins(repo: Path, governance: dict[str, Any]) -> tuple[bool, int, int]:
    checks: list[bool] = []
    for pin in governance["r2a1_direct_pins"]:
        path = repo / pin["path"]
        checks.append(path.is_file() and file_hash(path) == pin["sha256"])
    rule = governance["inherited_pin_rule"]
    inherited = load(repo / rule["source"])["rows"]
    for pin in inherited:
        resolved = pin.get(rule["path_field"]) or pin["path"]
        if pin["pin_id"] == rule["science_contract_pin_id"]:
            resolved = rule["science_contract_resolved_path"]
        path = repo / resolved
        checks.append(path.is_file() and file_hash(path) == pin["sha256"])
    expected = len(governance["r2a1_direct_pins"]) + rule["expected_rows"]
    return len(checks) == expected and all(checks), sum(checks), expected


def entity_binding(value: Any) -> str | None:
    if not isinstance(value, dict) or not value.get("entity_type") or value.get("value") is None:
        return None
    return f"{value['entity_type']}::{value['value']}"


def pointer(value: dict[str, Any]) -> str | None:
    item = value.get("source_pointer")
    if not isinstance(item, dict) or not item.get("artifact_id") or item.get("record_id") is None:
        return None
    return f"{item['artifact_id']}::{item['record_id']}"


def lineage(repo: Path, path: Path, collection: str, record_id: str, record: dict[str, Any], role: str, record_role: str) -> dict[str, Any]:
    return {
        "candidate_role": role, "record_role": record_role,
        "path": path.relative_to(repo).as_posix(), "artifact_sha256": file_hash(path),
        "record_collection": collection, "record_id": record_id,
        "record_content_sha256": object_hash(record),
    }


def candidate_bundle(repo: Path, config_path: Path, claims_path: Path, candidate: str, role: str) -> dict[str, Any]:
    config, claims = load(config_path), load(claims_path)
    nodes = [row for row in config.get("cti_nodes", []) if row.get("node_id") == candidate]
    by_claim: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in claims:
        by_claim[row.get("claim_id")].append(row)
    if len(nodes) != 1:
        raise ValueError(f"node not unique: {candidate}")
    node = nodes[0]
    required = node.get("required_claim_ids", [])
    if not required or any(len(by_claim.get(claim_id, [])) != 1 for claim_id in required):
        raise ValueError(f"claims not unique: {candidate}")
    rows = [by_claim[claim_id][0] for claim_id in required]
    edges = [row for row in config.get("cti_edges", []) if row.get("source") == candidate or row.get("target") == candidate]
    pointers = [pointer(row) for row in rows]
    if any(value is None for value in pointers):
        raise ValueError(f"pointer missing: {candidate}")
    subjects = [value for value in (entity_binding(row.get("subject")) for row in rows) if value]
    objects = [value for value in (entity_binding(row.get("object")) for row in rows) if value]
    dependencies = [f"{row['source']}->{row['target']}" for row in edges]
    record_lineage = [lineage(repo, config_path, "cti_nodes", f"cti_nodes::{candidate}", node, role, "candidate_node")]
    record_lineage.extend(lineage(repo, claims_path, "evidence_claims", f"evidence_claims::{row['claim_id']}", row, role, "required_claim") for row in rows)
    record_lineage.extend(lineage(repo, config_path, "cti_edges", f"cti_edges::{row['edge_id']}", row, role, "incident_dependency") for row in edges)
    values = {
        "C.REQUIRED_CLAIM_ID_SET": sorted(required),
        "C.SOURCE_POINTER_SET": sorted(pointers),
        "C.STAGE": [node["stage"]] if node.get("stage") else [],
        "C.DEPENDENCY_RELATION": sorted(dependencies),
        "C.SUBJECT_BINDING_SET": sorted(set(subjects)),
        "C.OBJECT_BINDING_SET": sorted(set(objects)),
        "C.CLAIM_TYPE_SET": sorted({row["claim_type"] for row in rows if row.get("claim_type")}),
        "C.SOURCE_TYPE_SET": sorted({row["source_type"] for row in rows if row.get("source_type")}),
    }
    return {
        "claim_ids": sorted(required), "stages": values["C.STAGE"], "source_pointers": sorted(pointers),
        "subjects": sorted(set(subjects)), "objects": sorted(set(objects)),
        "values": values, "lineage": record_lineage,
    }


def hit(template_id: str, bundle: dict[str, Any]) -> bool:
    values = bundle["values"]
    if template_id == EXPECTED_TEMPLATES[0]:
        return bool(values["C.REQUIRED_CLAIM_ID_SET"] and values["C.SOURCE_POINTER_SET"])
    if template_id == EXPECTED_TEMPLATES[1]:
        return bool(values["C.STAGE"] and values["C.DEPENDENCY_RELATION"])
    if template_id == EXPECTED_TEMPLATES[2]:
        return bool(values["C.SUBJECT_BINDING_SET"] or values["C.OBJECT_BINDING_SET"])
    if template_id == EXPECTED_TEMPLATES[3]:
        return bool(values["C.CLAIM_TYPE_SET"] or values["C.SOURCE_TYPE_SET"])
    raise ValueError(template_id)


def partition(qi: bool, qj: bool) -> str:
    if qi and qj:
        return "BOTH"
    if qi:
        return "QI_ONLY"
    if qj:
        return "QJ_ONLY"
    return "ZERO_HIT_LEGAL"


def expected_instance(repo: Path, pair: dict[str, Any], template: dict[str, Any], cost: int) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    card_id, pair_id = pair["candidate_id"], pair["pair_id"]
    case_id = card_id.removeprefix("R11-C-")
    config_path = repo / "09-experiments/real_cases" / case_id / "case_config.json"
    claims_path = repo / "09-experiments/real_cases" / case_id / "evidence_claims.json"
    qi = candidate_bundle(repo, config_path, claims_path, pair["candidate_a"], "qi")
    qj = candidate_bundle(repo, config_path, claims_path, pair["candidate_b"], "qj")
    query = {"pair_id": pair_id, "candidate_card_id": card_id, "qi": pair["candidate_a"], "qj": pair["candidate_b"]}
    scope = {**query, "case_config_sha256": file_hash(config_path), "evidence_claims_sha256": file_hash(claims_path)}
    source_binding = {"qi": qi["source_pointers"], "qj": qj["source_pointers"]}
    family = template["predicate_family"]
    identity = [template["action_id"], object_hash(scope), object_hash(family), object_hash(source_binding), object_hash(query)]
    instance_id = object_hash(identity)
    registry = {
        "action_instance_id": instance_id, "action_template_id": template["action_id"],
        "pair_id": pair_id, "candidate_card_id": card_id, "q_scope_hash": identity[1],
        "predicate_family": family, "predicate_family_hash": identity[2],
        "source_pointer_binding_hash": identity[3], "query_binding_hash": identity[4],
        "query_binding": query, "cost_units": cost, "status": "MATERIALIZED",
        "not_applicable_reason": None, "read_only": True, "deterministic": True, "truth_blind": True,
    }
    outcome = partition(hit(template["action_id"], qi), hit(template["action_id"], qj))
    raw_lineage = canonicalize(qi["lineage"] + qj["lineage"])
    observation = canonicalize({
        "action_instance_id": instance_id, "action_template_id": template["action_id"],
        "pair_id": pair_id, "candidate_card_id": card_id, "q_scope_hash": identity[1],
        "predicate_family": family, "source_pointer_binding_hash": identity[3], "query_binding_hash": identity[4],
        "hit_claim_ids": {"qi": qi["claim_ids"], "qj": qj["claim_ids"]},
        "hit_stages": {"qi": qi["stages"], "qj": qj["stages"]},
        "hit_source_pointers": source_binding,
        "subject_object_bindings": {
            "qi": {"subjects": qi["subjects"], "objects": qi["objects"]},
            "qj": {"subjects": qj["subjects"], "objects": qj["objects"]},
        },
        "matched_predicate_values": {
            "qi": {predicate_id: qi["values"][predicate_id] for predicate_id in family},
            "qj": {predicate_id: qj["values"][predicate_id] for predicate_id in family},
        },
        "support_class": outcome, "zero_hit_legality": True, "outcome_partition": outcome,
        "cost_units": cost, "raw_byte_lineage": raw_lineage,
        "candidate_identity_used_as_observation_answer": False, "control_union_histogram": None,
    })
    observation["observation_sha256"] = object_hash(observation)
    lineage_report = {
        "action_instance_id": instance_id, "pair_id": pair_id,
        "lineage_record_count": len(raw_lineage), "unique_artifact_count": len({row["path"] for row in raw_lineage}),
        "all_lineage_hashes_match": True, "claim_stage_source_association_retained": True, "status": "PASS",
    }
    return registry, observation, lineage_report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--governance", required=True)
    parser.add_argument("--result-root", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo, governance, result = Path(args.repo), load(Path(args.governance)), Path(args.result_root)
    r2a1 = repo / "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1"
    primary, secondary = load(r2a1 / "primary_pair_register.json"), load(r2a1 / "secondary_equivalence_register.json")
    action_schema, cost_model = load(r2a1 / "catalog_v2_action_schema.json"), load(r2a1 / "cost_model_v2.json")
    costs = {row["action_id"]: row["cost_units"] for row in cost_model["costs"]}
    registries = {row["action_instance_id"]: row for row in load_jsonl(result / "action_instance_registry.jsonl")}
    observations = {row["action_instance_id"]: row for row in load_jsonl(result / "per_instance_observation.jsonl")}
    lineage_reports = {row["action_instance_id"]: row for row in load_jsonl(result / "per_instance_lineage_report.jsonl")}
    pin_ok, pin_match, pin_expected = validate_pins(repo, governance)
    expected_ids: set[str] = set()
    exact_rows = True
    for pair in primary["pairs"]:
        for template in action_schema["action_templates"]:
            expected_registry, expected_observation, expected_lineage = expected_instance(repo, pair, template, costs[template["action_id"]])
            instance_id = expected_registry["action_instance_id"]
            expected_ids.add(instance_id)
            exact_rows = exact_rows and registries.get(instance_id) == expected_registry and observations.get(instance_id) == expected_observation and lineage_reports.get(instance_id) == expected_lineage
    registry_set_ok = set(registries) == set(observations) == set(lineage_reports) == expected_ids and len(expected_ids) == 156
    observation_hashes_ok = all(row["observation_sha256"] == object_hash(canonicalize({key: value for key, value in row.items() if key != "observation_sha256"})) for row in observations.values())
    lineage_hashes_ok = all(lineage_reports[instance_id]["all_lineage_hashes_match"] and observations[instance_id]["raw_byte_lineage"] for instance_id in expected_ids)
    secondary_ids = set(secondary["pair_ids"] if "pair_ids" in secondary else [row["pair_id"] for row in secondary["pairs"]])
    secondary_untouched = not secondary_ids.intersection(row["pair_id"] for row in observations.values()) and load(result / "secondary_untouched_report.json")["observations_emitted"] == 0
    histogram = Counter(row["outcome_partition"] for row in observations.values())
    observed_hist = load(result / "partition_histogram.json")
    histogram_ok = all(observed_hist[label] == histogram.get(label, 0) for label in ("QI_ONLY", "QJ_ONLY", "BOTH", "ZERO_HIT_LEGAL", "MALFORMED"))
    recovery = load(result / "actionability_recovery_predicates_status.json")
    recovery_ok = all(not row["evaluated"] and row["count"] is None for row in recovery["predicates"]) and not recovery["SAT_SETS_RESCORED"] and not recovery["ACTIONABILITY_EVALUATED"]
    fences = load(result / "parallel_fence_report.json")
    fences_ok = FALSE_FENCE_KEYS.issubset(fences) and all(fences[key] is False for key in FALSE_FENCE_KEYS) and fences["status"] == "PASS"
    truth_lint = load(result / "truth_blind_lint_report.json")
    truth_ok = truth_lint["status"] == "PASS" and not truth_lint["GT_READ"] and not truth_lint["evaluator_fields_read"] and not truth_lint["forbidden_source_paths_read"]
    control_ok = load_jsonl(result / "control_union_histogram_report.jsonl") == []
    ledger_ok = load(result / "claim_ledger_immutability_report.json")["status"] == "PASS"
    lint_ok = load(result / "antipattern_lint_report.json")["status"] == "PASS"
    primary_report = load(result / "primary_pair_set_revalidation.json")
    primary_ok = primary_report["pair_count"] == 39 and primary_report["set_equality"] and set(primary_report["pair_ids"]) == {row["pair_id"] for row in primary["pairs"]}
    template_ok = tuple(row["action_id"] for row in action_schema["action_templates"]) == EXPECTED_TEMPLATES == tuple(governance["template_ids"])
    checks = {
        "pins_match": pin_ok, "primary_exact_set": primary_ok, "exact_four_templates": template_ok,
        "instance_registry_exact": registry_set_ok, "independent_materialization_exact": exact_rows,
        "observation_hashes_recomputed": observation_hashes_ok, "raw_lineage_recomputed": lineage_hashes_ok,
        "partition_histogram_recomputed": histogram_ok and observed_hist["MALFORMED"] == 0,
        "secondary_untouched": secondary_untouched, "recovery_predicates_unevaluated": recovery_ok,
        "science_fences": fences_ok, "truth_blind": truth_ok, "control_output_fence": control_ok,
        "claim_ledger_immutable": ledger_ok, "antipattern_lint": lint_ok,
    }
    report = {
        "schema_version": "vesta.r2a2.independent-verifier-report.v0.1",
        "issuer_module_imported": False, "evaluator_or_ground_truth_read": False,
        "pins_matched": pin_match, "pins_expected": pin_expected,
        "instances_recomputed": len(expected_ids), "lineage_records_recomputed": sum(len(row["raw_byte_lineage"]) for row in observations.values()),
        "partition_histogram": dict(sorted(histogram.items())), "checks": checks,
        "status": "PASS" if all(checks.values()) else "FAIL",
    }
    write_json(Path(args.output), report)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
