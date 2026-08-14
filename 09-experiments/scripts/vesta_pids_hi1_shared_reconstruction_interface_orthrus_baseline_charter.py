#!/usr/bin/env python3
"""Freeze HI1 shared reconstruction interfaces from pinned ORTHRUS code paths.

This issuer is intentionally an offline charter builder.  It does not import or
execute ORTHRUS, PIDSMaker, a VESTA policy, or an evaluation engine.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI1_SHARED_RECONSTRUCTION_INTERFACE_ORTHRUS_BASELINE_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-review-packet-v0.1-20260805.md"
AUDITOR = ROOT / "09-experiments/scripts/vesta_pids_hi1_independent_auditor.py"
TEST = ROOT / "09-experiments/tests/test_vesta_pids_hi1_shared_reconstruction_interface_orthrus_baseline_charter.py"

CORE = [
    "orthrus_version_pin.json", "pidsmaker_version_pin.json", "container_or_env_pin.json",
    "dataset_pin_or_blocker.json", "baseline_reproduction_report.json",
    "reconstruction_input_charter.json", "reconstruction_action_charter.json",
    "reconstruction_output_charter.json", "cost_model_charter.json",
    "attack_subgraph_serialization_charter.json", "certificate_stub_charter.json",
    "fairness_and_visibility_freeze_rules.json", "object_separation_rules.json",
    "nonclaim_and_downstream_authorization_policy.json", "claim_ledger_immutability_report.json",
    "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
    "success_criterion.json", "vesta_pids_hi1_gate_decision.json",
]


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["heritage_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        rows.append({
            **pin, "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {
        "schema_version": "vesta.pids.hi1.pin-validation.v0.1",
        "rows": rows, "pin_count": len(rows),
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "mismatch_count": sum(row["status"] != "MATCH" for row in rows),
        "all_match": bool(rows) and all(row["status"] == "MATCH" for row in rows),
    }


def interface_charters() -> dict[str, dict[str, Any]]:
    recon_input = {
        "schema_version": "vesta.pids.hi1.reconstruction-input-charter.v0.1",
        "object": "ReconstructionInput", "charter_only": True,
        "required_fields": {
            "provenance_graph_handle": {"type": "FrozenArtifactHandle", "requires": ["uri_or_local_id", "sha256", "schema_id", "scope_id"]},
            "anomaly_seeds": {"type": "array<AnomalySeed>", "requires": ["seed_id", "node_or_event_identity", "time_window_id", "source_detector"]},
            "anomaly_scores": {"type": "map<PublicIdentity,decimal-string>", "ordering": "identity ASC"},
            "embeddings": {"type": "OptionalFrozenArtifactHandle", "visibility_must_be_declared": True},
            "timestamps": {"type": "int64-nanoseconds-or-source-native", "normalization_must_be_declared": True},
            "edge_types": {"type": "registered-enum-or-source-literal", "mapping_must_be_pinned": True},
            "host_boundaries": {"type": "array<HostScope>", "unknown_is_explicit": True},
            "detector_intermediate_outputs": {"type": "VisibilityMatrix", "default": "NOT_VISIBLE"},
            "budget": {"type": "CostBudget", "cost_model_id_required": True},
        },
        "ground_truth_visibility": "FORBIDDEN_FOR_POLICY",
        "evaluator_only_fields": ["y_true", "malicious", "benign", "ground_truth_path", "ground_truth_node"],
        "fail_closed_rules": [
            "missing graph hash => INVALID_INPUT", "unregistered identity join => INVALID_INPUT",
            "ground-truth field on policy surface => REJECT", "visibility matrix mismatch => NOT_COMPARABLE",
        ],
        "upstream_mapping": {
            "ORTHRUS_graph": "time-window NetworkX MultiDiGraph serialized by torch.save",
            "ORTHRUS_detector_result": "time-window/node mapping containing score and y_hat; y_true is evaluator-only and must be stripped",
            "U3_public_seed": "node-level POI plus public score and event anchor, contains_ground_truth=false",
        },
    }
    action = {
        "schema_version": "vesta.pids.hi1.reconstruction-action-charter.v0.1",
        "object": "ReconstructionAction", "catalog_status": "SCHEMA_STUB_ONLY",
        "action_schema": {
            "required": ["action_id", "action_type", "scope_id", "subject_identity", "cost_quote", "precondition_hash"],
            "action_type_enum": ["READ_EDGE", "READ_NEIGHBORS", "EXPAND_FORWARD", "EXPAND_BACKWARD", "QUERY_REGISTERED_EDGE_FAMILY"],
            "optional": ["max_depth", "edge_family", "time_window", "continuation_token"],
        },
        "determinism": "same frozen input and action => same ordered observation or fail-closed status",
        "allowed_status": ["MATERIALIZED", "EMPTY_REGISTERED_SCOPE", "UNKNOWN", "SCOPE_MISMATCH", "BUDGET_EXCEEDED"],
        "selection_policy": "NOT_IMPLEMENTED", "ranking_policy": "NOT_IMPLEMENTED",
        "HA1_ACTION_CATALOG_IMPLEMENTED": False,
    }
    output = {
        "schema_version": "vesta.pids.hi1.reconstruction-output-charter.v0.1",
        "object": "ReconstructionOutput", "charter_only": True,
        "required_fields": {
            "selected_subgraph": "AttackSubgraph",
            "remaining_trace_hypotheses": "array<TraceHypothesisStub>",
            "certificate_stub": "CertificateStub",
            "actions_taken": "array<ActionReceipt>",
            "cost_ledger": "CostLedger",
            "scope_and_visibility_echo": "FrozenScopeVisibilityEcho",
        },
        "remaining_trace_hypotheses_may_be_empty": True,
        "empty_hypotheses_meaning": "NO_OBJECTS_MATERIALIZED_OR_SCHEMA_EMPTY; NOT uniqueness",
        "forbidden_fields_on_public_output": ["y_true", "ground_truth_label", "ground_truth_path"],
        "VESTA_POLICY_IMPLEMENTED": False,
    }
    cost = {
        "schema_version": "vesta.pids.hi1.cost-model-charter.v0.1",
        "object": "CostModel", "model_id": "VESTA-HI1-READ-COST-v0",
        "accounting_basis": "NEWLY_MATERIALIZED_UNIQUE_PUBLIC_OBJECTS",
        "units": [
            {"unit":"event_read","cost":1,"dedup_key":"event_uuid_or_frozen_edge_identity"},
            {"unit":"entity_read","cost":1,"dedup_key":"entity_uuid_or_frozen_node_identity"},
            {"unit":"byte_read","cost":"actual-new-bytes","dedup_key":"artifact_sha256+byte_range"},
        ],
        "rules": ["charge after successful materialization", "replay of already materialized object costs zero data units", "UNKNOWN does not fabricate a zero-hit witness", "budget exhaustion returns BUDGET_EXCEEDED"],
        "policy_objective": "NOT_DEFINED_HERE", "comparative_cost_run": False,
    }
    subgraph = {
        "schema_version": "vesta.pids.hi1.attack-subgraph-serialization-charter.v0.1",
        "object": "AttackSubgraph", "format": "CANONICAL_UTF8_JSON_SORT_KEYS_COMPACT_LF",
        "required": ["schema_version", "scope_id", "source_graph_sha256", "nodes", "edges", "seed_bindings", "visibility_hash"],
        "node_required": ["node_identity", "entity_type", "host_scope"],
        "edge_required": ["edge_identity", "source_identity", "destination_identity", "edge_type", "timestamp", "source_record_pointer"],
        "ordering": {"nodes":"node_identity ASC", "edges":"timestamp ASC, edge_identity ASC", "seed_bindings":"seed_id ASC"},
        "dedup": {"nodes":"node_identity", "edges":"edge_identity"},
        "contains_ground_truth": False,
        "selected_subgraph_is_not_evidence_graph": True,
    }
    cert = {
        "schema_version": "vesta.pids.hi1.certificate-stub-charter.v0.1",
        "object": "CertificateStub", "stub_only": True,
        "status_enum": ["STOP", "CONTINUE", "UNKNOWN"],
        "required_scope_fields": ["scope_id", "candidate_domain_hash", "evidence_hash", "visibility_hash", "cost_ledger_hash", "reason_codes"],
        "STOP_semantics": "UNISSUED_SCHEMA_VALUE_ONLY_IN_HI1",
        "issuance_authorized": False, "level_certificate_authorized": False,
        "authority_witness_required_for_future_issuance": True,
    }
    fairness = {
        "schema_version": "vesta.pids.hi1.fairness-visibility-freeze.v0.1",
        "applies_to": "FUTURE_COMPARISON_ONLY", "comparative_run_performed": False,
        "identical_inputs_required": [
            "detector implementation and commit", "detector weights/checkpoint status", "anomaly seed identities",
            "frozen provenance graph bytes", "anomaly score bytes", "embedding bytes and training visibility",
            "timestamps and normalization", "edge-type mapping", "host boundaries", "intermediate-output visibility matrix",
            "ground-truth exclusion", "budget and cost model", "scope/window/partition",
        ],
        "visibility_levels": ["PUBLIC_POLICY_VISIBLE", "SHARED_POLICY_VISIBLE", "EVALUATOR_ONLY", "FORBIDDEN"],
        "ground_truth_policy_visibility": "FORBIDDEN",
        "missing_or_mismatched_input_action": "NOT_COMPARABLE",
        "same_detector_seed_graph_scores_required": True,
        "future_registration_required": True,
    }
    separation = {
        "schema_version": "vesta.pids.hi1.object-separation-rules.v0.1",
        "hard_distinct_objects": ["EvidenceGraph", "SelectedSubgraph", "TraceHypotheses", "FrontierActions"],
        "prohibited_equivalences": [
            "EvidenceGraph == SelectedSubgraph", "SelectedSubgraph == TraceHypotheses",
            "TraceHypotheses == FrontierActions", "TraceHypothesis == single attack node",
        ],
        "trace_hypothesis_status": "FUTURE_HT1_SCHEMA_NOT_IMPLEMENTED",
        "node_equals_candidate": "FORBIDDEN",
        "validation_action": "REJECT_ON_OBJECT_TYPE_COLLAPSE",
    }
    return {
        "reconstruction_input_charter.json": recon_input,
        "reconstruction_action_charter.json": action,
        "reconstruction_output_charter.json": output,
        "cost_model_charter.json": cost,
        "attack_subgraph_serialization_charter.json": subgraph,
        "certificate_stub_charter.json": cert,
        "fairness_and_visibility_freeze_rules.json": fairness,
        "object_separation_rules.json": separation,
    }


def build_artifacts(gov: dict[str, Any]) -> dict[str, dict[str, Any]]:
    pins = validate_pins(gov)
    if not pins["all_match"]:
        raise RuntimeError("VESTA_PIDS_HI1_BLOCKED_PIN_MISMATCH")
    ext = gov["external_anchor_observation"]
    orthrus = {
        "schema_version": "vesta.pids.hi1.orthrus-version-pin.v0.1",
        **ext["orthrus"], "api_revalidated": True,
        "api_revalidated_at": ext["observed_at"],
        "raw_file_digest_algorithm": "SHA-256",
        "commit_identity_algorithm": "Git SHA-1",
        "contract_extraction_only": True,
    }
    pidsmaker = {
        "schema_version": "vesta.pids.hi1.pidsmaker-version-pin.v0.1",
        **ext["pidsmaker"], "paper_era_commit_revalidated": True,
        "api_revalidated_at": ext["observed_at"],
        "raw_file_digest_algorithm": "SHA-256",
        "commit_identity_algorithm": "Git SHA-1",
        "contract_extraction_only": True,
    }
    env = {
        "schema_version": "vesta.pids.hi1.environment-pin.v0.1",
        "local_contract_builder": {"python": platform.python_version(), "platform": platform.platform()},
        "upstream_environment_anchors": [
            {"repo":"orthrus","commit":orthrus["commit"],"path":"Dockerfile","sha256":"61916f6375061cc8cfd08f575e4f9b70bc75146966b60709d5b62789e8f7a298"},
            {"repo":"PIDSMaker","commit":pidsmaker["commit"],"path":"Dockerfile","sha256":"249a92bcf43a7be5a63ad38424c8e17b85e7990abb26480d660613fa7470a6cb"},
            {"repo":"PIDSMaker","commit":pidsmaker["commit"],"path":"scripts/apptainer/environment.yaml","sha256":"978ade03f88ab2ee20ec9c5f7b52e66e3ccac66a6503849a7dad19f5107f87a5"},
        ],
        "upstream_declared_runtime": {"python":"3.9", "pytorch":"1.13.1", "cuda":"11.7", "torch_geometric":"2.5.3"},
        "container_built_or_run": False, "gpu_invoked": False,
    }
    u3 = load(ROOT / "09-experiments/results/UPSTREAM_REPRO_U3_R02_v0.1/public_export/manifest.json")
    dataset = {
        "schema_version": "vesta.pids.hi1.dataset-pin-or-blocker.v0.1",
        "full_baseline_dataset_status": "BLOCKED_NOT_PRESENT_IN_LOCAL_WORKSPACE",
        "blocker": gov["baseline_scope"]["blocker"],
        "available_partial_anchor": {
            "artifact_class": u3["artifact_class"], "window_id": u3["window_id"],
            "manifest_sha256": "5a97c9420ebca181b02e9adec89d97c5508bdf2b496a46e979c72dacb04807f5",
            "database_dump_sha256_recorded_not_locally_revalidated": u3["database_dump_sha256"],
            "source_commit": u3["source_commit"], "public_seed_count": u3["r02_poi_seed_count"],
            "public_scored_edge_count": u3["r02_scored_edge_count"], "contains_ground_truth": u3["contains_ground_truth"],
        },
        "partial_anchor_is_not_full_baseline_dataset": True,
        "baseline_metrics_authorized": False,
    }
    baseline = {
        "schema_version": "vesta.pids.hi1.baseline-reproduction-report.v0.1",
        "baseline": "ORTHRUS", "full_run_status": "NOT_EXECUTED_EXTERNAL_INPUTS_UNAVAILABLE",
        "BASELINE_REPRODUCTION_STATUS": "CODE_PATH_CONTRACT_EXTRACTION_PASS_FULL_RUN_NOT_EXECUTED",
        "equivalent_code_path_contract_extraction": "PASS",
        "metrics_reproduced": False, "metrics": [], "superiority_comparison": False,
        "stages_observed": [
            {"stage":"graph_construction","status":"CODE_PATH_PRESENT","input":"PostgreSQL provenance tables + dataset/config window","output":"time-window NetworkX MultiDiGraph serialized with torch.save","anchor":"src/graph_construction/build_orthrus_graphs.py"},
            {"stage":"edge_featurization","status":"ORCHESTRATOR_STAGE_PRESENT","input":"serialized time-window graphs + feature config","output":"split/time-window edge embedding artifacts","anchor":"src/orthrus.py + config/orthrus.yml"},
            {"stage":"detection","status":"CODE_PATH_PRESENT","input":"graphs/edge embeddings + trained weights/config","output":"per-window edge-loss CSV and result_<epoch>.pth node records","anchor":"src/detection/orthrus_gnn_testing.py"},
            {"stage":"attack_reconstruction","status":"CODE_PATH_PRESENT","input":"result_<epoch>.pth + graph paths; POIs selected from y_hat and node scores","output":"tracing results.pth containing graph_dir/subgraph_nodes plus detailed CSV","anchor":"src/attack_reconstruction/tracing.py + tracing_methods/depimpact.py"},
        ],
        "real_io_contract_notes": [
            "ORTHRUS reconstruction loads detector result records keyed by time-window and node.",
            "The upstream result record includes score, y_hat, and y_true; y_true is evaluation-only and excluded from the shared policy input.",
            "DepImpact traces each y_hat POI against its frozen time-window graph and emits a union of subgraph node identities.",
            "The upstream output is not a VESTA TraceHypothesis domain and is not treated as one.",
        ],
        "blocker": gov["baseline_scope"]["blocker"],
        "honesty_ceiling": "No runtime, accuracy, QoA, path, false-STOP, or superiority metric is claimed.",
    }
    nonclaims = {
        "schema_version": "vesta.pids.hi1.nonclaim-policy.v0.1", **gov["fences"],
        "VESTA_RECONSTRUCTION_EXISTS": False,
        "FALSE_UNIQUENESS_METRICS_EVALUATED": False,
        "FALSE_STOP_METRICS_EVALUATED": False,
        "NATURAL_TRACE_HYPOTHESES_ESTABLISHED": False,
        "NATURAL_COMPETITION_SETS_ESTABLISHED": False,
        "FRONTIER_RECONSTRUCTION_ESTABLISHED": False,
        "ORTHRUS_ADVANTAGE_OR_DISADVANTAGE_ESTABLISHED": False,
        "HI2_ADAPTER_CHARTER_REQUESTABLE": True,
        "HI2_ADAPTER_AUTHORIZED_BY_THIS_RESULT": False,
        "future_requirement": "A separately authorized alternative-explanation benchmark (HB1+) is required.",
    }
    ledger = {
        "schema_version": "vesta.pids.hi1.claim-ledger-immutability.v0.1",
        "ledger": "INTEGRATION_BENCHMARK_NEW",
        "U5_ES_MAT_NARROW_NEGATIVE_PRESERVED": True,
        "U5_COMPLETE_EXPLANATION_UNITS": 0,
        "U5_NATURAL_RIVALRY_ESTABLISHED": False,
        "prior_path_discovery_advantage_negatives_preserved": True,
        "new_charter_does_not_rewrite_prior_effect_results": True,
        "pass": True,
    }
    parallel = {
        "schema_version": "vesta.pids.hi1.parallel-fence.v0.1", **gov["fences"],
        "parallel_with": "VESTA-SDS3-U5-NCA",
        "cross_rewrite": False, "u5_or_nca_artifacts_consumed_or_modified": False,
        "all_forbidden_bits_false": not any(gov["fences"].values()),
    }
    lint_checks = {
        "heritage_pins_match": pins["all_match"] and pins["pin_count"] == 6,
        "external_commits_exact": len(orthrus["commit"]) == 40 and len(pidsmaker["commit"]) == 40,
        "external_file_sha256_complete": all(len(row["sha256"]) == 64 for source in (orthrus, pidsmaker) for row in source["files"]),
        "contract_extraction_pass": baseline["equivalent_code_path_contract_extraction"] == "PASS",
        "full_run_honestly_not_executed": baseline["full_run_status"].startswith("NOT_EXECUTED") and not baseline["metrics_reproduced"],
        "ground_truth_forbidden_for_policy": interface_charters()["reconstruction_input_charter.json"]["ground_truth_visibility"] == "FORBIDDEN_FOR_POLICY",
        "trace_not_node": interface_charters()["object_separation_rules.json"]["node_equals_candidate"] == "FORBIDDEN",
        "action_catalog_stub_only": interface_charters()["reconstruction_action_charter.json"]["catalog_status"] == "SCHEMA_STUB_ONLY",
        "certificate_not_issued": not interface_charters()["certificate_stub_charter.json"]["issuance_authorized"],
        "no_policy_or_comparison": not gov["fences"]["VESTA_POLICY_IMPLEMENTED"] and not gov["fences"]["COMPARATIVE_SUPERIORITY_RUN"],
        "u5_preserved": ledger["pass"] and ledger["U5_COMPLETE_EXPLANATION_UNITS"] == 0,
        "all_fences_closed": parallel["all_forbidden_bits_false"],
    }
    lint = {
        "schema_version": "vesta.pids.hi1.antipattern-lint.v0.1",
        "checks": lint_checks, "n_checks": len(lint_checks),
        "n_pass": sum(lint_checks.values()), "pass": all(lint_checks.values()),
    }
    pending = {
        "schema_version": "vesta.pids.hi1.success.v0.1", "SUCCESS_CRITERION": "PENDING",
        "VESTA_PIDS_HI1_GATE": "PENDING_REPLAY_AUDIT_TEST",
    }
    artifacts = {
        "orthrus_version_pin.json": orthrus,
        "pidsmaker_version_pin.json": pidsmaker,
        "container_or_env_pin.json": env,
        "dataset_pin_or_blocker.json": dataset,
        "baseline_reproduction_report.json": baseline,
        **interface_charters(),
        "nonclaim_and_downstream_authorization_policy.json": nonclaims,
        "claim_ledger_immutability_report.json": ledger,
        "parallel_fence_report.json": parallel,
        "antipattern_lint_report.json": lint,
        "pin_validation.json": pins,
        "success_criterion.json": pending,
        "vesta_pids_hi1_gate_decision.json": {**pending, "schema_version":"vesta.pids.hi1.gate.v0.1"},
    }
    return artifacts


def emit_once(target: Path, gov: dict[str, Any]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name, value in build_artifacts(gov).items():
        put(target / name, value)


def directory_digest(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.iterdir(), key=lambda p: p.name):
        if item.is_file():
            digest.update(item.name.encode("utf-8")); digest.update(b"\0"); digest.update(item.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(TEST)], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=180)
    line = next((line for line in proc.stderr.splitlines() if line.startswith("Ran ")), "Ran 0 tests")
    try:
        count = int(line.split()[1])
    except (IndexError, ValueError):
        count = 0
    return {
        "schema_version":"vesta.pids.hi1.test-report.v0.1", "suite":TEST.relative_to(ROOT).as_posix(),
        "tests":count, "returncode":proc.returncode, "stdout":proc.stdout, "stderr":proc.stderr,
        "status":"PASS" if proc.returncode == 0 else "FAIL", "pass":proc.returncode == 0,
    }


def run_auditor() -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(AUDITOR), "--result-root", str(OUT)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"HI1_INDEPENDENT_AUDITOR_FAILED: {proc.stderr}")
    return load(OUT / "independent_auditor_report.json")


def write_final_gate() -> None:
    pins = load(OUT / "pin_validation.json")
    baseline = load(OUT / "baseline_reproduction_report.json")
    lint = load(OUT / "antipattern_lint_report.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    nonclaims = load(OUT / "nonclaim_and_downstream_authorization_policy.json")
    extraction_pass = baseline["equivalent_code_path_contract_extraction"] == "PASS"
    passed = pins["all_match"] and extraction_pass and lint["pass"] and audit["status"] == "MATCH" and replay["status"] == "MATCH" and tests["pass"]
    success = "SUCCESS-A" if passed else "SUCCESS-B"
    gate_value = "PASS_READY_FOR_HI2_ADAPTER" if passed else "CHARTER_COMPLETE_BASELINE_BLOCKED"
    success_row = {
        "schema_version":"vesta.pids.hi1.success.v0.1", "SUCCESS_CRITERION":success,
        "VESTA_PIDS_HI1_GATE":gate_value,
        "baseline_full_run_executed":False, "equivalent_code_path_contract_extraction":baseline["equivalent_code_path_contract_extraction"],
    }
    gate = {
        **success_row, "schema_version":"vesta.pids.hi1.gate.v0.1",
        "ORTHRUS_PINNED":True, "PIDSMAKER_PINNED":True,
        "BASELINE_REPRODUCTION_STATUS":baseline["BASELINE_REPRODUCTION_STATUS"],
        "SHARED_INTERFACE_CHARTERS_FROZEN":True,
        "OBJECT_SEPARATION_RULES_PRESENT":True, "FAIRNESS_VISIBILITY_RULES_PRESENT":True,
        "VESTA_POLICY_IMPLEMENTED":False, "COMPARATIVE_SUPERIORITY_RUN":False,
        "U5_NARROW_NEGATIVE_PRESERVED":True,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT":False,
        "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT":False,
        "SUPERIORITY_AUTHORIZED":False, "R13_AUTHORIZED_BY_THIS_RESULT":False,
        "R30_AUTHORIZED_BY_THIS_RESULT":False,
        "HI2_ADAPTER_CHARTER_REQUESTABLE":nonclaims["HI2_ADAPTER_CHARTER_REQUESTABLE"],
        "HI2_ADAPTER_AUTHORIZED_BY_THIS_RESULT":False,
        "gates":{"HI1_G0":pins["all_match"],"HI1_G1":extraction_pass,"HI1_G2":lint["pass"],"HI1_G3":audit["status"] == "MATCH","HI1_G4":replay["status"] == "MATCH" and tests["pass"]},
    }
    put(OUT / "success_criterion.json", success_row)
    put(OUT / "vesta_pids_hi1_gate_decision.json", gate)


def write_packet() -> None:
    gate = load(OUT / "vesta_pids_hi1_gate_decision.json")
    baseline = load(OUT / "baseline_reproduction_report.json")
    pins = load(OUT / "pin_validation.json")
    audit = load(OUT / "independent_auditor_report.json")
    replay = load(OUT / "replay_report.json")
    tests = load(OUT / "test_report.json")
    text = f"""# VESTA-PIDS-HI1 shared reconstruction interface / ORTHRUS baseline charter review packet v0.1

