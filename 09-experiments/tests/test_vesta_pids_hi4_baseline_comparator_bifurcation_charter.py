from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi4_baseline_comparator_bifurcation_charter_compiler.py"
SPEC = importlib.util.spec_from_file_location("hi4_compiler", MODULE)
HI4 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HI4)


class HI4BifurcationCharterTests(unittest.TestCase):
    def setUp(self):
        self.track_n = HI4.default_track_n()
        self.track_f = HI4.default_track_f()
        self.ht1 = HI4.default_ht1()

    def test_t1_entry_pin_mismatch_fails_closed(self):
        self.assertEqual(HI4.entry_pin_gate(False), "FAIL_ENTRY_PIN_MISMATCH")

    def test_t2_hi3r_gate_must_preserve_semantic_blocker(self):
        self.assertFalse(HI4.hi3r_state_gate("PASS"))

    def test_t3_three_official_gt_dependency_points_required(self):
        self.assertFalse(HI4.official_evidence_gate({"E1", "E2"}))

    def test_t4_track_n_cannot_suppress_official_gt(self):
        n = dict(self.track_n, ground_truth_visibility="SUPPRESSED")
        self.assertFalse(HI4.validate_track_n(n)["valid"])

    def test_t5_track_n_cannot_be_evaluator_only(self):
        n = dict(self.track_n, ground_truth_evaluator_only=True)
        self.assertFalse(HI4.validate_track_n(n)["valid"])

    def test_t6_track_n_not_fair_ab_eligible(self):
        n = dict(self.track_n, fair_vesta_ab_eligible=True)
        self.assertFalse(HI4.validate_track_n(n)["valid"])

    def test_t7_track_n_requires_descriptive_eligibility(self):
        n = dict(self.track_n, descriptive_baseline_eligible=False)
        self.assertFalse(HI4.validate_track_n(n)["valid"])

    def test_t8_track_f_cannot_use_bare_orthrus_name(self):
        f = dict(self.track_f, system_id="ORTHRUS")
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t9_track_f_is_not_official_orthrus(self):
        f = dict(self.track_f, official_orthrus=True)
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t10_track_f_gt_not_visible_during_reconstruction(self):
        f = dict(self.track_f, ground_truth_visibility="RECONSTRUCTION_VISIBLE")
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t11_track_f_visibility_cannot_exceed_vesta(self):
        f = dict(self.track_f, visibility_exceeds_vesta=True)
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t12_track_f_rejects_evaluator_output_or_attack_labels(self):
        f = dict(self.track_f, receives_evaluator_outputs=True)
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t13_track_f_current_fair_eligibility_is_forbidden(self):
        f = dict(self.track_f, fair_vesta_ab_eligible_now=True)
        self.assertFalse(HI4.validate_track_f(f)["valid"])

    def test_t14_track_identities_cannot_collapse(self):
        self.assertFalse(HI4.track_identity_gate("same", "same"))

    def test_t15_native_metric_is_not_superiority_evidence(self):
        self.assertEqual(HI4.classify_metric_evidence("TRACK_N_NATIVE"), "DESCRIPTIVE_ONLY")

    def test_t16_claim_ledgers_must_remain_separate(self):
        self.assertFalse(HI4.claim_ledger_separation(["OFFICIAL_ORTHRUS", "TRACK_F"], merged=True))

    def test_t17_gt_removal_is_semantic_change_not_wrapper(self):
        self.assertEqual(HI4.semantic_change_classification("REMOVE_OR_DELAY_GT"), "SEMANTIC_CHANGE")

    def test_t18_ht1_does_not_depend_on_track_n_execution(self):
        h = dict(self.ht1, depends_on_track_n_execution=True)
        self.assertFalse(HI4.validate_ht1(h)["valid"])

    def test_t19_ht1_cannot_import_track_n_gt_visible_state(self):
        h = dict(self.ht1, imports_track_n_gt_visible_state=True)
        self.assertFalse(HI4.validate_ht1(h)["valid"])

    def test_t20_ht1_requestability_requires_track_f_contracts(self):
        h = dict(self.ht1, track_f_identity_complete=False, requestable=True)
        self.assertFalse(HI4.validate_ht1(h)["valid"])

    def test_t21_hi4_does_not_authorize_hi4n(self):
        self.assertFalse(HI4.downstream_authorization_gate("HI4N", True))

    def test_t22_hi4_does_not_authorize_hi4f(self):
        self.assertFalse(HI4.downstream_authorization_gate("HI4F", True))

    def test_t23_hi4_does_not_authorize_ht1(self):
        self.assertFalse(HI4.downstream_authorization_gate("HT1", True))

    def test_t24_native_command_execution_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"native_execution": True}))

    def test_t25_source_patch_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"source_patch": True}))

    def test_t26_gt_dataset_content_access_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"ground_truth_content_read": True}))

    def test_t27_vesta_or_ht1_implementation_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"ht1_implementation": True}))

    def test_t28_superiority_ab_artifact_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"comparative_ab": True}))

    def test_t29_u5_mutation_or_reuse_is_rejected(self):
        self.assertFalse(HI4.forbidden_activity_gate({"u5_rewritten": True}))

    def test_t30_independent_verifier_cannot_import_compiler(self):
        self.assertFalse(HI4.verifier_import_gate(["vesta_pids_hi4_baseline_comparator_bifurcation_charter_compiler"]))

    def test_t31_charter_replay_mismatch_fails(self):
        self.assertEqual(HI4.replay_gate("a", "b"), "MISMATCH")

    def test_t32_exact_expected_matrix(self):
        self.assertTrue(HI4.validate_matrix(HI4.expected_eligibility_matrix()))


if __name__ == "__main__":
    unittest.main()
