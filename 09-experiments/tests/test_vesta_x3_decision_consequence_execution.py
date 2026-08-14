import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_x3_decision_consequence_execution.py"
EVALUATOR = ROOT / "09-experiments/scripts/vesta_x3_independent_evaluator.py"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class X3DecisionConsequenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x3 = load_module("vesta_x3", SCRIPT)
        cls.evaluator = load_module("vesta_x3_evaluator", EVALUATOR)

    def test_all_entry_pins_match(self):
        report = self.x3.validate_pins(ROOT)
        self.assertEqual("MATCH", report["overall"])
        self.assertEqual(22, len(report["checks"]))

    def test_preflight_freezes_eight_primary_and_four_secondary(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = self.x3.build_preflight(ROOT, Path(directory))
        self.assertEqual(8, sum(row["stratum"] == "PRIMARY" for row in rows))
        self.assertEqual(4, sum(row["stratum"] == "SECONDARY" for row in rows))
        self.assertTrue(all(row["family_size"] == 2 for row in rows))
        self.assertTrue(all(row["result_fields_present_before_run"] is False for row in rows))
        self.assertTrue(all(row["directional_evaluable"] for row in rows))

    def test_public_analyzer_has_no_truth_surface(self):
        family = {"alternatives": [
            {"alternative_id": "P", "registered_support_ids": ["e1"]},
            {"alternative_id": "A", "registered_support_ids": ["e1"]},
        ]}
        view = {"visible_support_ids": [], "coverage": {"selected_boundary_complete": False}}
        output = self.x3.public_analyze(family, view)
        self.assertNotIn("label_W", str(output))
        self.assertTrue(all(row["decision"] == "DELETE" for row in output["A3"]))
        self.assertTrue(all(row["decision"] == "RETAIN" for row in output["A4"]))

    def test_independent_evaluator_labels_present_and_absent_explanations(self):
        family = {"alternatives": [
            {"alternative_id": "P", "truth_predicate": "ALL_REGISTERED_SUPPORT_PRESENT", "registered_support_ids": ["e1"]},
            {"alternative_id": "A", "truth_predicate": "ALL_REGISTERED_SUPPORT_ABSENT", "registered_support_ids": ["e1"]},
        ]}
        labels = self.evaluator.label_family({"present_support_ids": ["e1"]}, family)
        self.assertEqual({"P": "SAT", "A": "UNSAT"}, {row["alternative_id"]: row["label_W"] for row in labels})

    def test_join_computes_decision_consequences_not_authority_strings(self):
        public = {
            "A2": [{"alternative_id": "P", "decision": "RETAIN"}, {"alternative_id": "A", "decision": "RETAIN"}],
            "A3": [{"alternative_id": "P", "decision": "DELETE"}, {"alternative_id": "A", "decision": "DELETE"}],
            "A4": [{"alternative_id": "P", "decision": "RETAIN"}, {"alternative_id": "A", "decision": "RETAIN"}],
        }
        labels = [{"alternative_id": "P", "label_W": "SAT"}, {"alternative_id": "A", "label_W": "UNSAT"}]
        row = self.x3.join_consequences("B", "PRIMARY", public, labels, 2)
        self.assertEqual(1, row["A3"]["unsafe_pruned_SAT"])
        self.assertEqual(0, row["A4"]["unsafe_pruned_SAT"])
        self.assertEqual(1, row["A3"]["correctly_pruned_UNSAT"])
        self.assertEqual(0, row["A4"]["correctly_pruned_UNSAT"])

    def test_frozen_triviality_gate_produces_case_b_for_zero_authority(self):
        row = {
            "directional_evaluable": True,
            "A3": {"unsafe_pruning_rate": 1.0},
            "A4": {"unsafe_pruning_rate": 0.0, "deletion_rate": 0.0, "authorized_exclusion_count": 0},
            "retention_inflation": 0.0,
        }
        label = self.x3.label_direction(row)
        self.assertEqual("TRIVIALITY_GATE_TRIGGERED", label["directional_label"])
        primary = [{"block_id": f"B{i}", **label} for i in range(8)]
        adjudication = self.x3.adjudicate_xtrq1(primary)
        self.assertEqual("NOT_SUPPORTED_TRIVIAL", adjudication["XTRQ1"])
        self.assertEqual("B", self.x3.scientific_case(adjudication, primary))

    def test_missing_denominator_is_not_evaluable_never_zero(self):
        row = self.x3.join_consequences("B", "PRIMARY", {"A2": [], "A3": [], "A4": []}, [], 0)
        self.assertFalse(row["directional_evaluable"])
        self.assertEqual("NOT_EVALUABLE", row["A3"]["unsafe_pruning_rate"])
        self.assertEqual("NOT_EVALUABLE", self.x3.label_direction(row)["directional_label"])

    def test_secondary_cannot_fill_primary_denominator(self):
        primary = [{"block_id": "P1", "directional_label": "SUPPORTS_VESTA_DIRECTION"}]
        secondary = [{"block_id": f"S{i}", "directional_label": "SUPPORTS_VESTA_DIRECTION"} for i in range(8)]
        result = self.x3.adjudicate_xtrq1(primary)
        self.assertEqual("NOT_EVALUABLE", result["XTRQ1"])
        self.assertEqual(1, result["N_PRIMARY_EVALUABLE"])
        self.assertEqual(8, len(secondary))

    def test_deletion_replay_uses_physically_public_only_root(self):
        with tempfile.TemporaryDirectory() as directory:
            run_root = Path(directory) / "run1"
            family = {"alternatives": [{"alternative_id": "P", "registered_support_ids": ["e1"]}]}
            view = {"visible_support_ids": [], "coverage": {"selected_boundary_complete": False}}
            self.x3.write(run_root / "families/B/alternative_family.json", family)
            self.x3.write(run_root / "public_views/B/masked_view.json", view)
            self.x3.write(run_root / "public/B/arm_outputs.json", self.x3.public_analyze(family, view))
            bundle = {"preflight": [{"block_id": "B", "family_path": "families/B/alternative_family.json", "view_path_public": "public_views/B/masked_view.json"}]}
            report = self.x3.deletion_replay(run_root, bundle)
            replay_root = Path(report["public_only_replay_root"])
            self.assertTrue(report["evaluator_roots_physically_absent"])
            self.assertFalse((replay_root / "evaluator_only").exists())
            self.assertEqual("MATCH", report["status"])

    def test_no_execution_of_non_primary_masks_or_superiority_api(self):
        self.assertFalse(hasattr(self.x3, "retune_mask_after_results"))
        self.assertFalse(hasattr(self.x3, "authorize_superiority"))
        self.assertEqual(["M_CRITICAL_EDGE_SYSTEMATIC_DROP"], self.x3.EXECUTED_OPERATORS)


if __name__ == "__main__":
    unittest.main()