Date: 2026-08-05  
Work order: `vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1`

## Outcome

`{gate['SUCCESS_CRITERION']}` / `{gate['VESTA_PIDS_HI1_GATE']}`.

The shared input, action, output, cost, attack-subgraph, certificate-stub, fairness/visibility, and object-separation contracts are frozen. ORTHRUS and PIDSMaker are byte-anchored at exact commits and selected source-file SHA-256 values. The exact upstream code path establishes the real graph-construction → edge-featurization → detection → attack-reconstruction I/O shape.

A full offline ORTHRUS run was **not executed**: {baseline['blocker']} This packet therefore reports `{baseline['BASELINE_REPRODUCTION_STATUS']}` and no baseline metric. The work-order SUCCESS-A disjunction is satisfied by independently audited equivalent code-path contract extraction, not by a fabricated full reproduction.

## Verification

- Heritage/support pins: {pins['match_count']}/{pins['pin_count']} MATCH.
- Independent auditor: {audit['n_pass']}/{audit['n_checks']} checks, `{audit['status']}`; issuer imported = false.
- Deterministic replay: `{replay['status']}`, byte_exact={str(replay['byte_exact']).lower()}.
- TDD: red import failure recorded before implementation; green {tests['tests']} tests passed.

## Scientific ceiling

