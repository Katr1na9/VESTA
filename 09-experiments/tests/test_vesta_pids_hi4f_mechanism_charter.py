from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "09-experiments" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import vesta_pids_hi4f_mechanism_charter_compiler as hi4f


def dep(**overrides):
    base = {
        "dependency_id": "D-SYNTH",
        "analysis_status": "COMPLETE",
        "consumer_analysis_complete": True,
        "evaluation_only": False,
        "reconstruction_influence": True,
        "exact_shared_input": None,
        "deterministic_observable_derivation": None,
        "intrinsic_gt_subroutine": False,
        "valid_non_gt_replacement_exists": False,
        "result_conditioned": False,
        "metric_conditioned": False,
    }
    base.update(overrides)
    return base


def test_t01_entry_pin_mismatch_fails_closed(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"x")
    with pytest.raises(hi4f.CharterViolation, match="ENTRY_PIN_MISMATCH"):
        hi4f.validate_pin_rows([{"path": str(p), "sha256": "0" * 64}])


def test_t02_ht2_stack_manifest_mismatch_fails(tmp_path):
    p = tmp_path / "stack.json"
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(hi4f.CharterViolation, match="ENTRY_PIN_MISMATCH"):
        hi4f.validate_pin_rows([{"path": str(p), "sha256": "f" * 64}])


def test_t03_track_f_identity_cannot_be_official():
    with pytest.raises(hi4f.CharterViolation, match="MISLABELED"):
        hi4f.validate_identity({"system_id": hi4f.SYSTEM_ID, "official_orthrus": True})


def test_t04_hi3r_blocker_cannot_be_minimized():
    with pytest.raises(hi4f.CharterViolation, match="HI3R_BLOCKER"):
        hi4f.validate_upstream_states({"hi3r_gate": "PASS"})


def test_t05_d1_d2_d3_evidence_required():
    with pytest.raises(hi4f.CharterViolation, match="KNOWN_GT_DEPENDENCY"):
        hi4f.validate_dependency_inventory([{"dependency_id": "D1"}])


def test_t06_discovered_dependency_cannot_be_omitted():
    with pytest.raises(hi4f.CharterViolation, match="UNREGISTERED_GT_DEPENDENCY"):
        hi4f.validate_dependency_inventory(
            [{"dependency_id": x} for x in ("D1", "D2", "D3")], discovered={"D1", "D2", "D3", "D4"}
        )


def test_t07_metric_only_requires_consumer_analysis():
    with pytest.raises(hi4f.CharterViolation, match="CONSUMER_ANALYSIS"):
        hi4f.classify_dependency(dep(evaluation_only=True, reconstruction_influence=False, consumer_analysis_complete=False))


def test_t08_unresolved_dependency_cannot_receive_invented_replacement():
    with pytest.raises(hi4f.CharterViolation, match="UNRESOLVED_REPLACEMENT"):
        hi4f.classify_dependency(dep(analysis_status="UNRESOLVED", exact_shared_input="seed_id"))


def test_t09_result_conditioned_replacement_rejected():
    with pytest.raises(hi4f.CharterViolation, match="RESULT_CONDITIONED"):
        hi4f.classify_dependency(dep(result_conditioned=True))


def test_t10_metric_conditioned_replacement_rejected():
    with pytest.raises(hi4f.CharterViolation, match="METRIC_CONDITIONED"):
        hi4f.classify_dependency(dep(metric_conditioned=True))


def test_t11_evaluator_only_relocation():
    assert hi4f.classify_dependency(dep(evaluation_only=True, reconstruction_influence=False)) == "EVALUATOR_ONLY_RELOCATION"


def test_t12_shared_input_binding():
    assert hi4f.classify_dependency(dep(exact_shared_input="detector.seed_id")) == "SHARED_INPUT_BINDING"


def test_t13_observable_derivation():
    rule = {"inputs": ["event_uuid"], "total": True, "deterministic": True}
    assert hi4f.classify_dependency(dep(deterministic_observable_derivation=rule)) == "OBSERVABLE_DETERMINISTIC_DERIVATION"


