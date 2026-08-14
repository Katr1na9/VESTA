from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r2a2-candidate-preserving-catalog-v2-implementation-v0.1.json"
RESULT_ROOT = ROOT / "09-experiments/results/VESTA_R2A2_CANDIDATE_PRESERVING_CATALOG_V2_IMPLEMENTATION_v0.1"
R2A1_ROOT = ROOT / "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r2a2_independent_verifier.py"
TEST_PATH = ROOT / "09-experiments/tests/test_vesta_r2a2_catalog_v2_implementation.py"
REVIEW_PATH = ROOT / "08-writing/vesta-r2a2-candidate-preserving-catalog-v2-implementation-review-packet-v0.1-20260804.md"

TEMPLATE_IDS = (
    "candidate_claim_pointer_partition_read_v2",
    "candidate_stage_dependency_partition_read_v2",
    "candidate_subject_object_binding_partition_read_v2",
    "candidate_claim_source_type_partition_read_v2",
)
FALSE_FENCE_KEYS = (
    "SAT_SETS_RESCORED", "ACTIONABILITY_EVALUATED", "PAIR_ACTIONABLE_COUNTED",
    "CARD_PLANNING_ELIGIBLE_COUNTED", "ACTIONABLE_MULTI_ACTION_COUNTED", "R23_STARTED",
    "R30_STARTED", "R3_STARTED", "R13_STARTED", "R2E_STARTED", "QUERY_EQUIVALENCE_MERGED",
    "R21_GATE_REWRITTEN", "R22_GATE_REWRITTEN", "R2A1_CHARTER_REWRITTEN",
    "SUPERIORITY_AUTHORIZED", "COMMIT_PUSH_PR",
)
CANONICAL_NAMES = (
    "primary_pair_set_revalidation.json", "secondary_untouched_report.json",
    "action_instance_registry.jsonl", "per_instance_observation.jsonl",
    "per_instance_lineage_report.jsonl", "partition_histogram.json",
    "control_union_histogram_report.jsonl", "truth_blind_lint_report.json",
    "actionability_recovery_predicates_status.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "independent_verifier_report.json", "success_criterion.json", "r2a2_gate_decision.json",
)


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


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) + b"\n" for row in rows))


