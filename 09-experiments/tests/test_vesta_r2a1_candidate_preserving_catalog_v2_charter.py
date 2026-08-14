import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r2a1_catalog_v2_charter.py"
RESULT = ROOT / "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r2a1-candidate-preserving-catalog-v2-charter-v0.1.json"
R22_PAIRS = ROOT / "09-experiments/results/VESTA_R22_OBSERVATIONAL_DISTINGUISHABILITY_CATALOG_GAP_AUDIT_v0.1/per_pair_audit.jsonl"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r2a1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class VestaR2A1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r2a1 = load_module()

    def test_primary_register_is_exact_r22_catalog_missing_set(self):
        register = load_json(RESULT / "primary_pair_register.json")
        observed = {
            row["pair_id"]
            for row in load_jsonl(R22_PAIRS)
            if row["label"] == "DISTINGUISHING_EVIDENCE_EXISTS_BUT_CATALOG_MISSING"
        }
        self.assertEqual(register["pair_count"], 39)
        self.assertEqual(set(register["pair_ids"]), observed)
        self.assertEqual(set(register["pair_ids"]), set(self.r2a1.PRIMARY_PAIR_IDS))
        self.assertTrue(register["post_hoc_selection_forbidden"])

    def test_secondary_register_has_no_merge_and_no_credit(self):
        register = load_json(RESULT / "secondary_equivalence_register.json")
        self.assertEqual(register["pair_count"], 8)
        self.assertTrue(register["NO_MERGE"])
        self.assertTrue(register["NO_R2A_SUCCESS_CREDIT"])
        self.assertTrue(register["NO_CATALOG_V2_TARGET"])
        self.assertTrue(register["R2E_NOT_AUTHORIZED"])

    def test_action_schema_is_candidate_preserving_and_truth_blind(self):
        schema = load_json(RESULT / "catalog_v2_action_schema.json")
        required = {
            "hit_claim_ids",
            "hit_stages",
            "hit_source_pointers",
            "subject_object_bindings",
            "support_class",
            "zero_hit_legality",
        }
        self.assertGreaterEqual(len(schema["action_templates"]), 4)
        for action in schema["action_templates"]:
            self.assertEqual(action["applicable_readiness"], ["COMPONENT_LEVEL_READY"])
            self.assertTrue(action["read_only"])
            self.assertTrue(action["deterministic"])
            self.assertTrue(action["truth_blind"])
            self.assertTrue(action["candidate_keyed_observation"])
            self.assertTrue(required.issubset(action["observation_fields_required"]))
            self.assertTrue(all(predicate.startswith("C.") for predicate in action["predicate_family"]))

    def test_partition_function_and_canonicalization_are_deterministic(self):
        self.assertEqual(self.r2a1.partition_outcome(["c1"], [], True), "QI_ONLY")
        self.assertEqual(self.r2a1.partition_outcome([], ["c2"], True), "QJ_ONLY")
        self.assertEqual(self.r2a1.partition_outcome(["c1"], ["c2"], True), "BOTH")
        self.assertEqual(self.r2a1.partition_outcome([], [], True), "ZERO_HIT_LEGAL")
        self.assertEqual(self.r2a1.partition_outcome([], [], False), "MALFORMED")
        left = {"z": ["b", "a", "a"], "a": {"y": 2, "x": 1}}
        right = {"a": {"x": 1, "y": 2}, "z": ["a", "b"]}
        self.assertEqual(self.r2a1.canonicalize_observation(left), self.r2a1.canonicalize_observation(right))

    def test_future_recovery_predicates_are_unevaluated(self):
        recovery = load_json(RESULT / "actionability_recovery_predicates.json")
        for predicate in recovery["predicates"]:
            self.assertFalse(predicate["evaluated"])
            self.assertIsNone(predicate["count"])

    def test_control_output_cannot_be_primary_partition(self):
        policy = load_json(RESULT / "union_histogram_control_policy.json")
        self.assertTrue(policy["card_level_union_histogram_allowed_as_CONTROL_ONLY"])
        self.assertFalse(policy["card_level_union_histogram_allowed_as_SOLE_OUTCOME_CELL"])
        self.assertEqual(policy["using_control_as_primary_partition"], "PROTOCOL_FAIL")

    def test_costs_are_numeric_frozen_and_not_tokens(self):
        model = load_json(RESULT / "cost_model_v2.json")
        self.assertFalse(model["llm_token_cost_used"])
        self.assertTrue(all(isinstance(row["cost_units"], int) and row["cost_units"] > 0 for row in model["costs"]))
        self.assertFalse(model["post_outcome_retuning_allowed"])

    def test_execution_and_authorization_fences_remain_false(self):
        governance = load_json(GOVERNANCE)
        fences = governance["claim_fences"]
        for key in self.r2a1.FALSE_FENCE_KEYS:
            self.assertIn(key, fences)
            self.assertFalse(fences[key])
        gate = load_json(RESULT / "r2a1_gate_decision.json")
        self.assertEqual(gate["R2A1_GATE"], "PASS_READY_FOR_R2A2_IMPLEMENTATION_CHARTER_COMPLETE")
        self.assertFalse(gate["R2A2_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(gate["R23_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(gate["R30_AUTHORIZED_BY_THIS_RESULT"])


if __name__ == "__main__":
    unittest.main()
