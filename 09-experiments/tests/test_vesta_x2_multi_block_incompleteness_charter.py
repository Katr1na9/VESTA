import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_x2_multi_block_incompleteness_charter.py"


def module():
    spec = importlib.util.spec_from_file_location("vesta_x2_charter", SCRIPT)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class X2CharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x2 = module()
        cls.docs = cls.x2.charter_documents(ROOT)

    def test_pins_and_x1_gate_are_fail_closed(self):
        report = self.x2.validate_pins(ROOT)
        self.assertEqual("MATCH", report["overall"])
        self.assertEqual("PASS_CENSUS_READY_FOR_X2", report["x1_gate"])
        self.assertTrue(report["mask_registry_file_matches_freeze_receipt"])
        self.assertTrue(report["mask_operator_list_hash_matches_internal"])

    def test_strata_inherit_x1_without_pooling(self):
        strata = self.docs["stratum_register.json"]
        self.assertEqual(8, len(strata["PRIMARY_STRATUM"]))
        self.assertEqual(4, len(strata["SECONDARY_STRATUM"]))
        self.assertEqual("REJECT_PHASE1_ALIAS", strata["EXCLUDED"][0]["classification"])
        self.assertFalse(strata["cross_stratum_pooling_for_directional_claims"])
        self.assertEqual("block", strata["primary_reporting_unit"])

    def test_mask_scope_has_one_nd_validated_primary_operator(self):
        masks = self.docs["masking_scope_register.json"]
        self.assertEqual("M_CRITICAL_EDGE_SYSTEMATIC_DROP", masks["PRIMARY_OPERATOR"])
        self.assertFalse(masks["ALL_SEVEN_MASKS_ND_VALIDATED"])
        self.assertEqual(6, len(masks["REGISTERED_OPTIONAL_SENSITIVITY_ONLY"]))
        self.assertEqual("M_RANDOM_EDGE_SUBSAMPLE", masks["APPENDIX_ONLY"]["operator_id"])

    def test_unsat_policy_is_deferred_fail_closed(self):
        policy = self.docs["unsat_policy_register.json"]
        self.assertEqual("S-UNSAT-A", policy["unsat_policy"])
        self.assertEqual("NOT_EVALUABLE_NEVER_ZERO", policy["missing_denominator"])
        self.assertEqual("EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY", policy["truth_ceiling"])
        self.assertFalse(policy["phase1_labels_reused_as_universal_truth"])

    def test_arm_authority_and_decision_interpreter_are_shared(self):
        arms = self.docs["arm_and_access_matrix.json"]
        by_id = {row["arm_id"]: row for row in arms["arms"]}
        self.assertFalse(by_id["A3"]["may_issue_authorized_exclusion"])
        self.assertEqual("BC_VERIFY_ON_E_REQUIRED", by_id["A4"]["authorized_exclusion_condition"])
        rules = self.docs["decision_rule_table.json"]
        self.assertTrue(rules["A3_A4_share_candidate_set"])
        self.assertTrue(rules["A3_A4_share_action_interpreter"])

    def test_metrics_freeze_block_denominators_and_numeric_triviality_bound(self):
        metrics = self.docs["metric_registry.json"]
        self.assertEqual("block", metrics["primary_reporting_unit"])
        self.assertEqual("NOT_EVALUABLE_NEVER_ZERO", metrics["missing_denominator"])
        gate = metrics["triviality_gate"]
        self.assertEqual(0.25, gate["retention_inflation_workload_bound"])
        self.assertEqual("PRIMARY_STRATUM_ONLY", gate["bound_scope"])
        self.assertTrue(gate["threshold_frozen_before_results"])

    def test_xtrq_and_claim_rules_are_conservative(self):
        xtrq = self.docs["xtrq_matrix.json"]
        self.assertEqual([f"XTRQ{i}" for i in range(1, 7)], [row["xtrq_id"] for row in xtrq["xtrqs"]])
        claims = self.docs["claim_adjudication_rules.json"]
        self.assertEqual(3, claims["SAFER_DECISION_SEMANTICS"]["PRIMARY_BLOCKS_EVALUABLE_MIN"])
        self.assertFalse(claims["SUPERIORITY_AUTHORIZED"])
        self.assertEqual("NOT_SUPPORTED", claims["PHASE1_E4_TRQ3"])

    def test_firewall_and_zero_outcome_surface(self):
        firewall = self.docs["evaluator_join_firewall.json"]
        self.assertTrue(firewall["public_analyzer_seal_required"])
        self.assertFalse(firewall["evaluator_writeback"])
        self.assertFalse(firewall["public_reexecution_after_join"])
        lint = self.x2.lint_charter(self.docs)
        self.assertEqual("PASS", lint["status"])
        self.assertEqual(0, lint["outcome_field_count"])

    def test_no_execution_api_exists(self):
        self.assertFalse(hasattr(self.x2, "run_comparative_arms"))
        self.assertFalse(hasattr(self.x2, "run_decision_consequence"))


if __name__ == "__main__":
    unittest.main()