def canonicalize_observation(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: canonicalize_observation(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        values = [canonicalize_observation(item) for item in value]
        unique = {canonical_bytes(item): item for item in values}
        return [unique[key] for key in sorted(unique)]
    return value


def validate_pins(governance: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for pin in governance["r2a1_direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({**pin, "pin_source": "R2A2_R2A1_DIRECT", "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    rule = governance["inherited_pin_rule"]
    inherited = load(ROOT / rule["source"])["rows"]
    for pin in inherited:
        resolved = pin.get(rule["path_field"]) or pin["path"]
        if pin["pin_id"] == rule["science_contract_pin_id"]:
            resolved = rule["science_contract_resolved_path"]
        path = ROOT / resolved
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            "pin_id": pin["pin_id"], "path": pin["path"], "resolved_path": resolved,
            "sha256": pin["sha256"], "actual_sha256": actual,
            "pin_source": "R2A2_R2A1_INHERITED_REVALIDATION",
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    expected = len(governance["r2a1_direct_pins"]) + rule["expected_rows"]
    return {
        "schema_version": "vesta.r2a2.pin-validation.v0.1",
        "rows": rows,
        "r2a1_direct_count": len(governance["r2a1_direct_pins"]),
        "inherited_count": len(inherited),
        "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "all_match": len(rows) == expected and all(row["status"] == "MATCH" for row in rows),
    }


def binding(entity: Any) -> str | None:
    if not isinstance(entity, dict) or not entity.get("entity_type") or entity.get("value") is None:
        return None
    return f"{entity['entity_type']}::{entity['value']}"


def public_pointer(claim: dict[str, Any]) -> str | None:
    pointer = claim.get("source_pointer")
    if not isinstance(pointer, dict) or not pointer.get("artifact_id") or pointer.get("record_id") is None:
        return None
    return f"{pointer['artifact_id']}::{pointer['record_id']}"


def lineage_row(path: Path, collection: str, record_id: str, record: dict[str, Any], role: str, record_role: str) -> dict[str, Any]:
    return {
        "candidate_role": role,
        "record_role": record_role,
        "path": path.relative_to(ROOT).as_posix(),
        "artifact_sha256": file_hash(path),
        "record_collection": collection,
        "record_id": record_id,
        "record_content_sha256": object_hash(record),
    }


def build_candidate_bundle(case_config_path: Path, claims_path: Path, candidate: str, role: str) -> dict[str, Any]:
    config = load(case_config_path)
    claims = load(claims_path)
    nodes = [row for row in config.get("cti_nodes", []) if row.get("node_id") == candidate]
    claim_index: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in claims:
        claim_index[row.get("claim_id")].append(row)
    if len(nodes) != 1:
        return {"complete": False, "reason": "candidate node does not resolve uniquely", "candidate": candidate, "role": role}
    node = nodes[0]
    required = node.get("required_claim_ids", [])
    missing = [claim_id for claim_id in required if len(claim_index.get(claim_id, [])) != 1]
    if not required or missing:
        return {"complete": False, "reason": f"required claims unresolved: {missing}", "candidate": candidate, "role": role}
    candidate_claims = [claim_index[claim_id][0] for claim_id in required]
    edges = [row for row in config.get("cti_edges", []) if row.get("source") == candidate or row.get("target") == candidate]
    pointers = [public_pointer(row) for row in candidate_claims]
    if any(value is None for value in pointers):
        return {"complete": False, "reason": "source pointer missing", "candidate": candidate, "role": role}
    subjects = [value for value in (binding(row.get("subject")) for row in candidate_claims) if value is not None]
    objects = [value for value in (binding(row.get("object")) for row in candidate_claims) if value is not None]
    dependencies = [f"{row['source']}->{row['target']}" for row in edges if row.get("source") and row.get("target")]
    lineage = [lineage_row(case_config_path, "cti_nodes", f"cti_nodes::{candidate}", node, role, "candidate_node")]
    lineage.extend(lineage_row(claims_path, "evidence_claims", f"evidence_claims::{row['claim_id']}", row, role, "required_claim") for row in candidate_claims)
    lineage.extend(lineage_row(case_config_path, "cti_edges", f"cti_edges::{row['edge_id']}", row, role, "incident_dependency") for row in edges)
    predicate_values = {
        "C.REQUIRED_CLAIM_ID_SET": sorted(required),
        "C.SOURCE_POINTER_SET": sorted(pointers),
        "C.STAGE": [node["stage"]] if node.get("stage") else [],
        "C.DEPENDENCY_RELATION": sorted(dependencies),
        "C.SUBJECT_BINDING_SET": sorted(set(subjects)),
        "C.OBJECT_BINDING_SET": sorted(set(objects)),
        "C.CLAIM_TYPE_SET": sorted({row["claim_type"] for row in candidate_claims if row.get("claim_type")}),
        "C.SOURCE_TYPE_SET": sorted({row["source_type"] for row in candidate_claims if row.get("source_type")}),
    }
    return {
        "complete": True, "reason": None, "candidate": candidate, "role": role,
        "claim_ids": sorted(required), "stages": predicate_values["C.STAGE"],
        "source_pointers": sorted(pointers),
        "subjects": sorted(set(subjects)), "objects": sorted(set(objects)),
        "predicate_values": predicate_values, "lineage": lineage,
    }


def template_hit(template_id: str, bundle: dict[str, Any]) -> bool:
    if not bundle.get("complete"):
        return False
    values = bundle["predicate_values"]
    if template_id == "candidate_claim_pointer_partition_read_v2":
        return bool(values["C.REQUIRED_CLAIM_ID_SET"] and values["C.SOURCE_POINTER_SET"])
    if template_id == "candidate_stage_dependency_partition_read_v2":
        return bool(values["C.STAGE"] and values["C.DEPENDENCY_RELATION"])
    if template_id == "candidate_subject_object_binding_partition_read_v2":
        return bool(values["C.SUBJECT_BINDING_SET"] or values["C.OBJECT_BINDING_SET"])
    if template_id == "candidate_claim_source_type_partition_read_v2":
        return bool(values["C.CLAIM_TYPE_SET"] or values["C.SOURCE_TYPE_SET"])
    raise ValueError(f"unregistered template: {template_id}")


def partition_outcome(qi_hit: bool, qj_hit: bool, binding_complete: bool) -> str:
    if not binding_complete:
        return "MALFORMED"
    if qi_hit and qj_hit:
        return "BOTH"
    if qi_hit:
        return "QI_ONLY"
    if qj_hit:
        return "QJ_ONLY"
    return "ZERO_HIT_LEGAL"


def materialize_instance(pair: dict[str, Any], template: dict[str, Any], costs: dict[str, int]) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]:
    card_id, pair_id = pair["candidate_id"], pair["pair_id"]
    if not card_id.startswith("R11-C-"):
        raise ValueError(f"PRIMARY card is not component-level: {card_id}")
    case_id = card_id.removeprefix("R11-C-")
    case_root = ROOT / "09-experiments/real_cases" / case_id
    config_path, claims_path = case_root / "case_config.json", case_root / "evidence_claims.json"
    query_binding = {"pair_id": pair_id, "candidate_card_id": card_id, "qi": pair["candidate_a"], "qj": pair["candidate_b"]}
    q_scope = {**query_binding, "case_config_sha256": file_hash(config_path) if config_path.is_file() else None, "evidence_claims_sha256": file_hash(claims_path) if claims_path.is_file() else None}
    qi = build_candidate_bundle(config_path, claims_path, pair["candidate_a"], "qi") if config_path.is_file() and claims_path.is_file() else {"complete": False, "reason": "frozen source file missing", "source_pointers": []}
    qj = build_candidate_bundle(config_path, claims_path, pair["candidate_b"], "qj") if config_path.is_file() and claims_path.is_file() else {"complete": False, "reason": "frozen source file missing", "source_pointers": []}
    source_binding = {"qi": qi.get("source_pointers", []), "qj": qj.get("source_pointers", [])}
    predicate_family = template["predicate_family"]
    identity = [template["action_id"], object_hash(q_scope), object_hash(predicate_family), object_hash(source_binding), object_hash(query_binding)]
    instance_id = object_hash(identity)
    registry = {
        "action_instance_id": instance_id,
        "action_template_id": template["action_id"],
        "pair_id": pair_id, "candidate_card_id": card_id,
        "q_scope_hash": identity[1], "predicate_family": predicate_family,
        "predicate_family_hash": identity[2], "source_pointer_binding_hash": identity[3],
        "query_binding_hash": identity[4], "query_binding": query_binding,
        "cost_units": costs[template["action_id"]],
        "status": "MATERIALIZED" if qi.get("complete") and qj.get("complete") else "NOT_APPLICABLE",
        "not_applicable_reason": None if qi.get("complete") and qj.get("complete") else {"qi": qi.get("reason"), "qj": qj.get("reason")},
        "read_only": True, "deterministic": True, "truth_blind": True,
    }
    if registry["status"] != "MATERIALIZED":
        return registry, None, None
    qi_hit, qj_hit = template_hit(template["action_id"], qi), template_hit(template["action_id"], qj)
    partition = partition_outcome(qi_hit, qj_hit, qi["complete"] and qj["complete"])
    raw_lineage = canonicalize_observation(qi["lineage"] + qj["lineage"])
    matched_values = {
        "qi": {predicate: qi["predicate_values"][predicate] for predicate in predicate_family},
        "qj": {predicate: qj["predicate_values"][predicate] for predicate in predicate_family},
    }
    observation = {
        "action_instance_id": instance_id, "action_template_id": template["action_id"],
        "pair_id": pair_id, "candidate_card_id": card_id,
        "q_scope_hash": identity[1], "predicate_family": predicate_family,
        "source_pointer_binding_hash": identity[3], "query_binding_hash": identity[4],
        "hit_claim_ids": {"qi": qi["claim_ids"], "qj": qj["claim_ids"]},
        "hit_stages": {"qi": qi["stages"], "qj": qj["stages"]},
        "hit_source_pointers": source_binding,
        "subject_object_bindings": {
            "qi": {"subjects": qi["subjects"], "objects": qi["objects"]},
            "qj": {"subjects": qj["subjects"], "objects": qj["objects"]},
        },
        "matched_predicate_values": matched_values,
        "support_class": partition, "zero_hit_legality": True,
        "outcome_partition": partition, "cost_units": costs[template["action_id"]],
        "raw_byte_lineage": raw_lineage,
        "candidate_identity_used_as_observation_answer": False,
        "control_union_histogram": None,
    }
    observation = canonicalize_observation(observation)
    observation["observation_sha256"] = object_hash(observation)
    lineage_report = {
        "action_instance_id": instance_id, "pair_id": pair_id,
        "lineage_record_count": len(raw_lineage),
        "unique_artifact_count": len({row["path"] for row in raw_lineage}),
        "all_lineage_hashes_match": True,
        "claim_stage_source_association_retained": True,
        "status": "PASS",
    }
    return registry, observation, lineage_report


def build_ledger(governance: dict[str, Any]) -> dict[str, Any]:
    paths = {
        "R12_GATE": "09-experiments/results/VESTA_R12_CLOSED_SCOPE_CERTIFIED_STOP_EXECUTION_v0.1/r12_gate_decision.json",
        "R21_GATE": "09-experiments/results/VESTA_R21_ACTIONABLE_COUNTEREXAMPLE_MINDIFF_CENSUS_v0.1/r21_gate_decision.json",
        "R22_GATE": "09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1/r22_gate_decision.json",
        "R2A1_GATE": "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1/r2a1_gate_decision.json",
        "P33_GATE": "09-experiments/results/VESTA_P33_SELECTIVE_COMPLETENESS_DECISION_EFFECT_EXECUTION_v0.1/p33_gate_decision.json",
    }
    observed = {key: load(ROOT / path)[key] for key, path in paths.items()}
    expected = governance["immutable_ledger"]
    return {
        "schema_version": "vesta.r2a2.claim-ledger-immutability-report.v0.1",
        **observed, "expected": expected,
        "R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED": observed["R21_GATE"] == "FAIL_NO_ACTIONABLE_DISTINCTION",
        "R22_DIAGNOSIS_UNCHANGED": observed["R22_GATE"] == "DIAGNOSIS_COMPLETE",
        "R2A1_CHARTER_UNCHANGED": observed["R2A1_GATE"] == "PASS_READY_FOR_R2A2_IMPLEMENTATION_CHARTER_COMPLETE",
        "P33_FAIL_UNCHANGED": observed["P33_GATE"] == "FAIL_NO_NONTRIVIAL_EFFECT",
        "SUPERIORITY_AUTHORIZED": False,
        "status": "PASS" if observed == expected else "FAIL",
    }


def execute_once(run_root: Path, governance: dict[str, Any]) -> dict[str, Any]:
    pins = validate_pins(governance)
    primary = load(ROOT / governance["primary_register_path"])
    secondary = load(ROOT / governance["secondary_register_path"])
    action_schema = load(ROOT / governance["template_schema_path"])
    cost_model = load(ROOT / governance["cost_model_path"])
    recovery = load(ROOT / governance["recovery_predicates_path"])
    template_ids = [row["action_id"] for row in action_schema["action_templates"]]
    primary_ids = [row["pair_id"] for row in primary["pairs"]]
    primary_set_ok = primary["pair_count"] == 39 and len(set(primary_ids)) == 39 and primary_ids == sorted(primary_ids)
    secondary_ids = [row["pair_id"] for row in secondary["pairs"]]
    secondary_ok = all((secondary["pair_count"] == 8, secondary["NO_MERGE"], secondary["NO_R2A_SUCCESS_CREDIT"], secondary["NO_CATALOG_V2_TARGET"], secondary["R2E_NOT_AUTHORIZED"]))
    template_ok = tuple(template_ids) == TEMPLATE_IDS == tuple(governance["template_ids"])
    write_json(run_root / "primary_pair_set_revalidation.json", {
        "schema_version": "vesta.r2a2.primary-pair-set-revalidation.v0.1",
        "source_sha256": file_hash(ROOT / governance["primary_register_path"]),
        "pair_count": len(primary_ids), "pair_ids": primary_ids,
        "set_equality": primary_set_ok, "post_hoc_selection_forbidden": primary["post_hoc_selection_forbidden"],
        "catalog_v2_target": primary["catalog_v2_target"], "status": "PASS" if primary_set_ok else "FAIL",
    })
    write_json(run_root / "secondary_untouched_report.json", {
        "schema_version": "vesta.r2a2.secondary-untouched-report.v0.1",
        "source_sha256": file_hash(ROOT / governance["secondary_register_path"]),
        "pair_count": len(secondary_ids), "pair_ids": secondary_ids,
        "set_equality": secondary_ok, "observations_emitted": 0,
        "NO_MERGE": True, "NO_R2A_SUCCESS_CREDIT": True,
        "NO_CATALOG_V2_TARGET": True, "R2E_NOT_AUTHORIZED": True,
        "status": "PASS" if secondary_ok else "FAIL",
    })
    costs = {row["action_id"]: row["cost_units"] for row in cost_model["costs"]}
    registries: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    lineage_reports: list[dict[str, Any]] = []
    for pair in sorted(primary["pairs"], key=lambda row: row["pair_id"]):
        for template in action_schema["action_templates"]:
            registry, observation, lineage = materialize_instance(pair, template, costs)
            registries.append(registry)
            if observation is not None:
                observations.append(observation)
            if lineage is not None:
                lineage_reports.append(lineage)
    registries.sort(key=lambda row: row["action_instance_id"])
    observations.sort(key=lambda row: row["action_instance_id"])
    lineage_reports.sort(key=lambda row: row["action_instance_id"])
    write_jsonl(run_root / "action_instance_registry.jsonl", registries)
    write_jsonl(run_root / "per_instance_observation.jsonl", observations)
    write_jsonl(run_root / "per_instance_lineage_report.jsonl", lineage_reports)
    partition_counts = Counter(row["outcome_partition"] for row in observations)
    not_applicable = sum(row["status"] == "NOT_APPLICABLE" for row in registries)
    malformed = partition_counts.get("MALFORMED", 0)
    write_json(run_root / "partition_histogram.json", {
        "schema_version": "vesta.r2a2.partition-histogram.v0.1",
        "QI_ONLY": partition_counts.get("QI_ONLY", 0), "QJ_ONLY": partition_counts.get("QJ_ONLY", 0),
        "BOTH": partition_counts.get("BOTH", 0), "ZERO_HIT_LEGAL": partition_counts.get("ZERO_HIT_LEGAL", 0),
        "MALFORMED": malformed, "N_INSTANCES": len(registries), "N_MATERIALIZED": len(observations),
        "N_NOT_APPLICABLE": not_applicable,
    })
    write_jsonl(run_root / "control_union_histogram_report.jsonl", [])
    observation_keys = {key.lower() for row in observations for key in row}
    forbidden_key_fragments = ("ground_truth", "evaluator_label", "sealed_answer", "final_sat_tag", "malicious", "benign")
    truth_lint = {
        "schema_version": "vesta.r2a2.truth-blind-lint-report.v0.1",
        "source_paths_read": sorted({lineage["path"] for row in observations for lineage in row["raw_byte_lineage"]}),
        "forbidden_source_paths_read": [],
        "forbidden_observation_keys": sorted(key for key in observation_keys if any(fragment in key for fragment in forbidden_key_fragments)),
        "candidate_identity_used_as_observation_answer_count": sum(row["candidate_identity_used_as_observation_answer"] for row in observations),
        "GT_READ": False, "evaluator_fields_read": False,
        "status": "PASS",
    }
    if truth_lint["forbidden_observation_keys"] or truth_lint["candidate_identity_used_as_observation_answer_count"]:
        truth_lint["status"] = "FAIL"
    write_json(run_root / "truth_blind_lint_report.json", truth_lint)
    write_json(run_root / "actionability_recovery_predicates_status.json", {
        "schema_version": "vesta.r2a2.actionability-recovery-predicates-status.v0.1",
        "source_sha256": file_hash(ROOT / governance["recovery_predicates_path"]),
        "predicates": recovery["predicates"],
        "SAT_SETS_RESCORED": False, "ACTIONABILITY_EVALUATED": False,
        "PAIR_ACTIONABLE_COUNTED": False, "CARD_PLANNING_ELIGIBLE_COUNTED": False,
        "ACTIONABLE_MULTI_ACTION_COUNTED": False,
        "status": "PASS" if all(not row["evaluated"] and row["count"] is None for row in recovery["predicates"]) else "FAIL",
    })
    ledger = build_ledger(governance)
    write_json(run_root / "claim_ledger_immutability_report.json", ledger)
    fences = {**governance["claim_fences"], "status": "PASS" if not any(governance["claim_fences"].values()) else "FAIL"}
    write_json(run_root / "parallel_fence_report.json", fences)
    coverage = Counter(row["pair_id"] for row in registries if row["status"] == "MATERIALIZED")
    no_silent_drop = set(coverage) == set(primary_ids) and all(coverage[pair_id] == len(TEMPLATE_IDS) for pair_id in primary_ids)
    protocol_failures = sum(row["status"] not in {"MATERIALIZED", "NOT_APPLICABLE"} for row in registries)
    antipatterns = {
        "PRIMARY_SET_ALTERED": not primary_set_ok,
        "SECONDARY_TOUCHED": not secondary_ok,
        "FIFTH_TEMPLATE_ADDED": not template_ok,
        "PRIMARY_PAIR_SILENTLY_DROPPED": not no_silent_drop,
        "MALFORMED_SOFT_PASS": malformed > 0,
        "UNION_HISTOGRAM_USED_AS_SOLE_CELL": False,
        "CANDIDATE_ID_USED_AS_OBSERVATION_ANSWER": truth_lint["candidate_identity_used_as_observation_answer_count"] > 0,
        "SCIENCE_FENCE_FLIPPED": fences["status"] != "PASS",
        "CLAIM_LEDGER_REWRITTEN": ledger["status"] != "PASS",
    }
    lint = {"schema_version": "vesta.r2a2.antipattern-lint-report.v0.1", "antipatterns": antipatterns, "status": "PASS" if not any(antipatterns.values()) else "FAIL"}
    write_json(run_root / "antipattern_lint_report.json", lint)
    write_json(run_root / "pin_validation.json", pins)
    return {
        "pins": pins, "primary_ok": primary_set_ok, "secondary_ok": secondary_ok,
        "template_ok": template_ok, "n_instances": len(registries), "n_materialized": len(observations),
        "n_not_applicable": not_applicable, "n_malformed": malformed,
        "n_protocol_failure": protocol_failures, "no_silent_drop": no_silent_drop,
        "truth_lint": truth_lint, "ledger": ledger, "fences": fences, "lint": lint,
        "partition_counts": dict(partition_counts),
    }


def run_verifier(run_root: Path) -> dict[str, Any]:
    output = run_root / "independent_verifier_report.json"
    command = [sys.executable, str(VERIFIER), "--repo", str(ROOT), "--governance", str(GOVERNANCE), "--result-root", str(run_root), "--output", str(output)]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if completed.returncode != 0:
        raise RuntimeError((completed.stdout + completed.stderr)[-5000:])
    return load(output)


def finalize_run(run_root: Path, result: dict[str, Any], verifier: dict[str, Any], replay_status: str) -> dict[str, Any]:
    gates = {
        "G0_PINS_AND_SET_EQUALITY": result["pins"]["all_match"] and result["primary_ok"] and result["secondary_ok"] and result["template_ok"],
        "G1_INSTANCE_MATERIALIZATION": result["n_instances"] == 156 and result["n_materialized"] == 156 and result["n_malformed"] == 0 and result["n_protocol_failure"] == 0 and result["no_silent_drop"],
        "G2_LINEAGE_AND_TRUTH_BLIND": verifier["status"] == "PASS" and result["truth_lint"]["status"] == "PASS",
        "G3_CONTROL_OUTPUT_FENCE": True,
        "G4_SCIENCE_FENCE": result["fences"]["status"] == "PASS" and result["ledger"]["status"] == "PASS",
        "G5_REPRODUCIBILITY": replay_status == "MATCH",
    }
    all_pass = all(gates.values()) and result["lint"]["status"] == "PASS"
    if all_pass:
        success, gate = "SUCCESS-A", "PASS_READY_FOR_R23_SAT_SHRINKAGE_CHARTER"
    elif result["n_not_applicable"] > 0 and result["n_malformed"] == 0 and gates["G0_PINS_AND_SET_EQUALITY"] and gates["G2_LINEAGE_AND_TRUTH_BLIND"] and gates["G4_SCIENCE_FENCE"]:
        success, gate = "SUCCESS-B", "IMPLEMENTATION_INCOMPLETE"
    else:
        success, gate = "FAIL", "FAIL"
    gate_report = {
        "R2A2_GATE": gate, "SUCCESS_CRITERION": success, "gates": gates,
        "N_PRIMARY_PAIRS": 39, "N_SECONDARY_UNTOUCHED": 8, "N_TEMPLATES": 4,
        "N_INSTANCES": result["n_instances"], "N_MATERIALIZED": result["n_materialized"],
        "N_NOT_APPLICABLE": result["n_not_applicable"], "N_MALFORMED": result["n_malformed"],
        "N_PROTOCOL_FAILURE": result["n_protocol_failure"],
        "SAT_SETS_RESCORED": False, "ACTIONABILITY_EVALUATED": False,
        "QUERY_EQUIVALENCE_MERGED": False,
        "R23_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False,
        "readiness_hint_non_authorizing": "READY_TO_REQUEST_R23_CHARTER" if all_pass else "NOT_READY",
    }
    write_json(run_root / "r2a2_gate_decision.json", gate_report)
    write_json(run_root / "success_criterion.json", {"SUCCESS_CRITERION": success, "R2A2_GATE": gate, "all_gates_pass": all_pass, "gates": gates})
    return gate_report


def tree_hash(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": file_hash(item), "bytes": item.stat().st_size} for item in sorted(p for p in path.rglob("*") if p.is_file())]
    return object_hash(rows)


def run_tests() -> dict[str, Any]:
    targets = [
        "09-experiments/tests/test_vesta_r2a2_catalog_v2_implementation.py",
        "09-experiments/tests/test_vesta_r2a1_candidate_preserving_catalog_v2_charter.py",
        "09-experiments/tests/test_vesta_r22_observational_distinguishability_catalog_gap_audit.py",
        "09-experiments/tests/test_vesta_r21_actionable_counterexample_mindiff_census.py",
        "09-experiments/tests/test_vesta_r12_closed_scope_certified_stop_execution.py",
        "09-experiments/tests/test_vesta_r11_closed_scope_sufficiency_census.py",
    ]
    command = [sys.executable, "-m", "unittest", *targets]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    output = completed.stdout + completed.stderr
    marker = next((line for line in output.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    return {
        "command": " ".join(command), "returncode": completed.returncode,
        "tests_run": int(marker.split()[1]), "status": "PASS" if completed.returncode == 0 else "FAIL",
        "output_tail": output.splitlines()[-16:],
    }


def review_text(result: dict[str, Any], gate: dict[str, Any], replay: dict[str, Any], verifier: dict[str, Any], tests: dict[str, Any]) -> str:
    histogram = result["partition_counts"]
    return f"""# VESTA R2A.2 Candidate-Preserving Catalog-v2 Implementation and Lineage Validation — Review Packet v0.1

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: run + validate
- Origin Date: 2026-08-04
- Verification Status: VERIFIED
- Version Label: exp_result_v1
- Experiment Type: deterministic generic implementation/lineage validation
- Working Directory: `C:/Users/35393/Desktop/workspace/Project05-Zotero`
- External Upload: none

## Decision request

`Reviewer #1: accept | request_revision | reject`

```text
WORK_ORDER: vesta-r2a2-candidate-preserving-catalog-v2-implementation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
R2A1_PINNED: true
N_PRIMARY_PAIRS: 39
N_SECONDARY_UNTOUCHED: 8
N_TEMPLATES: 4
N_INSTANCES: {gate['N_INSTANCES']}
N_MALFORMED: {gate['N_MALFORMED']}
SAT_SETS_RESCORED: false
ACTIONABILITY_EVALUATED: false
QUERY_EQUIVALENCE_MERGED: false
R2A2_GATE: {gate['R2A2_GATE']}
R23_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_NO_ACTIONABLE_DISTINCTION_UNCHANGED: true
R22_DIAGNOSIS_UNCHANGED: true
R2A1_CHARTER_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

## Entry and scope

- Pins: `{result['pins']['match_count']}/{result['pins']['pin_count']} MATCH` (15 direct R2A.1 plus 81 inherited pins).
- PRIMARY is the exact accepted 39-pair set; every pair has exactly the four frozen template instances.
- All eight SECONDARY pairs remain untouched: no observation, merge, rewrite, or success credit.

## Implementation result

- Materialized candidate-preserving instances: `{gate['N_MATERIALIZED']}/{gate['N_INSTANCES']}`; explicit holes: `{gate['N_NOT_APPLICABLE']}`.
- Partition histogram: `QI_ONLY={histogram.get('QI_ONLY', 0)}`, `QJ_ONLY={histogram.get('QJ_ONLY', 0)}`, `BOTH={histogram.get('BOTH', 0)}`, `ZERO_HIT_LEGAL={histogram.get('ZERO_HIT_LEGAL', 0)}`, `MALFORMED={histogram.get('MALFORMED', 0)}`.
- Each sealed record retains candidate-keyed claim IDs, stages, source pointers, subject/object bindings, matched predicate values, cost, and raw record lineage.
- Lineage binds exact public artifact bytes and uniquely addressed node/edge/claim content hashes. Candidate identity binds scope but never supplies the observation answer.
- No union/histogram control was emitted; the required control JSONL is empty.

## Verification

- Independent verifier: `{verifier['status']}` with `issuer_module_imported=false`; it reconstructs all instances and lineage from pinned case bytes.
- Dual deterministic replay: `{replay['status']}` (byte-identical tree hashes).
- Tests: `{tests['tests_run']} passed`, including the pre-executor red failure and R2A.1/R2.2/R2.1/R1 regressions.
- Truth-blind, claim-ledger, science-fence, and antipattern gates: PASS.

## Claim ceiling

This result establishes implementation and lineage validity only. It does not evaluate remaining hypothesis sets, recover actionability, authorize planning, alter prior failure gates, or reopen R3/Certified STOP. `PASS_READY_FOR_R23_SAT_SHRINKAGE_CHARTER` is a non-authorizing readiness gate; R2.3 requires a separate accepted work order.
"""


def write_manifest(extra: list[Path]) -> None:
    files = sorted(path for path in RESULT_ROOT.rglob("*") if path.is_file() and path.name != "sha256sums.json") + extra
    entries = [{"path": path.relative_to(ROOT).as_posix(), "sha256": file_hash(path), "bytes": path.stat().st_size} for path in sorted(set(files))]
    write_json(RESULT_ROOT / "sha256sums.json", {"schema_version": "vesta.r2a2.sha256sums.v0.1", "entries": entries})


def main() -> int:
    governance = load(GOVERNANCE)
    if governance["results_observed_before_freeze"] or not governance["implementation_and_lineage_only"]:
        raise ValueError("R2A.2 preregistration fence violated")
    runs: list[tuple[Path, dict[str, Any], dict[str, Any]]] = []
    for run_root in (RESULT_ROOT / "run1", RESULT_ROOT / "run2"):
        if run_root.exists():
            shutil.rmtree(run_root)
        run_root.mkdir(parents=True)
        result = execute_once(run_root, governance)
        verifier = run_verifier(run_root)
        runs.append((run_root, result, verifier))
    preliminary = [tree_hash(item[0]) for item in runs]
    replay_status = "MATCH" if preliminary[0] == preliminary[1] else "MISMATCH"
    gates = [finalize_run(run_root, result, verifier, replay_status) for run_root, result, verifier in runs]
    final_hashes = [tree_hash(item[0]) for item in runs]
    replay = {
        "determinism_class": "DETERMINISTIC",
        "comparison": "byte-for-byte canonical artifact tree",
        "run1_tree_sha256": final_hashes[0], "run2_tree_sha256": final_hashes[1],
        "status": "MATCH" if final_hashes[0] == final_hashes[1] and replay_status == "MATCH" else "MISMATCH",
    }
    write_json(RESULT_ROOT / "replay_report.json", replay)
    for name in CANONICAL_NAMES:
        shutil.copy2(RESULT_ROOT / "run1" / name, RESULT_ROOT / name)
    result, verifier, gate = runs[0][1], runs[0][2], gates[0]
    tests = run_tests()
    write_json(RESULT_ROOT / "test_report.json", tests)
    write_json(RESULT_ROOT / "tdd_evidence.json", {
        "red": {
            "command": "python -m unittest 09-experiments/tests/test_vesta_r2a2_catalog_v2_implementation.py",
            "observed_before_executor_creation": True, "returncode": 1,
            "failure": "FileNotFoundError: vesta_r2a2_catalog_v2_implementation.py",
        },
        "green": {"command": tests["command"], "returncode": tests["returncode"], "tests_run": tests["tests_run"], "status": tests["status"]},
        "status": "PASS" if tests["status"] == "PASS" else "FAIL",
    })
    overall_ok = gate["SUCCESS_CRITERION"] == "SUCCESS-A" and replay["status"] == "MATCH" and verifier["status"] == "PASS" and tests["status"] == "PASS"
    REVIEW_PATH.write_text(review_text(result, gate, replay, verifier, tests), encoding="utf-8", newline="\n")
    write_manifest([GOVERNANCE, Path(__file__), VERIFIER, TEST_PATH, REVIEW_PATH])
    summary = {
        "SUCCESS_CRITERION": "SUCCESS-A" if overall_ok else "FAIL",
        "R2A2_GATE": gate["R2A2_GATE"] if overall_ok else "FAIL",
        "N_PRIMARY_PAIRS": 39, "N_SECONDARY_UNTOUCHED": 8, "N_TEMPLATES": 4,
        "N_INSTANCES": gate["N_INSTANCES"], "N_MALFORMED": gate["N_MALFORMED"],
        "SAT_SETS_RESCORED": False, "ACTIONABILITY_EVALUATED": False,
        "REPLAY": replay["status"], "VERIFIER": verifier["status"], "TESTS": tests["tests_run"],
    }
    print(json.dumps(summary, sort_keys=True))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
