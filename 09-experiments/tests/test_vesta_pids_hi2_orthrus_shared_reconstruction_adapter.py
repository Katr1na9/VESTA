#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi2_orthrus_shared_reconstruction_adapter.py"
SPEC = importlib.util.spec_from_file_location("vesta_pids_hi2_adapter_under_test", MODULE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load HI2 adapter")
ADAPTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ADAPTER)


class HI2AdapterTests(unittest.TestCase):
    def test_f1_minimal_native_input_maps_to_complete_shared_input(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(set(result["shared_input"]), set(ADAPTER.SHARED_INPUT_FIELDS))

    def test_f2_native_subgraph_maps_to_complete_shared_output(self) -> None:
        shared_input = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())["shared_input"]
        result = ADAPTER.shared_output_from_native_reconstruction(
            ADAPTER.fixture_native_output(), shared_input
        )
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(set(result["shared_output"]), set(ADAPTER.SHARED_OUTPUT_FIELDS))

    def test_f3_ground_truth_is_evaluator_only_and_not_on_policy_surface(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input(include_gt=True))
        encoded = json.dumps(result["shared_input"], sort_keys=True)
        self.assertNotIn("y_true", encoded)
        self.assertNotIn("ground_truth", encoded)
        gt_rows = [row for row in result["accounting_rows"] if "y_true" in row["native_field"]]
        self.assertTrue(gt_rows)
        self.assertTrue(all(row["disposition"] == "EXPLICITLY_EVALUATOR_ONLY" for row in gt_rows))

    def test_f4_unknown_field_is_explicitly_accounted(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input(include_extra=True))
        rows = [row for row in result["accounting_rows"] if "unknown_extension" in row["native_field"]]
        self.assertTrue(rows)
        self.assertTrue(all(row["disposition"] == "EXPLICITLY_NON_VISIBLE" for row in rows))

    def test_f5_missing_required_field_fails_closed(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input(missing_graph_hash=True))
        self.assertEqual(result["status"], "INVALID_INPUT")
        self.assertIn("MISSING_GRAPH_SHA256", result["reason_codes"])
        self.assertNotIn("shared_input", result)

    def test_f6_dual_encode_is_byte_exact(self) -> None:
        native = ADAPTER.fixture_native_input(include_extra=True)
        one = ADAPTER.native_to_shared_input(native)["shared_input"]
        two = ADAPTER.native_to_shared_input(native)["shared_input"]
        self.assertEqual(ADAPTER.canonical_sha256(one), ADAPTER.canonical_sha256(two))
        self.assertEqual(ADAPTER.canonical_bytes(one), ADAPTER.canonical_bytes(two))

    def test_input_accounting_is_complete_without_hidden_drop(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input(include_gt=True, include_extra=True))
        self.assertEqual(result["accounting_pct"], 100)
        self.assertEqual(result["hidden_drops"], 0)
        self.assertEqual(result["silent_defaults"], 0)
        self.assertTrue(all(row["disposition"] in ADAPTER.ACCOUNTED_DISPOSITIONS for row in result["accounting_rows"]))

    def test_output_accounting_and_explicit_absence(self) -> None:
        shared_input = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())["shared_input"]
        native = ADAPTER.fixture_native_output(include_steps=False, include_extra=True)
        result = ADAPTER.shared_output_from_native_reconstruction(native, shared_input)
        self.assertEqual(result["accounting_pct"], 100)
        self.assertEqual(result["hidden_drops"], 0)
        self.assertTrue(any(row["disposition"] == "EXPLICITLY_ABSENT" for row in result["accounting_rows"]))

    def test_identifier_lineage_is_recomputable(self) -> None:
        result = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())
        for row in result["identifier_lineage"]:
            self.assertEqual(row["lineage_hash"], ADAPTER.lineage_hash(row["native_identity"], row["shared_identity"]))

    def test_cost_counters_are_deterministic(self) -> None:
        shared_input = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())["shared_input"]
        native = ADAPTER.fixture_native_output()
        one = ADAPTER.shared_output_from_native_reconstruction(native, shared_input)["shared_output"]["cost_ledger"]
        two = ADAPTER.shared_output_from_native_reconstruction(native, shared_input)["shared_output"]["cost_ledger"]
        self.assertEqual(one, two)

    def test_objects_remain_separate_and_stubs_remain_empty(self) -> None:
        shared_input = ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())["shared_input"]
        shared = ADAPTER.shared_output_from_native_reconstruction(ADAPTER.fixture_native_output(), shared_input)["shared_output"]
        self.assertEqual(shared["remaining_trace_hypotheses"], [])
        self.assertEqual(shared["frontier_actions"], [])
        self.assertNotEqual(shared["selected_subgraph"], shared["remaining_trace_hypotheses"])
        self.assertEqual(shared["certificate_stub"]["status"], "UNKNOWN")
        self.assertFalse(shared["certificate_stub"]["issued"])

    def test_passthrough_slot_has_no_vesta_policy(self) -> None:
        result = ADAPTER.run_reconstruction_slot(
            ADAPTER.native_to_shared_input(ADAPTER.fixture_native_input())["shared_input"],
            sealed_native_output=ADAPTER.fixture_native_output(),
        )
        self.assertEqual(result["slot_mode"], "SEALED_FIXTURE_ORACLE_PASSTHROUGH")
        self.assertFalse(result["VESTA_POLICY_IMPLEMENTED"])


if __name__ == "__main__":
    unittest.main()
