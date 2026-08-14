import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_p31_selective_completeness_census.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_p31", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VestaP31Tests(unittest.TestCase):
    def setUp(self):
        self.m = load_module()
        self.gov = json.loads((ROOT / self.m.GOV_REL).read_text(encoding="utf-8"))

    def test_preregistration_is_census_only(self):
        self.assertTrue(self.gov["census_only"])
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["hard_boundaries"]["COMPARATIVE_ARMS_EXECUTED"])

    def test_operator_is_content_agnostic_and_frozen(self):
        op = self.gov["mask_operator_freeze"]
        self.assertEqual(op["operator_id"], "M_RETENTION_SHARD_SELECTIVE_LOSS")
        self.assertEqual(op["operator_class"], "CONTENT_AGNOSTIC_SCOPE_FAILURE")
        self.assertEqual(op["retuning_after_probe"], "FORBIDDEN")

    def test_scope_contracts_are_distinct(self):
        p = self.gov["scope_contract_protocol"]
        self.assertNotEqual(p["PHI_SAT"]["scope_id"], p["PHI_UNSAT"]["scope_id"])
        self.assertTrue(p["scope_members_must_be_disjoint"])
        self.assertFalse(p["same_bc_object_shared"])

    def test_build_contract_uses_lexical_partition(self):
        row = self.m.build_contract("B", ["z", "a", "m"], {"a", "m", "z"})
        self.assertEqual(row["phi_sat"]["scope_members"], ["a"])
        self.assertEqual(row["phi_unsat"]["scope_members"], ["m", "z"])
        self.assertEqual(row["masked_e_present_ids"], ["m", "z"])

    def test_gates_qualify_valid_contract(self):
        row = self.m.build_contract("B", ["a", "b"], {"a", "b"})
        checked = self.m.evaluate_gates(row)
        self.assertEqual([checked[f"G{i}"] for i in range(1, 5)], ["PASS"] * 4)
        self.assertTrue(checked["QUALIFYING_SELECTIVE_BLOCK"])

    def test_single_member_fails_separability_without_dropping_block(self):
        checked = self.m.evaluate_gates(self.m.build_contract("B", ["a"], {"a"}))
        self.assertEqual(checked["G2"], "FAIL")
        self.assertEqual(checked["G3"], "FAIL")
        self.assertFalse(checked["QUALIFYING_SELECTIVE_BLOCK"])
        self.assertEqual(checked["census_disposition"], "INCLUDED_NONQUALIFYING")

    def test_missing_sat_support_fails_g4(self):
        checked = self.m.evaluate_gates(self.m.build_contract("B", ["a", "b"], {"b"}))
        self.assertEqual(checked["G4"], "FAIL")

    def test_route_gate_thresholds(self):
        self.assertEqual(self.m.route_gate(3)["P31_GATE"], "PASS_CENSUS_READY_FOR_P32")
        self.assertEqual(self.m.route_gate(2)["P31_GATE"], "PARTIAL_INSUFFICIENT_FOR_EFFECT_TRACK")
        self.assertEqual(self.m.route_gate(0)["P31_GATE"], "STOP_ROUTE_P_PERMANENT")
        self.assertEqual(self.m.route_gate(2)["ROUTE_P_EFFECT_TRACK"], "PERMANENTLY_CLOSED")

    def test_forbidden_arm_paths_fail_closed(self):
        with self.assertRaises(ValueError):
            self.m.assert_allowed_read("09-experiments/results/X/run1/public/B/arm_outputs.json")

    def test_bundle_has_no_comparative_outcome_vocabulary(self):
        bundle = {"gates": [{"G1": "PASS"}], "comparative_arms_executed": False}
        self.assertEqual(self.m.forbidden_key_hits(bundle), [])
        self.assertIn("unsafe_pruning", self.m.forbidden_key_hits({"unsafe_pruning": 0}))

    def test_all_structurally_eligible_blocks_are_retained(self):
        blocks = self.m.load_candidate_blocks(ROOT)
        self.assertEqual(len(blocks), 12)
        self.assertEqual(len({b["block_id"] for b in blocks}), 12)

    def test_deterministic_bundle(self):
        a = self.m.build_census_bundle(ROOT)
        b = self.m.build_census_bundle(ROOT)
        self.assertEqual(self.m.canonical_bytes(a), self.m.canonical_bytes(b))


if __name__ == "__main__":
    unittest.main()
