#!/usr/bin/env python3
"""Independent, capture-free auditor for the single sealed VESTA U5 unit."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-held-out-controlled-naturalistic-capture-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.write_bytes((json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8")); result=[]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: result.append(node.module)
    return result


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV); raw = result_root / "acquired_raw/SDS3U5-ESAWARE-CTRL-BLOCK-0001.audit.jsonl"
    marker = load(result_root / "capture_attempt_marker.json"); seal = load(result_root / "raw_hash_seal.json")
    identity = load(result_root / "capture_identity.json"); timeline = load(result_root / "timeline_report.json")
    prior = load(result_root / "pre_capture_prior_use_scan.json"); protocol = load(result_root / "protocol_obedience_report.json")
    reaffirm = load(result_root / "stack_and_protocol_reaffirmation.json"); label = load(result_root / "acquisition_label_report.json")
    annotations = load(result_root / "es_field_annotation_seal_report.json"); anti = load(result_root / "anti_retry_obedience_report.json")
    nonreuse = load(result_root / "historical_nonreuse_obedience_report.json"); ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json"); lint = load(result_root / "antipattern_lint_report.json")
    pin_report = load(result_root / "pin_validation.json"); rows = load_rows(raw)
    pin_matches=[]
    for pin in gov["entry_pins"]:
        path=ROOT/pin["path"]; pin_matches.append(path.is_file() and fhash(path)==pin["sha256"])
    raw_sha=fhash(raw); t0=datetime.fromisoformat(timeline["T0"]); t1=datetime.fromisoformat(timeline["T1_PROTOCOL_FREEZE"])
    t2=datetime.fromisoformat(timeline["T2_CAPTURE"]); t3=datetime.fromisoformat(timeline["T3_RAW_SEAL"])
    observed={row["event_family"] for row in rows}; expected=set(gov["sensor"]["event_families"])
    forbidden_files = [p.name for p in result_root.rglob("*") if p.is_file() and p.name in {
        "competition_sets.jsonl", "explanation_units.jsonl", "generated_es_aware_candidates.jsonl",
        "sat_before_after_report.json", "card_shrink_adjudication.json", "confirmatory_unit_register.json"}]
    own=imports(Path(__file__)); issuer_imports=imports(ISSUER)
    forbidden=("vesta_sds3_u5_es_aware_held_out_controlled_naturalistic_capture","vesta_sds3_es4_es_aware_candidate_generator",
               "vesta_sds3_es2_explanation_unit_compiler","vesta_sds3_ri2_natural_rule_instance_compiler","vesta_sds2_support_discrimination_mechanism")
    checks = {
        "entry_pins_23": len(pin_matches)==23 and pin_report["pin_count"]==23,
        "entry_pins_independent_match": all(pin_matches), "issuer_pin_report_match": pin_report["all_match"],
        "governance_pre_capture": not gov["results_observed_before_capture_decision"] and not gov["capture_marker_or_raw_present_at_freeze"],
        "marker_single_attempt": marker["capture_attempt_count"]==1 and marker["recapture_forbidden"],
        "raw_present_nonempty": raw.is_file() and raw.stat().st_size>0,
        "raw_hash_match": raw_sha==seal["raw_sha256"]==identity["raw_sha256"],
        "byte_count_match": raw.stat().st_size==seal["byte_count"]==identity["byte_count"],
        "event_count_match": len(rows)==seal["event_count"]==identity["event_count"],
        "ordinals_contiguous": [r["event_ordinal"] for r in rows]==list(range(1,len(rows)+1)),
        "timestamps_present": all(isinstance(r["observed_at_ns"],int) and r["observed_at_ns"]>0 for r in rows),
        "ground_truth_false": all(r["contains_ground_truth"] is False for r in rows),
        "registered_families_observed": expected<=observed, "capture_summary_present": "capture_summary" in observed,
        "timeline_strict": t0<t1<t2<t3 and timeline["TIMELINE_ORDER_PASS"],
        "timezone_explicit": all(x.utcoffset() is not None for x in (t0,t1,t2,t3)),
        "no_backdating": not timeline["backdating_performed"],
        "new_unit_identity": identity["unit_id"]=="SDS3U5-ESAWARE-CTRL-BLOCK-0001",
        "capture_protocol_exact": identity["protocol_id"]=="VESTA-SDS3-U5-ESAWARE-CAPTURE-v1",
        "stack_exact": identity["stack_id"]=="VESTA-ES-AWARE-STACK-v1" and reaffirm["pass"],
        "protocol_package_exact": identity["protocol_package_sha256"]=="76d5fc91f22bc02d951babcd5bb7e3f6393d0ca5200ce7e09de23d41f54720bb",
        "prior_use_scan_pass": prior["pass"] and not prior["counts_as_capture_attempt"],
        "prior_use_unused": identity["prior_use_census"]=="UNUSED_FOR_ES_AWARE_CONFIRMATORY",
        "u4_u3_nonreuse": nonreuse["pass"] and not nonreuse["U4_RAW_REUSED"] and not nonreuse["U3_RAW_REUSED"],
        "raw_distinct_historical": raw_sha not in gov["historical_nonreuse"]["forbidden_raw_sha256"],
        "protocol_obedience": protocol["pass"], "acquisition_clean": label["ACQUISITION_LABEL"]=="CLEAN",
        "label_integrity_only": not label["es_completeness_inspected_for_keep_drop"] and not label["competition_sets_inspected"],
        "annotations_predeclared": all(a["provenance_class"]=="PRECAPTURE_SCENARIO_DECLARATION" for a in annotations["predeclared_annotations"]),
        "observed_pointer_bindings_only": all(b["binding_status"] in {"BOUND_OBSERVED_EVENT_POINTER","UNBOUND_MISSING_OBSERVATION"} for b in annotations["observed_pointer_bindings"]),
        "no_silent_defaults": not annotations["silent_defaults_used"], "no_posthoc_invention": not annotations["post_hoc_fields_invented"],
        "no_es_materialization": not annotations["es_materialization_performed"],
        "no_competition_construction": not annotations["competition_sets_constructed"],
        "honest_incompleteness_no_retry": annotations["honest_incompleteness_no_retry"],
        "anti_retry_pass": anti["pass"] and anti["N_CAPTURE_ATTEMPTS"]==1 and not anti["RECAPTURE_EXECUTED"],
        "no_competition_peek": not anti["COMPETITION_SET_PEEK_BEFORE_SEAL"],
        "no_forbidden_analysis_files": not forbidden_files,
        "claim_ledger_immutable": ledger["pass"],
        "no_analysis_execution": parallel["all_analysis_mutation_bits_false"],
        "no_downstream_authorization": parallel["all_authorization_bits_false"],
        "sds_engine_frozen": parallel["SDS_ENGINE_FROZEN"], "lint_pass": lint["pass"],
        "auditor_independent": not any(token in name for token in forbidden for name in own),
        "issuer_does_not_import_science_engines": not any(token in name for token in forbidden[1:] for name in issuer_imports),
    }
    return {"schema_version":"vesta.sds3.u5-capture.independent-auditor.v0.1",
            "status":"MATCH" if all(checks.values()) else "MISMATCH","checks":checks,
            "n_checks":len(checks),"n_pass":sum(checks.values()),"issuer_module_imported":False,
            "recapture_performed":False,"raw_sha256_recomputed":raw_sha,"event_count_recomputed":len(rows),
            "pin_count_recomputed":len(pin_matches)}


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--result-root",type=Path,required=True)
    args=parser.parse_args();report=audit(args.result_root);put(args.result_root/"independent_auditor_report.json",report)
    return 0 if report["status"]=="MATCH" else 1


if __name__=="__main__":
    raise SystemExit(main())
