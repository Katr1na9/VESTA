#!/usr/bin/env python3
"""Independent byte/policy auditor for VESTA ES-aware stack freeze."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-es-aware-stack-freeze-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_es_aware_stack_freeze.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    path.write_bytes(data)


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
    manifest = load(result_root / "es_aware_stack_manifest.json")
    registry = load(result_root / "es_aware_stack_registry.json")
    hash_report = load(result_root / "es_aware_stack_manifest_hash.json")
    executable = load(result_root / "executable_pin_set.json")
    charters = load(result_root / "charter_pin_set.json")
    policy = load(result_root / "confirmatory_policy_pin.json")
    isolation = load(result_root / "historical_denominator_isolation.json")
    fixture = load(result_root / "es4_fixture_diagnostic_noncredit_report.json")
    u4 = load(result_root / "u4_legacy_non_es_complete_isolation.json")
    checklist = load(result_root / "pre_u5_freeze_checklist.json")
    order = load(result_root / "post_capture_pipeline_order.json")
    shopping = load(result_root / "mutation_and_shopping_fences.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json")
    pin_report = load(result_root / "pin_validation.json")
    lint = load(result_root / "antipattern_lint_report.json")

    pin_rows = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        pin_rows.append((pin["pin_id"], actual == pin["sha256"]))
    manifest_sha = file_hash(result_root / "es_aware_stack_manifest.json")
    expected_components = sorted(({
        "pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"], "sha256": pin["sha256"]
    } for pin in gov["direct_pins"]), key=lambda row: row["pin_id"])
    required_exec = set(gov["stack_composition_schema"]["required_executable_roles"])
    required_charter = set(gov["stack_composition_schema"]["required_charter_roles"])
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    forbidden_own = (
        "vesta_sds3_es_aware_stack_freeze", "vesta_sds3_es4_es_aware_candidate_generator",
        "vesta_sds3_es2_explanation_unit_compiler", "vesta_sds3_ri2_natural_rule_instance_compiler",
        "vesta_sds2_support_discrimination_mechanism",
    )
    forbidden_issuer = (
        "vesta_sds3_es4_es_aware_candidate_generator", "vesta_sds3_es2_explanation_unit_compiler",
        "vesta_sds3_ri2_natural_rule_instance_compiler", "vesta_sds2_support_discrimination_mechanism",
    )
    checks = {
        "governance_frozen_before_results": not gov["results_observed_before_freeze"],
        "entry_evidence_only": gov["entry_evidence_inspected_before_freeze"] and not gov["mechanism_outcomes_observed_before_freeze"],
        "pin_count_47": len(pin_rows) == 47 and pin_report["pin_count"] == 47,
        "all_pins_independently_match": all(ok for _, ok in pin_rows),
        "pin_report_all_match": pin_report["all_match"] and pin_report["mismatch_count"] == 0,
        "stack_identity_new": manifest["stack_id"] == "VESTA-ES-AWARE-STACK-v1" and registry["stack_id"] == manifest["stack_id"],
        "parent_identity_preserved": manifest["heritage"]["parent_stack_id"] == "VESTA-POST-RI-STACK-v1",
        "parent_manifest_preserved": manifest["heritage"]["parent_stack_manifest_sha256"] == "6731b3ca7e08201adbc0f976fc9bfac5c2343f011961ebe9fdb7ce3ec2048816",
        "parent_bytes_unchanged": manifest["heritage"]["parent_bytes_unchanged"] and parallel["POST_RI_STACK_BYTES_UNCHANGED"],
        "manifest_components_exact": manifest["components"] == expected_components,
        "manifest_hash_recomputed": manifest_sha == hash_report["sha256"] == registry["stack_manifest_hash"],
        "manifest_sealed_pre_u5": manifest["sealed_before_u5_protocol_freeze"] and manifest["sealed_before_u5_capture"],
        "required_executables_complete": executable["complete"] and {row["role"] for row in executable["pins"]} == required_exec,
        "required_charters_complete": charters["complete"] and {row["role"] for row in charters["pins"]} == required_charter,
        "es3_generation_protocol": manifest["protocol_registry"]["candidate_generation"]["protocol_id"] == "VESTA-ES-AWARE-CANDIDATE-GENERATION-v1",
        "es1_competition_protocol": manifest["protocol_registry"]["competition_sets"]["protocol_id"] == "VESTA-EXPLANATION-UNIT-COMPETITION-SET-v1",
        "sds2_semantics_unchanged": manifest["protocol_registry"]["downstream_semantics"]["semantics_id"] == "SDS2-SEMANTICS-1.0.0-UNCHANGED",
        "channels_exact": set(policy["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_forbidden": policy["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT",
        "endpoint_card_shrink": policy["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
        "no_fifth_channel": policy["NO_FIFTH_CHANNEL"],
        "channel_priority_exact": policy["channel_priority"] == ["C2", "C1", "C4", "C3_NO_EFFECT"],
        "complete_units_required": policy["ES_AWARE_NATURAL_EFFECT_REQUIRES_COMPLETE_UNITS"],
        "authority_requires_sets": policy["AUTHORITY_WITNESS_REQUIRES_N_COMPETITION_SETS_GT_0"],
        "u4_denominator_forbidden": isolation["pass"] and not isolation["es_aware_confirmatory_denominator_allowed"],
        "u4_legacy_zero_complete": u4["n_es_complete_units"] == 0 and u4["n_incomplete_fail_closed"] == 11,
        "u4_retrofit_forbidden": u4["retrofit_forbidden"] and not u4["candidate_relabel_performed"],
        "fixture_counts_preserved": fixture["n_complete_units"] == 3 and fixture["n_competition_sets"] == 1,
        "fixture_diagnostic_noncredit": fixture["result_class"] == "MECHANISM_DIAGNOSTIC" and not fixture["confirmatory_claim"] and not fixture["enter_es_aware_natural_confirmatory_pool"],
        "pre_u5_checklist_complete": checklist["checklist_present"] and len(checklist["required_before_capture"]) == 11,
        "capture_before_task_forbidden": checklist["capture_before_task_definition_forbidden"],
        "pipeline_order_declared_only": order["declared_only_not_executed"] and len(order["ordered_steps"]) == 7,
        "shopping_fences_closed": shopping["all_forbidden_paths_false"],
        "claim_ledger_immutable": ledger["pass"] and ledger["POST_RI_STACK_HERITAGE_PRESERVED"],
        "no_u5_capture": not parallel["U5_CAPTURE_PERFORMED"],
        "no_u5_authority": not parallel["U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT"] and not parallel["U5_PROTOCOL_FREEZE_AUTHORIZED_BY_THIS_RESULT"],
        "no_authority_witness": not parallel["AUTHORITY_WITNESS_BUILT"] and not parallel["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"],
        "no_natural_effect_execution": not parallel["SDS_ENGINE_RUN"] and not parallel["CHANNEL_APPLICABILITY_INSPECTED"] and not parallel["SAT_SETS_RESCORED"] and not parallel["CARD_SHRINK_SCORED"],
        "no_retrofit_or_fixture_promotion": not parallel["U4_LEGACY_RETROFIT_PERFORMED"] and not parallel["ES4_FIXTURE_PROMOTED_TO_NATURAL_CONFIRMATORY"],
        "no_retune": not parallel["GENERATOR_OR_VERIFIER_RETUNED"],
        "only_stack_freeze_authorized": parallel["only_stack_freeze_authorized"],
        "r13_r30_superiority_held": not parallel["R13_AUTHORIZED_BY_THIS_RESULT"] and not parallel["R30_AUTHORIZED_BY_THIS_RESULT"] and not parallel["SUPERIORITY_AUTHORIZED"],
        "sds_engine_frozen": parallel["SDS_ENGINE_FROZEN"],
        "lint_pass": lint["pass"],
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for name in own_imports for fragment in forbidden_own),
        "issuer_does_not_import_frozen_engines": not any(fragment in name for name in issuer_imports for fragment in forbidden_issuer),
    }
    return {
        "schema_version": "vesta.sds3.es-aware.independent-auditor.v0.1",
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
        "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
        "issuer_module_imported": False, "frozen_engine_modules_imported": False,
        "manifest_hash_recomputed": manifest_sha, "component_count_recomputed": len(manifest["components"]),
        "pin_count_recomputed": len(pin_rows),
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
