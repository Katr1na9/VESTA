import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E1_EVAL_CHARTER_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class VestaE1EvaluationCharterTests(unittest.TestCase):
    def test_name_and_freeze(self):
        naming = load(OUT / "naming_freeze.json")
        self.assertEqual("VESTA", naming["public_system_name"])
        self.assertEqual("Verifiable Evidence-Scoped Trace Analysis", naming["expanded_name"])
        self.assertFalse(naming["results_observed_before_freeze"])
        self.assertNotIn("detection PIDS", naming["authorized_descriptions"])

    def test_exact_research_question_registry(self):
        matrix = load(OUT / "research_question_matrix.json")
        self.assertEqual([f"RQ{i}" for i in range(1, 7)], [row["rq_id"] for row in matrix["questions"]])
        self.assertEqual(6, len(matrix["questions"]))

    def test_comparison_arms_are_complete(self):
        b9 = load(OUT / "comparison_arms_b9.json")
        b10 = load(OUT / "comparison_arms_b10.json")
        self.assertEqual([f"A{i}" for i in range(6)], [row["arm_id"] for row in b9["arms"]])
        self.assertEqual([f"M{i}" for i in range(4)], [row["arm_id"] for row in b10["arms"]])
        self.assertTrue(next(row for row in b9["arms"] if row["arm_id"] == "A5")["evaluator_only"])
        self.assertFalse(next(row for row in b10["arms"] if row["arm_id"] == "M2")["certificate_eligible"])

    def test_information_access_and_gt_firewall(self):
        access = load(OUT / "information_access_matrix.json")
        firewall = load(OUT / "gt_oracle_firewall.json")
        public = [row for row in access["rows"] if row["execution_surface"] == "PUBLIC_SYSTEM"]
        self.assertTrue(all(not row["ground_truth_access"] for row in public))
        self.assertTrue(all({"seed_score", "frozen_graph", "bc_witness", "alias_registry", "gt"} <= set(row) for row in access["rows"]))
        self.assertEqual("A5", firewall["oracle_arm"])
        self.assertTrue(firewall["physically_separate_evaluator_only_surface"])
        self.assertTrue(firewall["public_run_survives_evaluator_only_deletion"])

    def test_metrics_cost_tuning_and_negative_retention(self):
        metrics = load(OUT / "metric_registry_layered.json")
        self.assertEqual({"scientific_unit", "independence_block", "authority", "resource_cost"}, set(metrics["layers"]))
        metric_ids = {row["metric_id"] for row in metrics["layers"]["scientific_unit"]}
        self.assertTrue({"false_exclusion_count", "candidate_coverage", "correct_abstention_count"} <= metric_ids)
        tuning = load(OUT / "tuning_and_seed_protocol.json")
        self.assertEqual("EQUAL_PER_ARM", tuning["tuning_budget_rule"])
        self.assertTrue(tuning["retain_all_random_seeds"])
        cost = load(OUT / "cost_measurement_protocol.json")
        self.assertIn("wall_clock_seconds", cost["cost_dimensions"])
        self.assertIn("certificate_bytes", cost["cost_dimensions"])
        self.assertIn("issuer_wall_clock_seconds", cost["cost_dimensions"])
        self.assertIn("rebuilt_paths", cost["cost_dimensions"])
        retention = load(OUT / "negative_result_retention_rules.json")
        self.assertTrue(retention["retain_failures"])
        self.assertTrue(retention["retain_abstentions"])

    def test_ablations_and_claim_ceiling(self):
        self.assertEqual(6, len(load(OUT / "ablation_register_b9.json")["ablations"]))
        self.assertEqual(7, len(load(OUT / "ablation_register_b10.json")["ablations"]))
        ceiling = load(OUT / "claim_ceiling_for_evaluation_claims.json")
        self.assertFalse(ceiling["comparative_claims_authorized"])
        self.assertEqual("STILL_FAIL_OPEN", ceiling["holds"]["H1_FULL"])
        self.assertEqual("BLOCKED", ceiling["holds"]["P_CROSS_UP"])
        self.assertEqual("NOT_AUTHORIZED", ceiling["holds"]["C3"])
        skeleton = ceiling["post_accept_draft_skeleton_only"]
        self.assertTrue(all(item.startswith("D") for item in skeleton))
        self.assertFalse(any(item.startswith("C") for item in skeleton))
        self.assertEqual("D1-D5", ceiling["nomenclature"]["design_contribution_ids"])
        self.assertEqual("F1-F5", ceiling["nomenclature"]["finding_ids_reserved_for_e2_outcomes"])

    def test_charter_and_pins(self):
        charter = load(GOV)
        self.assertEqual("VESTA", charter["system_name"])
        self.assertFalse(charter["results_observed_before_freeze"])
        self.assertFalse(charter["formal_comparative_runs_authorized"])
        self.assertEqual("MATCH", load(OUT / "pin_validation.json")["overall"])

    def test_independent_lint_passes(self):
        proc = subprocess.run(
            [sys.executable, str(REPO / "09-experiments/scripts/vesta_e1_charter_lint.py"), "--check"],
            cwd=REPO,
            text=True,
            capture_output=True,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        report = load(OUT / "lint_report.json")
        self.assertEqual("PASS", report["status"])
        self.assertEqual([], report["findings"])


if __name__ == "__main__":
    unittest.main()
