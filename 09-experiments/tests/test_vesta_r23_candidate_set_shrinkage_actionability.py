import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r23_candidate_set_shrinkage_actionability.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r23", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class R23UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()

    def test_canonical_payload_is_order_stable(self):
        left = {"hit_claim_ids": ["b", "a"], "matched_predicate_values": {"X": [2, 1]}}
        right = {"matched_predicate_values": {"X": [1, 2]}, "hit_claim_ids": ["a", "b"]}
        self.assertEqual(self.m.canonical_payload(left), self.m.canonical_payload(right))

    def test_payload_difference_is_not_shrinkage(self):
        result = self.m.apply_observation_to_sat(
            ["q1", "q2"], {"q1": ["c1"], "q2": ["c2"]},
            {"qi": ["c1"], "qj": ["c2"]}, "BOTH", [])
        self.assertEqual(result["sat_after"], ["q1", "q2"])
        self.assertFalse(any(result["effect_channels"].values()))

    def test_candidate_keyed_positive_evidence_is_not_transferable(self):
        result = self.m.apply_observation_to_sat(
            ["q1", "q2", "q3"], {"q1": ["c1"], "q2": ["c2"], "q3": ["c3"]},
            {"qi": ["c1"], "qj": ["c2"]}, "BOTH", [])
        self.assertEqual(result["sat_after"], ["q1", "q2", "q3"])

    def test_pair_priority_protocol_failure(self):
        label = self.m.aggregate_pair_label([
            {"protocol_failure": True, "card_shrink": False, "obs_separated": True},
            {"protocol_failure": False, "card_shrink": True, "pair_shrink": True}])
        self.assertEqual(label, "PAIR_PROTOCOL_FAILURE")

    def test_observation_separation_without_shrink(self):
        label = self.m.aggregate_pair_label([
            {"protocol_failure": False, "card_shrink": False, "pair_shrink": False, "obs_separated": True}])
        self.assertEqual(label, "PAIR_DISTINGUISHED_NO_CARD_SHRINK")

    def test_nonseparated_observation_is_nondiscriminating(self):
        label = self.m.aggregate_pair_label([
            {"protocol_failure": False, "card_shrink": False, "pair_shrink": False, "obs_separated": False}])
        self.assertEqual(label, "PAIR_NONDISCRIMINATING")

    def test_card_label_no_shrink(self):
        self.assertEqual(self.m.aggregate_card_label([], []), "NO_CARD_LEVEL_SHRINKAGE")

    def test_h_adjudication(self):
        self.assertEqual(self.m.adjudicate_h(0, 0, 39, 8, 0), "H_B_SUPPORTED")
        self.assertEqual(self.m.adjudicate_h(0, 1, 38, 8, 0), "INCONCLUSIVE")
        self.assertEqual(self.m.adjudicate_h(8, 0, 39, 0, 0), "H_A_SUPPORTED")
        self.assertEqual(self.m.adjudicate_h(1, 0, 39, 7, 0), "MIXED")

    def test_governance_freezes_no_exclusion_authority(self):
        path = ROOT / "09-experiments/governance/gate2-vesta-r23-candidate-set-shrinkage-actionability-v0.1.json"
        gov = json.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(gov["results_observed_before_freeze"])
        self.assertEqual(gov["observation_application_rule"]["available_effect_channels"], [])
        self.assertFalse(gov["fences"]["NEW_EXCLUSION_AUTHORITY_INVENTED"])


if __name__ == "__main__":
    unittest.main()
