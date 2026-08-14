#!/usr/bin/env python3
"""Independent, offline auditor for VESTA-PIDS-HI1 charter artifacts."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_pids_hi1_shared_reconstruction_interface_orthrus_baseline_charter.py"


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


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    pin_report = load(result_root / "pin_validation.json")
    orthrus = load(result_root / "orthrus_version_pin.json")
    pidsmaker = load(result_root / "pidsmaker_version_pin.json")
    env = load(result_root / "container_or_env_pin.json")
    dataset = load(result_root / "dataset_pin_or_blocker.json")
    baseline = load(result_root / "baseline_reproduction_report.json")
    recon_input = load(result_root / "reconstruction_input_charter.json")
    action = load(result_root / "reconstruction_action_charter.json")
    output = load(result_root / "reconstruction_output_charter.json")
    cost = load(result_root / "cost_model_charter.json")
    subgraph = load(result_root / "attack_subgraph_serialization_charter.json")
    cert = load(result_root / "certificate_stub_charter.json")
    fairness = load(result_root / "fairness_and_visibility_freeze_rules.json")
    separation = load(result_root / "object_separation_rules.json")
    nonclaims = load(result_root / "nonclaim_and_downstream_authorization_policy.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json")
    lint = load(result_root / "antipattern_lint_report.json")

    pins = []
    for pin in gov["heritage_pins"]:
        path = ROOT / pin["path"]
        pins.append(path.is_file() and file_hash(path) == pin["sha256"])
    core = {
        "orthrus_version_pin.json", "pidsmaker_version_pin.json", "container_or_env_pin.json",
        "dataset_pin_or_blocker.json", "baseline_reproduction_report.json",
        "reconstruction_input_charter.json", "reconstruction_action_charter.json",
        "reconstruction_output_charter.json", "cost_model_charter.json",
        "attack_subgraph_serialization_charter.json", "certificate_stub_charter.json",
        "fairness_and_visibility_freeze_rules.json", "object_separation_rules.json",
        "nonclaim_and_downstream_authorization_policy.json", "claim_ledger_immutability_report.json",
        "parallel_fence_report.json", "antipattern_lint_report.json", "pin_validation.json",
        "success_criterion.json", "vesta_pids_hi1_gate_decision.json",
    }
    stages = {row["stage"]: row for row in baseline["stages_observed"]}
    forbidden_imports = ("orthrus", "pidsmaker", "vesta_pids_hi1_shared", "vesta_sds", "finite_domain", "mindiff")
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    external_sources = [orthrus, pidsmaker]
    checks = {
        "governance_is_charter_only": not any(gov["results_observed_before_freeze"].values()),
        "all_six_heritage_pins_match": len(pins) == 6 and all(pins),
        "issuer_pin_report_matches": pin_report["all_match"] and pin_report["pin_count"] == 6 and pin_report["mismatch_count"] == 0,
        "required_core_present": core.issubset({path.name for path in result_root.iterdir() if path.is_file()}),
        "orthrus_commit_exact": orthrus["commit"] == "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543" and orthrus["tree_sha1"] == "38ad007d037d3ff3577b9e9739a27a59ea2ac39f",
        "pidsmaker_commit_exact": pidsmaker["commit"] == "32602734bc9f896be5fc0f03f0a185c967cd6624" and pidsmaker["tree_sha1"] == "f94d337f855a86a9ad9761a7196ce17db0cc9f09",
        "upstream_raw_sha256_complete": all(source["files"] and all(len(row["sha256"]) == 64 and row["bytes"] >= 0 for row in source["files"]) for source in external_sources),
        "api_observation_not_finalizer_network": not gov["external_anchor_observation"]["network_used_by_finalizer"],
        "container_and_gpu_not_run": not env["container_built_or_run"] and not env["gpu_invoked"],
        "dataset_blocker_explicit": dataset["full_baseline_dataset_status"].startswith("BLOCKED") and dataset["partial_anchor_is_not_full_baseline_dataset"],
        "partial_dataset_has_no_gt": not dataset["available_partial_anchor"]["contains_ground_truth"],
        "full_baseline_not_faked": baseline["full_run_status"].startswith("NOT_EXECUTED") and not baseline["metrics_reproduced"] and baseline["metrics"] == [],
        "equivalent_contract_extraction_pass": baseline["equivalent_code_path_contract_extraction"] == "PASS",
        "all_four_real_stages_present": set(stages) == {"graph_construction", "edge_featurization", "detection", "attack_reconstruction"},
        "attack_reconstruction_contract_real": "result_<epoch>.pth" in stages["attack_reconstruction"]["input"] and "subgraph_nodes" in stages["attack_reconstruction"]["output"],
        "input_has_frozen_graph_seed_score_visibility": {"provenance_graph_handle", "anomaly_seeds", "anomaly_scores", "detector_intermediate_outputs"}.issubset(recon_input["required_fields"]),
        "ground_truth_forbidden": recon_input["ground_truth_visibility"] == "FORBIDDEN_FOR_POLICY" and "y_true" in recon_input["evaluator_only_fields"],
        "action_is_stub_not_policy": action["catalog_status"] == "SCHEMA_STUB_ONLY" and action["selection_policy"] == "NOT_IMPLEMENTED" and not action["HA1_ACTION_CATALOG_IMPLEMENTED"],
        "output_has_required_objects": {"selected_subgraph", "remaining_trace_hypotheses", "certificate_stub", "cost_ledger"}.issubset(output["required_fields"]),
        "empty_hypotheses_not_uniqueness": "NOT uniqueness" in output["empty_hypotheses_meaning"],
        "cost_accounting_deterministic": cost["accounting_basis"] == "NEWLY_MATERIALIZED_UNIQUE_PUBLIC_OBJECTS" and len(cost["units"]) == 3,
        "subgraph_is_canonical_and_no_gt": subgraph["format"] == "CANONICAL_UTF8_JSON_SORT_KEYS_COMPACT_LF" and not subgraph["contains_ground_truth"],
        "certificate_stub_unissued": cert["stub_only"] and not cert["issuance_authorized"] and set(cert["status_enum"]) == {"STOP", "CONTINUE", "UNKNOWN"},
        "fairness_same_visible_inputs": fairness["same_detector_seed_graph_scores_required"] and fairness["ground_truth_policy_visibility"] == "FORBIDDEN" and not fairness["comparative_run_performed"],
        "object_separation_hard": len(separation["hard_distinct_objects"]) == 4 and separation["node_equals_candidate"] == "FORBIDDEN",
        "ht1_future_only": separation["trace_hypothesis_status"] == "FUTURE_HT1_SCHEMA_NOT_IMPLEMENTED",
        "all_nonclaims_closed": all(not nonclaims[key] for key in ("VESTA_POLICY_IMPLEMENTED", "HI2_ADAPTER_IMPLEMENTED", "HT1_TRACE_SCHEMA_IMPLEMENTED", "HA1_ACTION_CATALOG_IMPLEMENTED", "HM1_MECHANISM_IMPLEMENTED", "COMPARATIVE_SUPERIORITY_RUN", "AUTHORITY_WITNESS_BUILT", "SDS_ENGINE_RUN", "CARD_SHRINK_SCORED", "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT")),
        "hi2_requestable_not_authorized": nonclaims["HI2_ADAPTER_CHARTER_REQUESTABLE"] and not nonclaims["HI2_ADAPTER_AUTHORIZED_BY_THIS_RESULT"],
        "u5_narrow_negative_preserved": ledger["pass"] and ledger["U5_ES_MAT_NARROW_NEGATIVE_PRESERVED"] and ledger["U5_COMPLETE_EXPLANATION_UNITS"] == 0,
        "parallel_ledger_separated": parallel["parallel_with"] == "VESTA-SDS3-U5-NCA" and not parallel["cross_rewrite"] and not parallel["u5_or_nca_artifacts_consumed_or_modified"],
        "all_forbidden_bits_false": parallel["all_forbidden_bits_false"],
        "antipattern_lint_pass": lint["pass"] and lint["n_pass"] == lint["n_checks"],
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for name in own_imports for fragment in forbidden_imports),
        "issuer_does_not_import_upstream_or_engines": not any(fragment in name for name in issuer_imports for fragment in forbidden_imports),
    }
    return {
        "schema_version":"vesta.pids.hi1.independent-auditor.v0.1",
        "status":"MATCH" if all(checks.values()) else "MISMATCH",
        "checks":checks, "n_checks":len(checks), "n_pass":sum(checks.values()),
        "issuer_module_imported":False, "upstream_or_vesta_engine_imported":False,
        "network_used":False, "pin_count_recomputed":len(pins),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_root)
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
