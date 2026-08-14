from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi3r_native_orthrus_replay_runner.py"
SPEC = importlib.util.spec_from_file_location("hi3r_runner", MODULE)
HI3R = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HI3R)


class HI3RNativeReplayTests(unittest.TestCase):
    def test_t1_entry_pin_mismatch_fails_closed(self):
        self.assertEqual(HI3R.entry_pin_gate(False), "FAIL_ENTRY_PIN_MISMATCH")

    def test_t2_asset_mismatch_fails_before_import(self):
        self.assertFalse(HI3R.asset_gate(13, 12, native_imported=False)["admitted"])

    def test_t3_wrong_orthrus_identity_fails(self):
        self.assertFalse(HI3R.source_gate(False, True, True)["admitted"])

    def test_t4_wrong_pidsmaker_identity_fails(self):
        self.assertFalse(HI3R.source_gate(True, False, True)["admitted"])

    def test_t5_dirty_source_fails(self):
        self.assertFalse(HI3R.source_gate(True, True, False)["admitted"])

    def test_t6_network_attempt_rejected(self):
        self.assertFalse(HI3R.process_allowed("download", network=True))

    def test_t7_missing_dependency_is_success_b(self):
        self.assertEqual(HI3R.dependency_gate(False), "BLOCKED_DOCUMENTED_DEPENDENCY_UNAVAILABLE")

    def test_t8_semantic_patch_is_success_b(self):
        self.assertEqual(HI3R.compatibility_gate("SEMANTIC_PATCH_REQUIRED"), "BLOCKED_SEMANTIC_PATCH_REQUIRED")

    def test_t9_frozen_identity_drift_rejected(self):
        self.assertFalse(HI3R.frozen_identity_match({"target":"CADETS_E3"}, {"target":"E5"}))

    def test_t10_gt_before_native_seal_rejected(self):
        self.assertFalse(HI3R.gt_access_allowed("S8", False, True))

    def test_t11_gt_before_shared_seal_rejected(self):
        self.assertFalse(HI3R.gt_access_allowed("S8", True, False))

    def test_t12_gt_on_reconstruction_surface_fails(self):
        self.assertEqual(HI3R.surface_gate("NativeReconstructionInput", True), "FAIL_GROUND_TRUTH_LEAKAGE")

    def test_t13_gt_on_hi2_surface_fails(self):
        self.assertEqual(HI3R.surface_gate("SharedReconstructionInput", True), "FAIL_GROUND_TRUTH_LEAKAGE")

    def test_t14_evaluator_backflow_fails(self):
        self.assertFalse(HI3R.backflow_gate(1))

    def test_t15_unregistered_native_field_fails(self):
        self.assertEqual(HI3R.native_field_gate(["MAPPED_TO_SHARED_FIELD", "UNACCOUNTED"]), "FAIL_NATIVE_CONTRACT_MISMATCH")

    def test_t16_empty_result_is_preserved(self):
        self.assertEqual(HI3R.reconstruction_status([], []), "VALID_NATIVE_EMPTY_RESULT")

    def test_t17_seed_identity_mismatch_fails(self):
        self.assertEqual(HI3R.compare_selected_identities(["a"], ["b"]), "FAIL_NATIVE_NONDETERMINISM")

    def test_t18_node_edge_identity_mismatch_fails(self):
        self.assertEqual(HI3R.compare_selected_identities(["n1", "e1"], ["n1", "e2"]), "FAIL_NATIVE_NONDETERMINISM")

    def test_t19_numeric_difference_within_tolerance_passes(self):
        self.assertTrue(HI3R.numeric_close(1.0, 1.0000005, 1e-6, 1e-6))

    def test_t20_third_run_rejected(self):
        self.assertFalse(HI3R.run_count_allowed(3))

    def test_t21_unavailable_metric_not_synthesized(self):
        self.assertEqual(HI3R.metric_status(False, None), "EXPLICITLY_UNAVAILABLE")

    def test_t22_manual_intervention_rejected(self):
        self.assertFalse(HI3R.intervention_gate(True))

    def test_t23_vesta_policy_artifact_rejected(self):
        self.assertFalse(HI3R.forbidden_artifact_gate(["vesta_policy_output.json"]))

    def test_t24_ht_artifact_rejected(self):
        self.assertFalse(HI3R.forbidden_artifact_gate(["ht1_trace_schema.json"]))

    def test_t25_comparative_arm_rejected(self):
        self.assertFalse(HI3R.forbidden_artifact_gate(["vesta_arm_metrics.json"]))

    def test_t26_u5_credit_use_rejected(self):
        self.assertFalse(HI3R.u5_gate(mutated=False, effect_credit_used=True))

    def test_t27_old_failure_rewrite_rejected(self):
        self.assertFalse(HI3R.history_gate(old_fail_preserved=False, r1_success_preserved=True))

    def test_t28_r1_mutation_rejected(self):
        self.assertFalse(HI3R.history_gate(old_fail_preserved=True, r1_success_preserved=False))

    def test_t29_verifier_imports_runner_rejected(self):
        self.assertFalse(HI3R.verifier_import_gate(["vesta_pids_hi3r_native_orthrus_replay_runner"]))

    def test_t30_replay_manifest_mismatch_fails(self):
        self.assertEqual(HI3R.manifest_replay_gate("a", "b"), "MISMATCH")


if __name__ == "__main__":
    unittest.main()
