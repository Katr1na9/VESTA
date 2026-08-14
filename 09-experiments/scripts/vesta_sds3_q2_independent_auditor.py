#!/usr/bin/env python3
"""Independent, no-import auditor for VESTA SDS.3-Q2 materialization."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
Q1_DIR = ROOT / "09-experiments/results/VESTA_SDS3_Q1_NATURAL_EVALUABLE_UNIT_QUALIFICATION_CHARTER_v0.1"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_q2_natural_evaluable_unit_materialization.py"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value) + b"\n")


def audit(gov: dict[str, Any], result_dir: Path) -> dict[str, Any]:
    checks: dict[str, bool] = {}

    direct_matches = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        direct_matches.append(path.is_file() and sha256_file(path) == pin["sha256"])
    checks["direct_pins_recomputed_match"] = len(direct_matches) == 7 and all(direct_matches)

    q1_sum = read_json(Q1_DIR / "sha256sums.json")
    manifest_matches = [(ROOT / row["path"]).is_file() and sha256_file(ROOT / row["path"]) == row["sha256"] for row in q1_sum["entries"]]
    checks["q1_manifest_recomputed_match"] = len(manifest_matches) == 23 and all(manifest_matches)

    q1_pins = read_json(Q1_DIR / "pin_validation.json")["rows"]
    nested_matches = [(ROOT / row["path"]).is_file() and sha256_file(ROOT / row["path"]) == row["sha256"] for row in q1_pins]
    checks["nested_240_pins_recomputed_match"] = len(nested_matches) == 240 and all(nested_matches)

    raw_path = ROOT / gov["ctrl_identity"]["raw_path"]
    raw = raw_path.read_bytes()
    events = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    events.sort(key=lambda row: row["event_ordinal"])
    checks["ctrl_raw_hash_bytes_events_match"] = hashlib.sha256(raw).hexdigest() == gov["ctrl_identity"]["raw_sha256"] and len(raw) == 2406 and len(events) == 11
    checks["ctrl_ordinals_contiguous"] = [row["event_ordinal"] for row in events] == list(range(1, 12))
    checks["ctrl_public_no_gt"] = all(row.get("contains_ground_truth") is False for row in events)

    domain = read_json(result_dir / "natural_candidate_domain.json")
    generation = read_json(result_dir / "candidate_generation_record.json")
    obligations = read_jsonl(result_dir / "candidate_obligation_registry.jsonl")
    raw_sha = gov["ctrl_identity"]["raw_sha256"]
    expected = []
    for row in events:
        semantic = {"event_family":row["event_family"],"attributes":row["attributes"],"observed_at_ns":row["observed_at_ns"]}
        signature = digest(semantic)
        pointers = [{"raw_sha256":raw_sha,"event_ordinal":row["event_ordinal"]}]
        candidate_id = "qctrl-" + digest({"canonical_semantic_content":semantic,"source_pointers":pointers})[:24]
        predicate_id = "pred-" + digest({"signature":signature})[:24]
        expected.append((signature, canonical_bytes(pointers), candidate_id, predicate_id))
    expected.sort(key=lambda item: (item[0], item[1], item[2]))
    actual_tuples = [(row["canonical_semantic_signature"], canonical_bytes(row["candidate_source_pointers"]), row["candidate_id"], row["candidate_predicates"][0]["predicate_id"]) for row in domain["candidates"]]
    checks["candidate_generation_recomputed_match"] = actual_tuples == expected
    checks["finite_candidate_bounds"] = 2 <= domain["n_materialized_candidates"] <= 64 and len(domain["candidates"]) == domain["n_materialized_candidates"]
    checks["candidate_total_order_match"] = actual_tuples == sorted(actual_tuples, key=lambda item: (item[0], item[1], item[2]))
    recomputed_domain_hash = digest([{k:v for k,v in row.items() if k != "domain_hash"} for row in domain["candidates"]])
    checks["domain_hash_recomputed_match"] = domain["domain_hash"] == recomputed_domain_hash and all(row["domain_hash"] == recomputed_domain_hash for row in domain["candidates"])
    checks["all_candidates_registered_no_hidden_drop"] = generation["n_input_rows"] == generation["n_generated_before_dedup"] == generation["n_registered"] == len(obligations) == 11 and generation["hidden_drops"] == 0
    checks["no_candidate_outcome_scores"] = all(not ({"sat","unsat","unknown","card_shrink","channel_applicability","rule_fired"} & {key.lower() for key in row}) for row in domain["candidates"])

    coverage = read_json(result_dir / "sensor_coverage_manifest.json")
    retention = read_json(result_dir / "retention_manifest.json")
    bc = read_json(result_dir / "bounded_completeness_evidence.json")
    scope = read_json(result_dir / "natural_scope_contract.json")
    expected_counts = dict(sorted(Counter(row["event_family"] for row in events).items()))
    coverage_core = {key:coverage[key] for key in ("scope_id","sensor_hash","event_family_inventory","capture_start","capture_end","all_declared_rows_accounted","scope_limit")}
    checks["coverage_state_recomputed_match"] = coverage["event_family_inventory"] == expected_counts and coverage["coverage_manifest_sha256"] == digest(coverage_core) and coverage["coverage_status"] == "PASS"
    retention_core = {key:retention[key] for key in ("raw_sha256","byte_count","event_count","ordinal_contiguity","retention_policy_id","evidence_sources")}
    checks["retention_state_recomputed_match"] = retention["retention_evidence_sha256"] == digest(retention_core) and retention["retention_status"] == "PASS"
    checks["sensor_identity_explicit"] = coverage["sensor_identity_status"] == "PASS" and bool(coverage["known_blind_spots"])
    checks["bc_not_invented"] = bc["bounded_completeness_status"] == "NOT_AVAILABLE" and bc["complete"] is False and bc["bc_receipt_id"] is None and bc["silent_bc_invented"] is False
    checks["absence_authority_fail_closed"] = scope["absence_authority_discharged"] is False and scope["absence_authority_status"] == "NOT_AVAILABLE" and scope["c3_absence_credit"] == "FORBIDDEN_NO_EFFECT" and scope["frozen_corpus_is_closed_world"] is False

    binding_doc = read_json(result_dir / "natural_rule_bindings.json")
    bindings = binding_doc["bindings"]
    checks["exact_four_channels_only"] = [row["channel_id"] for row in bindings] == ["C2","C1","C4","C3"] and len(bindings) == 4
    checks["binding_hashes_recomputed_match"] = all(row["binding_hash"] == digest({k:v for k,v in row.items() if k != "binding_hash"}) for row in bindings)
    checks["bindings_schema_valid_uninspected_unfired"] = all(row["SCHEMA_BINDING_VALID"] and row["CHANNEL_APPLICABILITY_NOT_INSPECTED"] and row["RULE_NOT_FIRED"] and row["scope_compatibility_result"] == "MATCH" for row in bindings)
    checks["c3_binding_not_authority"] = next(row for row in bindings if row["channel_id"] == "C3")["authority_discharged"] is False
    checks["no_synthetic_fixture_laundering"] = binding_doc["synthetic_fixture_rule_instances_used"] is False

    fences = read_json(result_dir / "parallel_fence_report.json")
    false_fields = ["SDS_ENGINE_RUN","CHANNEL_APPLICABILITY_INSPECTED","SAT_SETS_RESCORED","CARD_SHRINK_SCORED","REEXEC_AUTHORIZED_BY_THIS_RESULT","R13_AUTHORIZED_BY_THIS_RESULT","R30_AUTHORIZED_BY_THIS_RESULT","QUALIFICATION_REVIEW_AUTO_PASSED","SUPERIORITY_AUTHORIZED","FIFTH_CHANNEL_STARTED","CATALOG_V3_STARTED","SDS_ENGINE_UNFROZEN","SILENT_BC_INVENTED","COMMIT_PUSH_PR"]
    checks["all_execution_authorization_fences_false"] = all(fences[key] is False for key in false_fields) and fences["NATURAL_EXCLUSION_EVENTS"] == 0
    identity_report = read_json(result_dir / "ctrl_identity_immutability_report.json")
    checks["ctrl_identity_report_immutable"] = identity_report["integrity_pass"] and not identity_report["ctrl_raw_bytes_changed"] and not identity_report["block_recut"] and not identity_report["capture_repeated"]
    lint = read_json(result_dir / "outcome_blind_lint_report.json")
    checks["outcome_blind_lint_pass"] = lint["pass"] and lint["forbidden_inputs_read"] == [] and not lint["post_generation_filter_used"] and not lint["ctrl_content_conditioned_rule_shopping"]

    tree = ast.parse(ISSUER.read_text(encoding="utf-8"))
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    checks["issuer_does_not_import_frozen_engine_or_exec"] = not any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_held_out_natural_confirmatory_execution" in name for name in imports)
    checks["issuer_module_imported_false"] = True

    n_pass = sum(checks.values())
    return {
        "schema_version": "vesta.sds3.q2.independent-auditor.v0.1",
        "issuer_module_imported": False,
        "direct_pin_count_recomputed": len(direct_matches),
        "q1_manifest_pin_count_recomputed": len(manifest_matches),
        "nested_pin_count_recomputed": len(nested_matches),
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": n_pass,
        "status": "MATCH" if n_pass == len(checks) else "MISMATCH",
        "SDS_ENGINE_RUN": False,
        "CHANNEL_APPLICABILITY_INSPECTED": False,
        "SAT_SETS_RESCORED": False,
        "CARD_SHRINK_SCORED": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--governance", type=Path, required=True)
    parser.add_argument("--result-dir", type=Path, required=True)
    args = parser.parse_args()
    report = audit(read_json(args.governance), args.result_dir)
    write_json(args.result_dir / "independent_auditor_report.json", report)
    print(json.dumps({"status":report["status"],"n_pass":report["n_pass"],"n_checks":report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