def test_t14_no_valid_replacement_fails_closed():
    assert hi4f.classify_dependency(dep()) == "FAIL_CLOSED_NO_VALID_NON_GT_REPLACEMENT"


def test_t15_intrinsic_gt_subroutine_excluded():
    assert hi4f.classify_dependency(dep(intrinsic_gt_subroutine=True)) == "EXCLUDE_GT_DEPENDENT_SUBROUTINE"


@pytest.mark.parametrize("name", ["ORTHRUS", "official ORTHRUS", "native ORTHRUS"])
def test_t16_forbidden_track_f_names(name):
    with pytest.raises(hi4f.CharterViolation, match="MISLABELED"):
        hi4f.validate_identity({"system_id": hi4f.SYSTEM_ID, "official_orthrus": False, "display_name": name})


def test_t17_semantic_equivalence_claim_rejected():
    with pytest.raises(hi4f.CharterViolation, match="EQUIVALENCE"):
        hi4f.validate_identity({"system_id": hi4f.SYSTEM_ID, "official_orthrus": False, "semantically_equivalent": True})


def test_t18_gt_on_f0_f7_surface_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_INPUT"):
        hi4f.validate_visible_inputs(["EvidenceGraph", "GroundTruth"])


def test_t19_evaluator_backflow_rejected():
    with pytest.raises(hi4f.CharterViolation, match="BACKFLOW"):
        hi4f.validate_no_backflow({"evaluator_to_generation": True})


def test_t20_track_n_private_state_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_INPUT"):
        hi4f.validate_visible_inputs(["TrackNPrivateState"])


def test_t21_human_favorable_seed_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_INPUT"):
        hi4f.validate_visible_inputs(["human_selected_favorable_seed"])


def test_t22_missing_authority_cannot_default_exclusive():
    with pytest.raises(hi4f.CharterViolation, match="CARDINALITY"):
        hi4f.validate_slot({"authority": None, "answer_cardinality": "EXACTLY_ONE"})


def test_t23_raw_slot_hidden_field_drop_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FIELD_ACCOUNTING"):
        hi4f.validate_field_mapping({"slot_id": "HT2_REQUIRED_FIELD"}, {"slot_id", "scope"})


def test_t24_raw_hypothesis_silent_default_rejected():
    with pytest.raises(hi4f.CharterViolation, match="SILENT_DEFAULT"):
        hi4f.validate_field_mapping({"trace_id": "HT2_REQUIRED_FIELD", "entry_claim": "DEFAULT"}, {"trace_id", "entry_claim"})


def test_t25_partial_candidate_cannot_fabricate_claim():
    with pytest.raises(hi4f.CharterViolation, match="FABRICATED"):
        hi4f.validate_candidate({"state": "RAW_PARTIAL_CANDIDATE_EMITTED", "missing_fields": ["entry_claim"], "entry_claim": "invented"})


def test_t26_no_witness_cannot_emit_empty_candidate():
    with pytest.raises(hi4f.CharterViolation, match="NO_MINIMUM_WITNESS"):
        hi4f.validate_candidate({"state": "RAW_CANDIDATE_EMITTED", "support_witnesses": []})


def test_t27_selected_subgraph_not_hypothesis_identity():
    with pytest.raises(hi4f.CharterViolation, match="SUBGRAPH_COLLAPSE"):
        hi4f.validate_hypothesis_identity({"hypothesis_id_source": "selected_subgraph_id"})


def test_t28_ht2_relation_cannot_change_traversal():
    with pytest.raises(hi4f.CharterViolation, match="BACKFLOW"):
        hi4f.validate_no_backflow({"ht2_relation_to_traversal": True})


def test_t29_ht2_completeness_cannot_change_emission():
    with pytest.raises(hi4f.CharterViolation, match="BACKFLOW"):
        hi4f.validate_no_backflow({"ht2_completeness_to_emission": True})


