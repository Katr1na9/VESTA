import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_x1_independent_block_census.py"


def module():
    spec = importlib.util.spec_from_file_location("vesta_x1", SCRIPT)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class X1CensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x1 = module()
        cls.inventory = cls.x1.inventory_blocks(ROOT)
        cls.cards = cls.x1.feasibility_cards(ROOT, cls.inventory)
        cls.probes = cls.x1.structural_probes(ROOT, cls.inventory)

    def test_inventory_counts_blocks_not_queries(self):
        self.assertEqual(13, len(self.inventory))
        self.assertTrue(all("query" not in row["independence_basis"].lower() for row in self.inventory))

    def test_phase1_r02_is_historical_not_new_block(self):
        r02 = [row for row in self.inventory if row.get("source_case_id") == "R02"]
        self.assertEqual(1, len(r02))
        self.assertEqual("PHASE1_HISTORICAL_BLOCK", r02[0]["phase1_relation"])
        self.assertEqual("FAIL", r02[0]["IB"]["IB-2"])

    def test_t_and_m_cards_are_separate_and_complete(self):
        self.assertEqual(13, len(self.cards))
        self.assertTrue(all(set(row["T_card"]) == {"T0", "T1", "T2", "T3", "T4"} for row in self.cards))
        self.assertTrue(all(set(row["M_card"]) == {"M0", "M1", "M2", "M3", "M4"} for row in self.cards))

    def test_mask_registry_frozen_and_random_is_sensitivity_only(self):
        registry = self.x1.mask_registry(ROOT)
        random = [row for row in registry["operators"] if row["operator_id"] == "M_RANDOM_EDGE_SUBSAMPLE"][0]
        self.assertFalse(random["primary_threat"])
        self.assertTrue(registry["frozen_before_structural_probes"])

    def test_probes_are_structural_without_comparative_outputs(self):
        text = str(self.probes)
        self.assertNotIn("false_exclusion", text.lower())
        self.assertNotIn("EXCLUDED", text)
        self.assertTrue(all(row["comparative_arms_executed"] is False for row in self.probes))

    def test_qualifying_is_full_conjunction(self):
        register = self.x1.qualify(self.inventory, self.cards, self.probes)
        for row in register:
            expected = all(value == "PASS" for value in row["IB"].values()) and row["T_PASS"] and row["M_PASS"] and row["ND_PASS"]
            self.assertEqual(expected, row["QUALIFYING_BLOCK"])

    def test_gate_uses_block_count(self):
        register = self.x1.qualify(self.inventory, self.cards, self.probes)
        decision = self.x1.gate_decision(register)
        self.assertEqual("PASS_CENSUS_READY_FOR_X2", decision["X1_GATE"])
        self.assertGreaterEqual(decision["N_QUALIFYING_BLOCKS"], 3)

    def test_no_comparative_arm_api(self):
        self.assertFalse(hasattr(self.x1, "run_comparative_arms"))


if __name__ == "__main__":
    unittest.main()
