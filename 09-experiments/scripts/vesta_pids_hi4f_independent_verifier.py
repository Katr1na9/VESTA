from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(checks: list[dict], check_id: str, condition: bool, detail: str) -> None:
    checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "detail": detail})


def verify(root: Path, out: Path) -> dict:
    checks: list[dict] = []
    entry = load(out / "entry_pin_validation.json")
    check(checks, "IV-PINS", entry.get("status") == "MATCH" and all(r.get("status") == "MATCH" for r in entry.get("direct_pins", [])) and all(r.get("status") == "MATCH" for r in entry.get("manifest_validations", [])), "direct pins and upstream manifests")
    inv = load(out / "official_gt_dependency_inventory.json")
    ids = {r["dependency_id"] for r in inv["rows"]}
    check(checks, "IV-D123", {"D1", "D2", "D3"}.issubset(ids), "known dependencies registered")
    check(checks, "IV-ALL-GT", inv.get("unregistered") == 0 and inv.get("total_registered") == len(inv.get("rows", [])), "additional dependency accounting")
    check(checks, "IV-CONSUMERS", all(r.get("consumer_analysis_complete") and r.get("downstream_consumers") for r in inv["rows"]), "consumer-aware classifications")
    allowed = {"EVALUATOR_ONLY_RELOCATION","SHARED_INPUT_BINDING","OBSERVABLE_DETERMINISTIC_DERIVATION","EXCLUDE_GT_DEPENDENT_SUBROUTINE","FAIL_CLOSED_NO_VALID_NON_GT_REPLACEMENT","UNRESOLVED_REQUIRES_NEW_CHARTER"}
    check(checks, "IV-TAXONOMY", all(r.get("track_f_primary_classification") in allowed for r in inv["rows"]), "one registered classification per dependency")
    check(checks, "IV-NO-UNRESOLVED", inv.get("unresolved_mechanism_critical") == 0, "no mechanism-critical unresolved dependency")
    source_trace = [json.loads(line) for line in (out / "source_file_access_trace.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    orthrus = root / "09-experiments" / "external" / "ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    source_ok = True
    ast_ok = True
    for row in source_trace:
        p = orthrus / row["relative_path"]
        source_ok &= p.is_file() and sha(p) == row["sha256"]
        try: ast.parse(p.read_text(encoding="utf-8"))
        except Exception: ast_ok = False
    check(checks, "IV-SOURCE-HASH", source_ok, f"{len(source_trace)} source hashes")
    check(checks, "IV-AST", ast_ok and all(r.get("executed") is False and r.get("runtime_imported") is False for r in source_trace), "static AST only")
    identity = load(out / "track_f_system_identity_charter.json")
    check(checks, "IV-IDENTITY", identity.get("SYSTEM_ID") == "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR" and identity.get("OFFICIAL_ORTHRUS") is False and identity.get("OFFICIAL_SEMANTICS_PRESERVED_IN_FULL") is False, "non-official identity")
    visibility = load(out / "track_f_reconstruction_visibility_contract.json")
    check(checks, "IV-VISIBILITY", visibility.get("ground_truth_visible_f0_f7") is False and visibility.get("evaluator_visible_f0_f7") is False and visibility.get("track_n_private_state_visible") is False, "GT/evaluator/Track N absent")
    stages = load(out / "track_f_stage_charter.json")
    check(checks, "IV-STAGES", stages.get("stage_count") == 9 and [r["stage"] for r in stages["stages"]] == [f"F{i}" for i in range(9)], "F0-F8 ordered")
    no_back = load(out / "track_f_no_evaluator_backflow_policy.json")
    check(checks, "IV-BACKFLOW", all(no_back.get(k) is False for k in ("evaluator_to_f0_f7","ht2_to_f1_f5","success_conditioned_regeneration","relation_conditioned_traversal","competition_conditioned_filtering")), "no evaluator/HT2 backflow")
    mapping = load(out / "track_f_ht2_field_accounting_report.json")
    check(checks, "IV-FIELDS", mapping.get("accounted_pct") == 100 and mapping.get("silent_field_drops") == 0 and mapping.get("silent_defaults") == 0, "100% Track F to HT2 accounting")
    state = load(out / "track_f_candidate_emission_state_machine.json")
    check(checks, "IV-FAIL-CLOSED", {"RAW_PARTIAL_CANDIDATE_EMITTED","NOT_EMITTED_NO_MINIMUM_WITNESS","BLOCKED_UNRESOLVED_GT_DEPENDENCY"}.issubset(set(state.get("states", []))), "partial/non-emission/blocker states")
    alias = load(out / "track_f_alias_resolution_policy.json")
    check(checks, "IV-LINEAGE", alias.get("method") == "explicit_identifier_mapping" and alias.get("heuristic_aliasing") is False, "explicit identity only")
    fix = load(out / "fixture_expected_outcome_comparison.json")
    check(checks, "IV-FIXTURES", fix.get("fixture_count") == 15 and fix.get("passed") == 15 and fix.get("failed") == 0, "C1-C15")
    source_abs = load(out / "source_patch_absence_report.json")
    runtime_abs = load(out / "runtime_implementation_absence_report.json")
    native_abs = load(out / "native_execution_absence_report.json")
    check(checks, "IV-NO-IMPLEMENT", source_abs.get("source_files_patched") == 0 and runtime_abs.get("track_f_runtime_modules_implemented") == 0 and runtime_abs.get("track_f_reconstruction_implemented") is False and native_abs.get("native_runs") == 0, "no patch/runtime/native execution")
    gt_abs = load(out / "ground_truth_data_nonread_report.json")
    cad_abs = load(out / "cadets_e3_access_absence_report.json")
    u5_abs = load(out / "u5_access_absence_report.json")
    check(checks, "IV-NO-DATA", gt_abs.get("ground_truth_dataset_content_read") is False and cad_abs.get("cadets_e3_records_read") == 0 and u5_abs.get("u5_records_read") is False, "no GT/CADETS/U5 records")
    fence = load(out / "downstream_authorization_fence.json")
    check(checks, "IV-FENCE", all(v is False for k, v in fence.items() if k.endswith("AUTHORIZED_BY_THIS_RESULT")), "no downstream auto-authorization")
    lint = load(out / "antipattern_lint_report.json")
    check(checks, "IV-LINT", lint.get("passed") == 21 and lint.get("failed") == 0, "21/21 lint rules")
    failed = [r for r in checks if r["status"] != "MATCH"]
    return {
        "schema_version": "vesta.pids.hi4f.independent-verifier.v0.1",
        "status": "MATCH" if not failed else "MISMATCH",
        "checks_total": len(checks), "checks_match": len(checks)-len(failed), "checks_mismatch": len(failed),
        "issuer_module_imported": False, "native_runtime_module_imported": False, "ht2_runtime_module_imported": False,
        "ground_truth_dataset_read": False, "cadets_e3_record_read": False, "u5_record_read": False,
        "checks": checks,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--output-dir", type=Path)
    args = ap.parse_args()
    root = args.root.resolve()
    out = args.output_dir or root / "09-experiments" / "results" / "VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1"
    report = verify(root, out)
    (out / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "checks": report["checks_total"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