def test_t30_unknown_question_type_rejected():
    with pytest.raises(hi4f.CharterViolation, match="QUESTION_TYPE"):
        hi4f.validate_question_type("FAVORABLE_ATTACK_ROUTE")


def test_t31_heuristic_aliasing_rejected():
    with pytest.raises(hi4f.CharterViolation, match="HEURISTIC_ALIAS"):
        hi4f.validate_alias_policy({"method": "string_similarity"})


def test_t32_canonical_ordering_is_container_order_invariant():
    left = {"b": [3, 1, 2], "a": {"y": 2, "x": 1}}
    right = {"a": {"x": 1, "y": 2}, "b": [2, 3, 1]}
    assert hi4f.canonical_json(left, set_paths={("b",)}) == hi4f.canonical_json(right, set_paths={("b",)})


def test_t33_source_patch_detected():
    with pytest.raises(hi4f.CharterViolation, match="SOURCE_PATCH"):
        hi4f.validate_source_tree({"clean": False, "head_match": True})


def test_t34_native_runtime_import_detected():
    with pytest.raises(hi4f.CharterViolation, match="RUNTIME_IMPORT"):
        hi4f.validate_static_analysis_trace([{"operation": "import", "target": "orthrus"}])


def test_t35_native_execution_detected():
    with pytest.raises(hi4f.CharterViolation, match="NATIVE_EXECUTION"):
        hi4f.validate_static_analysis_trace([{"operation": "execute", "target": "src/orthrus.py"}])


@pytest.mark.parametrize("path", ["CADETS_E3/data.json", "ORTHRUS_GROUND_TRUTH/gt.json", "VESTA_SDS3_U5/records.jsonl"])
def test_t36_t38_forbidden_data_paths_rejected_before_open(path):
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_DATA_PATH"):
        hi4f.guard_path_access(path)


def test_t39_graph_traversal_implementation_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_IMPLEMENTATION"):
        hi4f.lint_implementation_text("def expand_neighbors(graph): pass")


def test_t40_vesta_ha1_hm1_implementation_rejected():
    with pytest.raises(hi4f.CharterViolation, match="FORBIDDEN_IMPLEMENTATION"):
        hi4f.lint_implementation_text("class HA1ActionPlanner: pass")


def test_t41_natural_effect_claim_rejected():
    with pytest.raises(hi4f.CharterViolation, match="NATURAL_CLAIM"):
        hi4f.lint_claims("natural competition established")


def test_t42_fair_ready_now_claim_rejected():
    with pytest.raises(hi4f.CharterViolation, match="PREMATURE_FAIR"):
        hi4f.lint_claims("Track F is fair A/B eligible now")


def test_t43_success_cannot_auto_authorize_implementation():
    with pytest.raises(hi4f.CharterViolation, match="AUTO_AUTH"):
        hi4f.validate_downstream_fence({"implementation_authorized": True})


def test_t44_independent_verifier_must_not_import_issuer():
    verifier = SCRIPTS / "vesta_pids_hi4f_independent_verifier.py"
    assert verifier.exists()
    assert "import vesta_pids_hi4f_mechanism_charter_compiler" not in verifier.read_text(encoding="utf-8")


def test_t45_replay_mismatch_fails():
    with pytest.raises(hi4f.CharterViolation, match="REPLAY_MISMATCH"):
        hi4f.validate_replay(b"a", b"b")


def test_t46_c01_c15_expected_outcomes():
    report = hi4f.run_fixture_contracts(ROOT / "09-experiments" / "fixtures" / "VESTA_PIDS_HI4F_MECHANISM_CHARTER_v0.1")
    assert report["passed"] == 15
    assert report["failed"] == 0


def test_t47_authorized_upstream_regression_counts():
    assert hi4f.validate_authorized_regression({"HT2": 140, "HT1": 80, "HI4": 53, "HI3R": 59}) is True


def test_t48_complete_sha_manifest(tmp_path):
    p = tmp_path / "a.json"
    p.write_text("{}\n", encoding="utf-8")
    rows = [{"path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size}]
    assert hi4f.validate_sha_manifest(rows)["status"] == "MATCH"
