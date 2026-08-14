#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi3_native_orthrus_baseline_runner.py"
SPEC = importlib.util.spec_from_file_location("vesta_pids_hi3_runner_under_test", MODULE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load HI3 runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class HI3NativeBaselineTests(unittest.TestCase):
    def test_t1_entry_pin_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pin.txt").write_text("wrong", encoding="utf-8")
            report = RUNNER.validate_entry_pins(
                [{"pin_id": "P", "path": "pin.txt", "sha256": "0" * 64}], root
            )
        self.assertFalse(report["all_match"])
        self.assertEqual(report["decision"], "FAIL_CLOSED_ENTRY_PIN_MISMATCH")

    def test_t2_wrong_orthrus_commit_fails_closed(self) -> None:
        result = RUNNER.validate_checkout_state(
            {"present": True, "commit": "bad", "clean": True, "tree_matches": True},
            RUNNER.ORTHRUS_COMMIT,
            "ORTHRUS",
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("WRONG_ORTHRUS_COMMIT", result["reason_codes"])

    def test_t3_wrong_pidsmaker_commit_fails_closed(self) -> None:
        result = RUNNER.validate_checkout_state(
            {"present": True, "commit": "bad", "clean": True, "tree_matches": True},
            RUNNER.PIDSMAKER_COMMIT,
            "PIDSMaker",
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("WRONG_PIDSMAKER_COMMIT", result["reason_codes"])

    def test_t4_dirty_or_source_mutated_checkout_fails_closed(self) -> None:
        dirty = RUNNER.validate_checkout_state(
            {"present": True, "commit": RUNNER.ORTHRUS_COMMIT, "clean": False, "tree_matches": True},
            RUNNER.ORTHRUS_COMMIT,
            "ORTHRUS",
        )
        mutated = RUNNER.validate_checkout_state(
            {"present": True, "commit": RUNNER.ORTHRUS_COMMIT, "clean": True, "tree_matches": False},
            RUNNER.ORTHRUS_COMMIT,
            "ORTHRUS",
        )
        self.assertIn("DIRTY_NATIVE_CHECKOUT", dirty["reason_codes"])
        self.assertIn("NATIVE_SOURCE_MUTATED", mutated["reason_codes"])

    def test_t5_missing_required_asset_is_explicit_blocker_without_metrics(self) -> None:
        result = RUNNER.assess_required_assets(
            [{"asset_id": "database", "required": True, "present": False}]
        )
        self.assertEqual(result["gate"], "BLOCKED_EXTERNAL_NATIVE_ASSETS")
        self.assertFalse(result["full_native_pipeline_executed"])
        self.assertFalse(result["baseline_metrics_present"])

    def test_t6_ground_truth_on_reconstruction_surface_is_rejected(self) -> None:
        result = RUNNER.validate_reconstruction_surface(
            {"graph": {}, "detector": {"y_true": [1]}}
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("GROUND_TRUTH_ON_RECONSTRUCTION_SURFACE", result["reason_codes"])

    def test_t7_native_extra_field_not_covered_by_hi2_is_contract_mismatch(self) -> None:
        result = RUNNER.validate_hi2_accounting(
            [{"native_field": "new_native_field", "disposition": "UNACCOUNTED"}]
        )
        self.assertEqual(result["gate"], "FAIL_NATIVE_CONTRACT_MISMATCH")
        self.assertEqual(result["hidden_drops"], 0)

    def test_t8_empty_native_reconstruction_is_preserved(self) -> None:
        result = RUNNER.classify_native_reconstruction(
            {"subgraph_nodes": [], "subgraph_edges": [], "status": "COMPLETE"}
        )
        self.assertEqual(result, "VALID_NATIVE_EMPTY_RESULT")

    def test_t9_threshold_or_configuration_mutation_is_rejected(self) -> None:
        result = RUNNER.validate_run_immutability(
            {"configuration_sha256": "a", "thresholds_sha256": "b", "seed": 4},
            {"configuration_sha256": "x", "thresholds_sha256": "b", "seed": 4},
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("CONFIGURATION_MUTATION_BETWEEN_RUNS", result["reason_codes"])

    def test_t10_run_replay_set_mismatch_fails(self) -> None:
        result = RUNNER.compare_native_replay(
            {"selected_node_ids": ["n1"], "selected_edge_ids": ["e1"]},
            {"selected_node_ids": ["n2"], "selected_edge_ids": ["e1"]},
        )
        self.assertEqual(result["status"], "MISMATCH")
        self.assertEqual(result["gate"], "FAIL_NATIVE_NONDETERMINISM")

    def test_t11_adapter_lineage_recomputation_matches(self) -> None:
        row = RUNNER.make_lineage_row("native-1", "shared-1")
        result = RUNNER.recompute_identifier_lineage([row])
        self.assertTrue(result["match"])
        self.assertTrue(result["identifier_lineage_recomputable"])

    def test_t12_cost_counter_recomputation_matches(self) -> None:
        ledger = {"event_read": 2, "entity_read": 3, "byte_read": 5, "total_units": 10}
        result = RUNNER.recompute_cost_counter(ledger)
        self.assertTrue(result["match"])
        self.assertTrue(result["cost_counters_deterministic"])

    def test_t13_u5_mutation_attempt_is_rejected(self) -> None:
        result = RUNNER.validate_immutable_hash("before", "after", "U5")
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("U5_MUTATION_DETECTED", result["reason_codes"])

    def test_t14_fixture_only_artifact_cannot_be_presented_as_native(self) -> None:
        result = RUNNER.validate_native_provenance(
            {"artifact_class": "SEALED_CONTRACT_FIXTURE", "presented_as_native": True}
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("FIXTURE_LAUNDERING_AS_NATIVE", result["reason_codes"])

    def test_t15_vesta_policy_module_or_output_is_rejected(self) -> None:
        result = RUNNER.validate_forbidden_outputs(
            ["native_manifest.json", "vesta_policy_output.json"]
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("VESTA_POLICY_OUTPUT_DETECTED", result["reason_codes"])

    def test_t16_success_conditioned_third_run_is_rejected(self) -> None:
        result = RUNNER.validate_native_run_count(
            [{"run_id": 1}, {"run_id": 2}, {"run_id": 3, "reason": "obtain_nonempty"}],
            required=2,
        )
        self.assertEqual(result["status"], "REJECT")
        self.assertIn("SUCCESS_CONDITIONED_EXTRA_RUN", result["reason_codes"])


if __name__ == "__main__":
    unittest.main()
