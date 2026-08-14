from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1"
BUNDLE = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1"
HIST = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1"
A1 = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_FREEZE_v0.1"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_sha(value) -> str:
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def file_map(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


def scan_keys(value) -> tuple[int, int]:
    expected_names = {"expected_ht2_status", "expected_relation", "expected_competition", "expected_complete", "correct_answer", "ground_truth_answer", "desired_result", "target_result", "expected_pass"}
    contamination = {"attack_label", "known_attack", "u5_record", "cadets_e3_record", "natural_record"}
    expected = contaminated = 0
    def walk(node):
        nonlocal expected, contaminated
        if isinstance(node, dict):
            for key, child in node.items():
                token = str(key).lower()
                expected += token in expected_names
                contaminated += token in contamination
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)
    walk(value)
    return expected, contaminated


def main() -> int:
    checks = []
    def check(name: str, condition: bool, detail=None):
        checks.append({"check": name, "status": "MATCH" if condition else "MISMATCH", "detail": detail})

    entry = load(RESULT / "entry_pin_validation.json")
    check("entry_pins", entry.get("status") == "MATCH" and all(x.get("status") == "MATCH" for x in entry.get("direct_pins", [])) and all(x.get("status") == "MATCH" for x in entry.get("inventories", [])))
    check("a1_bundle_identity", entry.get("a1_internal_bundle_digest") == "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b")
    check("a1_posthoc_label", load(RESULT / "a1_posthoc_label_preservation_report.json").get("RETROACTIVE_HISTORICAL_INTENT_CLAIMED") is False)
    historical_manifest = load(RESULT / "historical_fixture_source_manifest.json")
    current_hist = {p.relative_to(ROOT).as_posix(): sha(p) for p in HIST.rglob("*") if p.is_file()}
    check("historical_fixture_immutability", all(current_hist.get(row["path"]) == row["sha256"] for row in historical_manifest["rows"]))
    check("j01_immutability", sha(HIST / "J01_complete_single/fixture.json") == "5d2863b800a378005939942eb4b9a998ea307f095276ee59be81eb38c2e0905a")
    check("a1_authority_files_immutable", sha(A1 / "sha256sums.json") == "377a016fd15b014abcb8e6be93d9fb353e703a2fd3bd242bfd814edd12dc5764")
    recipes = list((RESULT / "recipes").glob("J*_materialization_recipe.json"))
    check("recipe_presence", len(recipes) == 19, len(recipes))
    recipe_registry = load(RESULT / "materialization_recipe_registry.json")
    registry_hashes = {row["fixture_id"]: row["recipe_sha256"] for row in recipe_registry["rows"]}
    recipe_hashes = {load(p)["source_fixture_id"]: canonical_sha(load(p)) for p in recipes}
    check("recipe_hashes", recipe_hashes == registry_hashes)
    chronology = load(RESULT / "recipe_freeze_chronology_report.json")
    check("recipe_before_input", chronology.get("first_input_sequence") == 20 and max(row["sequence"] for row in chronology["recipe_sequences"]) == 19)
    authorities = load(RESULT / "fx1_r1_field_authority_registry.json")
    check("field_authority", authorities.get("N_MATERIALIZATION_CRITICAL_AMBIGUITIES") == 0 and len(authorities.get("rows", [])) == 19)
    check("synthetic_namespace", load(RESULT / "fx1_r1_synthetic_namespace_contract.json").get("status") == "FROZEN")
    check("placeholder_registry", load(RESULT / "fx1_r1_canonical_synthetic_placeholder_registry.json").get("may_establish_ground_truth_correctness") is False)
    runtime_files = list(BUNDLE.glob("J*/fixture_input*.json"))
    check("runtime_input_count", len(runtime_files) == 20, len(runtime_files))
    expected_total = contamination_total = 0
    static_valid = 0
    required = {"run_id", "contract_version", "system_id", "input_provenance", "shared_reconstruction_input", "evidence_graph", "detector_artifacts", "visibility_contract", "mechanism_configuration", "charter_hashes"}
    for path in runtime_files:
        value = load(path)
        expected, contamination = scan_keys(value)
        expected_total += expected
        contamination_total += contamination
        if set(value) == required and value.get("input_provenance") == {"source_type": "SYNTHETIC", "natural_data": False, "cadets_e3": False, "ground_truth": False, "u5": False}:
            static_valid += 1
    check("static_input_completeness", static_valid == 20, static_valid)
    check("expected_result_leakage", expected_total == 0, expected_total)
    check("natural_gt_contamination", contamination_total == 0, contamination_total)
    j16 = load(BUNDLE / "J16_ht2_batch_rejection/action_contract.json")
    check("j16_a1_exact", j16.get("stage") == "HT2_BOUNDARY_PRE_INVOCATION" and j16.get("target") == "$.requested_operations" and j16.get("mutation") == {"op": "append", "value": "COMPILE_ATTACK_PATHS"} and j16.get("canonical_source_mutated_in_place") is False)
    j17 = load(BUNDLE / "J17_unknown_boundary_field/action_contract.json")
    check("j17_a1_exact", j17.get("stage") == "HT2_BOUNDARY_PRE_INVOCATION" and j17.get("target") == "$.fx1_unknown_boundary_field" and j17.get("value") == "SYNTHETIC_UNKNOWN_FIELD_SENTINEL_v1" and j17.get("canonical_source_mutated_in_place") is False)
    j18 = load(BUNDLE / "J18_post_ht2_mutation_rejected/mutation_action_contract.json")
    check("j18_separate_action", j18.get("stage") == "POST_HT2" and j18.get("target") == "$.compiled" and j18.get("raw_input_mutated") is False)
    check("special_actions_not_baked", "COMPILE_ATTACK_PATHS" not in (BUNDLE / "J16_ht2_batch_rejection/fixture_input.json").read_text(encoding="utf-8") and "fx1_unknown_boundary_field" not in (BUNDLE / "J17_unknown_boundary_field/fixture_input.json").read_text(encoding="utf-8") and "mutation" not in (BUNDLE / "J18_post_ht2_mutation_rejected/fixture_input.json").read_text(encoding="utf-8").lower())
    j19 = load(BUNDLE / "J19_permuted_order/permutation_contract.json")
    check("j19_permutation", j19.get("PERMUTATION_ONLY_DIFFERENCE") is True and j19.get("canonical_semantic_sha256_a") == j19.get("canonical_semantic_sha256_b"))
    j20 = load(RESULT / "j20_category_traceability_report.json")
    check("j20_traceability", j20.get("N_UNREGISTERED_J20_CATEGORIES") == 0 and all(row.get("historical_path") for row in j20.get("rows", [])))
    lineage = load(RESULT / "fx1_r1_source_authority_recipe_input_lineage.json")
    check("lineage", lineage.get("LINEAGE_COMPLETE") is True and len(lineage.get("rows", [])) == 19)
    check("dual_run", file_map(RESULT / "run_a") == file_map(RESULT / "run_b"))
    bundle_manifest = load(RESULT / "r2_executable_fixture_bundle_manifest.json")
    core = dict(bundle_manifest)
    internal = core.pop("FIXTURE_BUNDLE_MANIFEST_SHA256")
    core.pop("status")
    check("bundle_manifest_digest", canonical_sha(core) == internal)
    freeze = load(RESULT / "r2_executable_fixture_bundle_freeze_decision.json")
    check("bundle_freeze", freeze.get("FIXTURE_BUNDLE_FROZEN") is True and freeze.get("N_EXECUTABLE_FIXTURES_FOR_R2") == 20)
    gate = load(RESULT / "vesta_pids_hi4f_fx1_r1_gate_decision.json")
    check("scope_fences", gate.get("TRACK_F_INTEGRATION_RUNTIME_EXECUTED") is False and gate.get("C1_LIVE_ALIGNMENT_EXECUTED") is False and gate.get("HT2_INTEGRATION_RUNTIME_EXECUTED") is False and gate.get("F7_INTEGRATED_OUTPUT_SEALED") is False and gate.get("F8_EVALUATOR_EXECUTED") is False)
    check("downstream_fence", gate.get("HI4F_T_R2_REQUESTABLE") is True and gate.get("HI4F_T_R2_AUTHORIZED_BY_THIS_RESULT") is False and gate.get("TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE") is False)
    status = "MATCH" if all(row["status"] == "MATCH" for row in checks) else "MISMATCH"
    report = {"INDEPENDENT_VERIFIER_STATUS": status, "check_count": len(checks), "matched": sum(row["status"] == "MATCH" for row in checks), "mismatched": sum(row["status"] == "MISMATCH" for row in checks), "issuer_module_imported": False, "track_f_runtime_imported": False, "c1_runtime_imported": False, "ht2_runtime_imported": False, "rows": checks}
    (RESULT / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if status == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
