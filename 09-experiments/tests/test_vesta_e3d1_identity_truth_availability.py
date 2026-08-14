import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e3d1-identity-truth-availability-v0.1.json"

def load(path): return json.loads(path.read_text(encoding="utf-8"))

class IdentityTruthAvailabilityTests(unittest.TestCase):
    def test_audit_only_and_no_gold(self):
        gov = load(GOV)
        self.assertTrue(gov["audit_only"])
        self.assertFalse(gov["gold_labels_authorized"])
        result = load(OUT / "availability_decision.json")
        self.assertIn(result["identity_truth"], {"FEASIBLE","PARTIAL","UNAVAILABLE"})
        self.assertFalse(result["gold_labels_built"])

    def test_circularity_and_claim_ceiling(self):
        circular = load(OUT / "circularity_checklist.json")
        self.assertEqual("PASS", circular["status"])
        self.assertFalse(circular["m3_accepted_aliases_used_as_gold"])
        self.assertFalse(circular["b10_structure_labels_used_as_gold"])
        ceiling = load(OUT / "claim_ceiling_register.json")
        self.assertFalse(ceiling["false_comparable_claimed"])
        self.assertEqual("BLOCKED", ceiling["P_CROSS_UP"])

    def test_truth_stubs_are_null(self):
        stubs = load(OUT / "design_stubs.json")
        self.assertTrue(stubs["rows"])
        self.assertTrue(all(row["truth_label"] is None for row in stubs["rows"]))

if __name__ == "__main__": unittest.main()
