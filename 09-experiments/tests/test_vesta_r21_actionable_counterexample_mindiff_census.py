import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r21_actionable_counterexample_mindiff_census.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r21", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class VestaR21Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r21 = load_module()

    def test_unordered_pairs_are_complete_and_deterministic(self):
        pairs = self.r21.enumerate_ce_pairs("C", ["z", "a", "m"])
        self.assertEqual([(r["candidate_a"], r["candidate_b"]) for r in pairs], [("a", "m"), ("a", "z"), ("m", "z")])

    def test_query_mindiff_uses_registered_observables(self):
        definition = {
            "anchor_event_uuid": "A",
            "query_id": "Q",
            "seed_entity_uuid": "S",
            "terminal_entity_uuid": "T",
            "direction": "FORWARD",
            "max_depth": 2,
            "time_start_nanos": 1,
            "time_end_nanos": 2,
        }
        row = self.r21.query_mindiff("C", "ANCHOR_DIRECT_EVENT_REQUIRED", "ALT_OTHER_DIRECT_EVENT", definition)
        self.assertIn("Q.DIRECT_EVENT_UUID_SET", row["observable_predicate_ids"])
        self.assertNotIn("candidate_id", json.dumps(row["exclusive_predicates_A"]))
        self.assertNotIn("candidate_id", json.dumps(row["exclusive_predicates_B"]))

    def test_component_mindiff_is_symmetric_and_claim_bound(self):
        nodes = {
            "N1": {"node_id": "N1", "stage": "x", "required_claim_ids": ["C1"]},
            "N2": {"node_id": "N2", "stage": "y", "required_claim_ids": ["C2"]},
        }
        row = self.r21.component_mindiff("CARD", "N1", "N2", nodes, [])
        self.assertEqual(row["exclusive_predicates_A"]["C.REQUIRED_CLAIM_ID_SET"], ["C1"])
        self.assertEqual(row["exclusive_predicates_B"]["C.REQUIRED_CLAIM_ID_SET"], ["C2"])

    def test_full_materialization_without_sat_shrink_is_unresolvable(self):
        predicates = {
            "n_ce_sat_candidates": 2,
            "n_observable_mindiff_predicates": 3,
            "n_legal_readonly_actions": 4,
            "distinct_outcome_partitions": 1,
            "costs_differ_or_order_dependency": True,
            "exists_observation_that_can_shrink_SAT_set": False,
            "actions_truth_blind": True,
            "all_catalog_actions_enumerated": True,
        }
        self.assertEqual(self.r21.classify_card(predicates), "UNRESOLVABLE_UNDER_CATALOG")

    def test_gate_accepts_complete_negative_census(self):
        counts = {"ACTIONABLE_MULTI_ACTION": 0, "ACTIONABLE_SINGLE_ACTION": 0, "UNRESOLVABLE_UNDER_CATALOG": 16, "NO_KNOWN_DISTINGUISHING_ACTION": 0}
        self.assertEqual(self.r21.route_gate(counts), "FAIL_NO_ACTIONABLE_DISTINCTION")

    def test_truth_blind_lint_rejects_forbidden_action_key(self):
        report = self.r21.truth_blind_lint({"actions": [{"action_id": "bad", "evaluator_only": True}]})
        self.assertEqual(report["status"], "FAIL")

    def test_no_alternative_merge(self):
        governance = json.loads((ROOT / "09-experiments/governance/gate2-vesta-r21-actionable-counterexample-mindiff-census-v0.1.json").read_text(encoding="utf-8"))
        self.assertFalse(governance["alternative_merge_allowed"])
        self.assertFalse(governance["results_observed_before_freeze"])


if __name__ == "__main__":
    unittest.main()
