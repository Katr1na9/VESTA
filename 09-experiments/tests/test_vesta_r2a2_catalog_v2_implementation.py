import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r2a2_catalog_v2_implementation.py"
RESULT = ROOT / "09-experiments/results/VESTA_R2A2_CANDIDATE_PRESERVING_CATALOG_V2_IMPLEMENTATION_v0.1"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r2a2-candidate-preserving-catalog-v2-implementation-v0.1.json"
R2A1 = ROOT / "09-experiments/results/VESTA_R2A1_CANDIDATE_PRESERVING_CATALOG_V2_CHARTER_v0.1"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r2a2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class VestaR2A2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r2a2 = load_module()

    def test_exact_four_frozen_templates(self):
        governance = load(GOVERNANCE)
        frozen = load(R2A1 / "catalog_v2_action_schema.json")
        expected = [row["action_id"] for row in frozen["action_templates"]]
        self.assertEqual(governance["template_ids"], expected)
        self.assertEqual(tuple(expected), self.r2a2.TEMPLATE_IDS)
        self.assertEqual(len(expected), 4)

    def test_primary_cross_template_instance_coverage(self):
        primary = load(RESULT / "primary_pair_set_revalidation.json")
        registry = load_jsonl(RESULT / "action_instance_registry.jsonl")
        self.assertEqual(primary["pair_count"], 39)
        self.assertTrue(primary["set_equality"])
        by_pair = {}
        for row in registry:
            by_pair.setdefault(row["pair_id"], set()).add(row["action_template_id"])
        self.assertEqual(set(by_pair), set(primary["pair_ids"]))
        self.assertTrue(all(value == set(self.r2a2.TEMPLATE_IDS) for value in by_pair.values()))
        self.assertEqual(len(registry), 39 * 4)

    def test_action_instance_ids_are_unique_and_recomputable(self):
        registry = load_jsonl(RESULT / "action_instance_registry.jsonl")
        self.assertEqual(len({row["action_instance_id"] for row in registry}), len(registry))
        for row in registry:
            identity = [
                row["action_template_id"], row["q_scope_hash"], row["predicate_family_hash"],
                row["source_pointer_binding_hash"], row["query_binding_hash"],
            ]
            self.assertEqual(row["action_instance_id"], self.r2a2.object_hash(identity))

    def test_observations_are_sealed_candidate_preserving_and_not_malformed(self):
        observations = load_jsonl(RESULT / "per_instance_observation.jsonl")
        allowed = {"QI_ONLY", "QJ_ONLY", "BOTH", "ZERO_HIT_LEGAL"}
        self.assertEqual(len(observations), 156)
        for row in observations:
            self.assertIn(row["outcome_partition"], allowed)
            self.assertEqual(row["support_class"], row["outcome_partition"])
            self.assertIn("qi", row["hit_claim_ids"])
            self.assertIn("qj", row["hit_claim_ids"])
            self.assertIn("qi", row["subject_object_bindings"])
            self.assertIn("qj", row["subject_object_bindings"])
            payload = {key: value for key, value in row.items() if key != "observation_sha256"}
            self.assertEqual(row["observation_sha256"], self.r2a2.object_hash(self.r2a2.canonicalize_observation(payload)))

    def test_lineage_rows_recompute_from_pinned_public_records(self):
        reports = load_jsonl(RESULT / "per_instance_lineage_report.jsonl")
        self.assertEqual(len(reports), 156)
        self.assertTrue(all(row["status"] == "PASS" and row["all_lineage_hashes_match"] for row in reports))
        self.assertTrue(all(row["lineage_record_count"] > 0 for row in reports))

    def test_costs_match_frozen_r2a1_model(self):
        costs = {row["action_id"]: row["cost_units"] for row in load(R2A1 / "cost_model_v2.json")["costs"]}
        observations = load_jsonl(RESULT / "per_instance_observation.jsonl")
        self.assertTrue(all(row["cost_units"] == costs[row["action_template_id"]] for row in observations))

    def test_secondary_is_untouched(self):
        report = load(RESULT / "secondary_untouched_report.json")
        self.assertEqual(report["pair_count"], 8)
        self.assertTrue(report["set_equality"])
        self.assertEqual(report["observations_emitted"], 0)
        self.assertTrue(report["NO_MERGE"])
        self.assertTrue(report["NO_R2A_SUCCESS_CREDIT"])

    def test_recovery_predicates_remain_unevaluated(self):
        status = load(RESULT / "actionability_recovery_predicates_status.json")
        self.assertTrue(all(not row["evaluated"] and row["count"] is None for row in status["predicates"]))
        self.assertFalse(status["SAT_SETS_RESCORED"])
        self.assertFalse(status["ACTIONABILITY_EVALUATED"])

    def test_control_and_science_fences(self):
        controls = load_jsonl(RESULT / "control_union_histogram_report.jsonl")
        fences = load(RESULT / "parallel_fence_report.json")
        self.assertEqual(controls, [])
        for key in self.r2a2.FALSE_FENCE_KEYS:
            self.assertIn(key, fences)
            self.assertFalse(fences[key])
        gate = load(RESULT / "r2a2_gate_decision.json")
        self.assertEqual(gate["R2A2_GATE"], "PASS_READY_FOR_R23_SAT_SHRINKAGE_CHARTER")
        self.assertFalse(gate["R23_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(gate["R30_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(gate["R13_AUTHORIZED_BY_THIS_RESULT"])

    def test_independent_verifier_and_replay(self):
        verifier = load(RESULT / "independent_verifier_report.json")
        replay = load(RESULT / "replay_report.json")
        self.assertFalse(verifier["issuer_module_imported"])
        self.assertEqual(verifier["status"], "PASS")
        self.assertEqual(replay["status"], "MATCH")


if __name__ == "__main__":
    unittest.main()
