#!/usr/bin/env python3
"""Independent post-RI stack auditor; never imports the issuer or analysis engines."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-post-ri-stack-freeze-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_post_ri_stack_freeze.py"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def put(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value) + b"\n")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def expected_manifest(gov: dict[str, Any]) -> dict[str, Any]:
    components = sorted(({"pin_id": pin["pin_id"], "role": pin["role"], "path": pin["path"], "sha256": pin["sha256"]}
                         for pin in gov["direct_pins"]), key=lambda row: row["pin_id"])
    return {
        "schema_version": "vesta.sds3.post-ri.stack-manifest.v0.1", "stack_id": gov["stack_id"],
        "sealed_before_new_capture": True, "components": components,
        "protocol_registry": gov["protocol_registry"], "confirmatory_policy": gov["confirmatory_policy"],
        "historical_denominator_isolation": gov["historical_denominator_isolation"],
        "pre_u3_freeze_checklist": gov["pre_u3_freeze_checklist"],
        "post_capture_pipeline_order": gov["post_capture_pipeline_order"],
        "mutation_and_shopping_fences": gov["mutation_and_shopping_fences"],
        "claim_ceiling": {"stack_freeze_is_u3_authorization": False, "stack_freeze_is_natural_card_shrink": False,
                          "ri2_n33_is_confirmatory_effect": False, "capture_started": False},
    }


def audit(result_root: Path) -> dict[str, Any]:
    gov = load(GOV)
    manifest = load(result_root / "post_ri_stack_manifest.json")
    expected = expected_manifest(gov)
    manifest_hash = load(result_root / "post_ri_stack_manifest_hash.json")
    registry = load(result_root / "post_ri_stack_registry.json")
    executable = load(result_root / "executable_pin_set.json")
    charters = load(result_root / "charter_pin_set.json")
    policy = load(result_root / "confirmatory_policy_pin.json")
    isolation = load(result_root / "historical_denominator_isolation.json")
    noncredit = load(result_root / "ri2_diagnostic_noncredit_report.json")
    pre_u3 = load(result_root / "pre_u3_freeze_checklist.json")
    order = load(result_root / "post_capture_pipeline_order.json")
    shopping = load(result_root / "mutation_and_shopping_fences.json")
    ledger = load(result_root / "claim_ledger_immutability_report.json")
    parallel = load(result_root / "parallel_fence_report.json")
    pins = load(result_root / "pin_validation.json")
    independent_pin_matches = []
    for pin in gov["direct_pins"]:
        path = ROOT / pin["path"]
        independent_pin_matches.append(path.is_file() and file_hash(path) == pin["sha256"])
    component_roles = {row["role"] for row in manifest["components"]}
    executable_roles = set(gov["stack_composition_schema"]["required_executable_roles"])
    charter_roles = set(gov["stack_composition_schema"]["required_charter_roles"])
    own_imports = imported_modules(Path(__file__))
    issuer_imports = imported_modules(ISSUER)
    forbidden_own = ("vesta_sds3_post_ri_stack_freeze", "vesta_sds2_support_discrimination_mechanism",
                     "vesta_sds3_ri2_natural_rule_instance_compiler")
    checks = {
        "governance_precedes_stack_hash": gov["results_observed_before_freeze"] is False,
        "independent_pins_27_of_27": len(independent_pin_matches) == 27 and all(independent_pin_matches),
        "issuer_pin_report_match": pins["pin_count"] == 27 and pins["all_match"],
        "manifest_exact_recomputation_match": manifest == expected,
        "stack_id_match": manifest["stack_id"] == registry["stack_id"] == "VESTA-POST-RI-STACK-v1",
        "manifest_file_hash_match": manifest_hash["sha256"] == file_hash(result_root / "post_ri_stack_manifest.json"),
        "registry_hash_match": registry["stack_manifest_hash"] == manifest_hash["sha256"],
        "registry_sealed": registry["sealed"] and registry["sealed_before_new_capture"],
        "component_count_27": len(manifest["components"]) == 27,
        "executable_roles_complete": executable_roles <= component_roles and executable["complete"],
        "charter_roles_complete": charter_roles <= component_roles and charters["complete"],
        "sds2_engine_pinned": "sds2_engine" in component_roles,
        "sds2_verifier_pinned": "sds2_independent_verifier" in component_roles,
        "i_ctrl_pinned": "i_ctrl_charter" in component_roles,
        "ri2_compiler_and_verifier_pinned": {"rule_instance_compiler", "rule_instance_independent_verifier"} <= component_roles,
        "protocols_three_and_versioned": set(manifest["protocol_registry"]) == {"candidate_generation", "natural_binding", "rule_instance_enumeration"} and all("version" in row or "schema_version" in row for row in manifest["protocol_registry"].values()),
        "candidate_protocol_frozen": manifest["protocol_registry"]["candidate_generation"]["protocol_id"] == "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1",
        "i_ctrl_protocol_frozen": manifest["protocol_registry"]["rule_instance_enumeration"]["charter_id"] == "VESTA-I-CTRL-v1",
        "evaluable_channels_exact": set(policy["EVALUABLE_CHANNELS"]) == {"C1", "C2", "C4"},
        "c3_forbidden_no_effect": policy["C3_EFFECT"] == "FORBIDDEN_NO_EFFECT",
        "endpoint_card_shrink": policy["PRIMARY_ENDPOINT"] == "CARD_SHRINK",
        "no_fifth_channel": policy["NO_FIFTH_CHANNEL"],
        "priority_preserved": policy["channel_priority"] == ["C2", "C1", "C4", "C3_NO_EFFECT"],
        "historical_ctrl_isolated": isolation["pass"] and not isolation["post_ri_confirmatory_denominator_allowed"],
        "historical_result_preserved": isolation["result"] == "PASS_NO_CARD_SHRINK",
        "ri2_n33_noncredit": noncredit["N_INSTANCES"] == 33 and noncredit["result_class"] == "MECHANISM_DIAGNOSTIC" and not noncredit["enter_post_ri_confirmatory_pool"],
        "pre_u3_checklist_nine": len(pre_u3["required_before_capture"]) == 9 and pre_u3["checklist_present"],
        "capture_before_task_forbidden": pre_u3["capture_before_task_definition_forbidden"],
        "post_capture_order_complete": len(order["ordered_steps"]) == 6 and order["declared_only_not_executed"],
        "shopping_fences_all_closed": shopping["all_forbidden_paths_false"],
        "ri2_and_reexec_claims_immutable": ledger["pass"] and ledger["RI2_N33_DIAGNOSTIC_ONLY"] and ledger["REEXEC_PASS_NO_CARD_SHRINK_PRESERVED"],
        "u3_capture_not_performed": not parallel["U3_CAPTURE_PERFORMED"],
        "u3_not_authorized": not parallel["U3_CAPTURE_AUTHORIZED_BY_THIS_RESULT"],
        "sds_and_effect_not_run": not parallel["SDS_ENGINE_RUN"] and not parallel["CHANNEL_APPLICABILITY_INSPECTED"] and not parallel["SAT_SETS_RESCORED"] and not parallel["CARD_SHRINK_SCORED"],
        "all_execution_bits_false": parallel["all_execution_mutation_bits_false"],
        "all_authorization_bits_false": parallel["all_authorization_bits_false"],
        "auditor_does_not_import_issuer_or_engines": not any(fragment in name for name in own_imports for fragment in forbidden_own),
        "issuer_does_not_import_sds_or_ri2_compiler": not any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_ri2_natural_rule_instance_compiler" in name for name in issuer_imports),
    }
    return {"schema_version": "vesta.sds3.post-ri.independent-auditor.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_module_imported": False,
            "sds_engine_imported": False, "ri2_compiler_imported": False,
            "manifest_hash_recomputed": file_hash(result_root / "post_ri_stack_manifest.json"),
            "component_count_recomputed": len(manifest["components"])}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args(); report = audit(args.result_root)
    put(args.result_root / "independent_auditor_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
