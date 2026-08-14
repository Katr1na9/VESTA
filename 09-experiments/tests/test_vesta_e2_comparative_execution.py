import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-e2-run-registration-v0.1.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class VestaE2ComparativeExecutionTests(unittest.TestCase):
    def test_g0_manifest_and_registration(self):
        manifest = load(OUT / "run_manifest.json")
        registration = load(GOV)
        self.assertEqual("MATCH", manifest["entry_pin_status"])
        self.assertFalse(manifest["RESULT_FIELDS_PRESENT_BEFORE_RUN"])
        self.assertFalse(manifest["GT_MOUNTED_TO_ANALYZERS"])
        self.assertFalse(registration["result_fields_present_before_run"])
        self.assertEqual([f"B9-U{i:02d}" for i in range(1, 9)], manifest["b9_units"])
        self.assertEqual(1, manifest["independence_block_count"])

    def test_gates_are_strictly_ordered(self):
        gate = load(OUT / "gate_report.json")
        self.assertEqual([f"E2-G{i}" for i in range(6)], [x["gate_id"] for x in gate["gates"]])
        self.assertTrue(all(x["status"] == "PASS" for x in gate["gates"]))
        self.assertTrue(all(gate["gates"][i]["ordinal"] < gate["gates"][i + 1]["ordinal"] for i in range(5)))

    def test_all_b9_arms_and_units_retained(self):
        for arm in [f"A{i}" for i in range(5)]:
            result = load(OUT / f"b9_arm_results/{arm}.json")
            self.assertEqual(8, len(result["units"]))
            self.assertEqual([f"B9-U{i:02d}" for i in range(1, 9)], [x["unit_id"] for x in result["units"]])
        retention = load(OUT / "negative_retention_report.json")
        self.assertFalse(retention["simple_arms_dropped"])
        self.assertEqual([], retention["dropped_units"])

    def test_a2_a4_path_equality_is_honest(self):
        comparison = load(OUT / "a2_a4_path_comparison.json")
        self.assertEqual("EQUAL", comparison["status"])
        self.assertTrue(comparison["NO_PATH_DISCOVERY_ADVANTAGE"])
        self.assertFalse(comparison["path_discovery_advantage_claimed"])

    def test_b9_authority_and_cost_columns(self):
        a3 = load(OUT / "b9_arm_results/A3.json")
        a4 = load(OUT / "b9_arm_results/A4.json")
        self.assertTrue(all(x["exclusion_authority"] == "HEURISTIC_ONLY" for x in a3["units"]))
        self.assertTrue(all(x["exclusion_authority"] == "CERTIFICATE_ELIGIBLE_PARTIAL" for x in a4["units"]))
        for arm in [f"A{i}" for i in range(5)]:
            for unit in load(OUT / f"b9_arm_results/{arm}.json")["units"]:
                self.assertEqual({"query_cost", "certification_overhead", "verification_overhead", "total_e2e_cost"}, set(unit["cost_breakdown"]))

    def test_all_b10_arms_and_fail_closed_counts(self):
        for arm in [f"M{i}" for i in range(4)]:
            self.assertEqual(3498, load(OUT / f"b10_arm_results/{arm}.json")["alias_object_universe"])
        m2 = load(OUT / "b10_arm_results/M2.json")
        m3 = load(OUT / "b10_arm_results/M3.json")
        self.assertEqual(0, m2["accepted_certificate_grade_alias"])
        self.assertEqual(2, m3["accepted_certificate_grade_alias"])
        self.assertEqual(3214, m3["AMBIGUOUS"])
        self.assertEqual(282, m3["ONE_TO_MANY"])

    def test_all_registered_ablations_executed(self):
        b9 = load(OUT / "ablations_b9/summary.json")
        b10 = load(OUT / "ablations_b10/summary.json")
        self.assertEqual(6, len(b9["ablations"]))
        self.assertEqual(7, len(b10["ablations"]))
        comp = next(x for x in b9["ablations"] if x["ablation_id"] == "B9-ABL-COMP")
        self.assertEqual("AUTHORITY_COLLAPSED", comp["effect"])
        self.assertFalse(load(OUT / "negative_retention_report.json")["ablations_skipped"])

    def test_gt_firewall_and_truth_inconclusive(self):
        seal = load(OUT / "analyzer_seal.json")
        evaluator = load(OUT / "a5_evaluator_only/evaluation.json")
        self.assertFalse(seal["ANALYZER_GT_READ"])
        self.assertTrue(evaluator["EVALUATOR_GT_READ"])
        self.assertFalse(evaluator["EVALUATOR_WRITEBACK"])
        self.assertEqual("TRUTH_INCONCLUSIVE", evaluator["false_exclusion_adjudication"])
        self.assertTrue(evaluator["public_run_survives_evaluator_only_deletion"])

    def test_machine_adjudication_and_holds(self):
        rq = load(OUT / "rq_status.json")
        allowed = {"SUPPORTED", "PARTIALLY_SUPPORTED", "NOT_SUPPORTED", "NOT_EVALUABLE"}
        self.assertEqual([f"RQ{i}" for i in range(1, 7)], [x["rq_id"] for x in rq["research_questions"]])
        self.assertTrue(all(x["status"] in allowed for x in rq["research_questions"]))
        claims = load(OUT / "claim_adjudication.json")
        self.assertFalse(claims["SUPERIORITY_AUTHORIZED"])
        self.assertEqual("STILL_FAIL_OPEN", claims["holds"]["H1_FULL"])
        self.assertEqual("BLOCKED", claims["holds"]["P_CROSS_UP"])
        self.assertEqual("UNKNOWN", claims["holds"]["GLOBAL_P_ALT_UNSAT"])
        self.assertEqual("NOT_AUTHORIZED", claims["holds"]["C3"])

    def test_independent_lint_and_replay(self):
        proc = subprocess.run([sys.executable, str(REPO / "09-experiments/scripts/vesta_e2_independent_lint.py"), "--check"], cwd=REPO, text=True, capture_output=True)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertEqual("PASS", load(OUT / "lint_report.json")["status"])
        replay = load(OUT / "replay_report.json")
        self.assertEqual("MATCH", replay["analyzer_outputs"])
        self.assertEqual("MATCH", replay["adjudication_recompute"])


if __name__ == "__main__":
    unittest.main()