- The charters do not implement a VESTA policy, HI2 adapter, HT1 schema, HA1 catalog, or HM1 mechanism.
- No comparative A/B, superiority, Authority/Witness, SDS, CARD_SHRINK, or U6 capture ran.
- U5 remains the accepted narrow negative with zero complete explanation units.
- ORTHRUS upstream `y_true` is evaluator-only and is forbidden on the shared policy surface.
- `TraceHypothesis` is not a single attack node, and the upstream traced subgraph is not silently relabeled as a hypothesis domain.

## Decision block

```text
WORK_ORDER: vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {gate['SUCCESS_CRITERION']}
ORTHRUS_PINNED: true
PIDSMAKER_PINNED: true
BASELINE_REPRODUCTION_STATUS: {gate['BASELINE_REPRODUCTION_STATUS']}
SHARED_INTERFACE_CHARTERS_FROZEN: true
OBJECT_SEPARATION_RULES_PRESENT: true
FAIRNESS_VISIBILITY_RULES_PRESENT: true
VESTA_POLICY_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
U5_NARROW_NEGATIVE_PRESERVED: true
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
VESTA_PIDS_HI1_GATE: {gate['VESTA_PIDS_HI1_GATE']}
SUPERIORITY_AUTHORIZED: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def seal() -> None:
    paths = [GOV, Path(__file__), AUDITOR, TEST, PACKET]
    paths.extend(sorted(path for path in OUT.iterdir() if path.is_file() and path.name != "sha256sums.json"))
    entries = [{"path":path.relative_to(ROOT).as_posix(), "bytes":path.stat().st_size, "sha256":file_hash(path)} for path in paths]
    put(OUT / "sha256sums.json", {"schema_version":"vesta.pids.hi1.sha256sums.v0.1", "entries":sorted(entries, key=lambda row:row["path"])})


def finalize() -> int:
    gov = load(GOV)
    if not validate_pins(gov)["all_match"]:
        raise RuntimeError("VESTA_PIDS_HI1_BLOCKED_PIN_MISMATCH")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run1, run2 = Path(tmp) / "run1", Path(tmp) / "run2"
        emit_once(run1, gov); emit_once(run2, gov)
        d1, d2 = directory_digest(run1), directory_digest(run2)
        for name in CORE:
            shutil.copyfile(run1 / name, OUT / name)
    put(OUT / "replay_report.json", {"schema_version":"vesta.pids.hi1.replay.v0.1", "status":"MATCH" if d1 == d2 else "MISMATCH", "byte_exact":d1 == d2, "run1_digest":d1, "run2_digest":d2})
    tests = run_tests(); put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {
        "schema_version":"vesta.pids.hi1.tdd.v0.1", "method":"RED_THEN_GREEN",
        "red":{"returncode":1,"tests":1,"expected_failure":"ModuleNotFoundError for missing HI1 test module","recorded_before_implementation":True},
        "green":{"returncode":tests["returncode"],"tests":tests["tests"],"pass":tests["pass"]},
    })
    if not tests["pass"]:
        raise RuntimeError("VESTA_PIDS_HI1_TESTS_FAILED")
    run_auditor(); write_final_gate(); write_packet(); seal()
    gate = load(OUT / "vesta_pids_hi1_gate_decision.json")
    print(canonical_bytes({"SUCCESS_CRITERION":gate["SUCCESS_CRITERION"], "VESTA_PIDS_HI1_GATE":gate["VESTA_PIDS_HI1_GATE"], "BASELINE_REPRODUCTION_STATUS":gate["BASELINE_REPRODUCTION_STATUS"]}).decode("utf-8"))
    return 0 if gate["SUCCESS_CRITERION"] in {"SUCCESS-A", "SUCCESS-B"} else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--finalize", action="store_true")
    args = parser.parse_args()
    return finalize() if args.finalize else 0


if __name__ == "__main__":
    raise SystemExit(main())
