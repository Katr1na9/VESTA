import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_ri1_natural_rule_instance_materialization_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_ri1_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri1-natural-rule-instance-materialization-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_ri1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3RI1CharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_freeze_precedes_observation_and_all_pins_match(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 11)

    def test_reexec_narrow_negative_is_immutable(self):
        freeze = self.gov["reexec_narrow_negative_freeze"]
        self.assertEqual(freeze["success_criterion"], "SUCCESS-A")
        self.assertEqual(freeze["gate"], "PASS_NO_CARD_SHRINK")
        self.assertEqual(freeze["primary_scenario"], "A")
        self.assertEqual(freeze["sat_before"], 11)
        self.assertEqual(freeze["sat_after"], 11)
        self.assertFalse(freeze["card_shrink"])

    def test_instance_schema_has_required_fields_and_no_c3(self):
        schema = self.gov["instance_schema"]
        required = set(schema["required"])
        self.assertTrue({"instance_id", "channel_id", "natural_scope_id", "binding_hash",
                         "candidate_obligation_refs", "observation_vocabulary_binding",
                         "authority_source_schema", "determinism_key", "instance_hash",
                         "MATERIALIZED", "APPLICABILITY_NOT_INSPECTED", "RULE_NOT_FIRED"} <= required)
        self.assertEqual(schema["properties"]["channel_id"]["enum"], ["C2", "C1", "C4"])
        self.assertNotIn("C3", schema["properties"]["channel_id"]["enum"])

    def test_enumeration_is_total_deterministic_and_outcome_blind(self):
        charter = self.gov["i_ctrl_charter"]
        self.assertEqual(charter["enumeration_principle"],
                         "ALL_LEGAL_COMBINATIONS_OF_FROZEN_DOMAIN_X_SEMANTIC_SCHEMA_X_BINDING_VOCABULARY")
        self.assertTrue(charter["complete_registration"])
        self.assertFalse(charter["hidden_drop_allowed"])
        self.assertFalse(charter["outcome_filter_allowed"])
        self.assertGreater(len(charter["total_order_key"]), 0)

    def test_forbidden_inputs_cover_all_outcomes_and_ground_truth(self):
        forbidden = set(self.gov["outcome_blind_rules"]["forbidden_inputs"])
        self.assertTrue({"CHANNEL_APPLICABILITY", "RULE_FIRING_RESULT", "SAT_BEFORE", "SAT_AFTER",
                         "CARD_SHRINK", "EVALUATOR", "GROUND_TRUTH", "WOULD_THIS_SHRINK_ORACLE"} <= forbidden)

    def test_zero_instance_is_honest_and_positive_count_is_not_required(self):
        rules = self.gov["zero_instance_rules"]
        self.assertTrue(rules["zero_instance_is_valid_outcome"])
        self.assertFalse(rules["n_rule_instances_gt_zero_required"])
        self.assertFalse(rules["n_channel_applicable_gt_zero_required"])
        self.assertFalse(rules["future_card_shrink_gt_zero_required"])

    def test_historical_ctrl_cannot_be_post_ri_confirmatory_denominator(self):
        policy = self.gov["historical_denominator_policy"]
        self.assertEqual(policy["historical_unit"], "SDS3U2-CTRL-BLOCK-0001")
        self.assertEqual(policy["status"], "CONFIRMATORY_NEGATIVE_FOR_PRE_RI_STACK")
        self.assertFalse(policy["post_ri_confirmatory_denominator_allowed"])

    def test_future_capture_checklist_is_frozen(self):
        checklist = set(self.gov["future_capture_pre_freeze_checklist"]["required_before_capture"])
        self.assertTrue({"capture_protocol", "candidate_generation_protocol", "candidate_domain_boundary",
                         "natural_schema_bindings", "i_ctrl_rule_instance_enumeration_protocol",
                         "sensor_coverage_retention_schema", "block_partition_protocol",
                         "primary_endpoint_CARD_SHRINK"} <= checklist)

    def test_all_execution_materialization_and_authorization_bits_are_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_issuer_emits_empty_instances_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.execute_once(Path(tmp), self.gov)
            charter = json.loads((Path(tmp) / "i_ctrl_rule_instance_enumeration_charter.json").read_text(encoding="utf-8"))
            self.assertEqual(charter["instances"], [])
            self.assertEqual(charter["materialized_instance_count"], 0)
            self.assertFalse(charter["RULE_INSTANCES_MATERIALIZED"])

    def test_issuer_and_auditor_do_not_import_sds_or_reexec(self):
        for path in (SCRIPT, AUDITOR):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module)
            self.assertFalse(any("vesta_sds2_support_discrimination_mechanism" in name or
                                 "vesta_sds3_held_out_natural_confirmatory_reexecution" in name
                                 for name in imports))

    def test_exit_predicates_separate_schema_freeze_from_materialization(self):
        exits = self.gov["exit_predicates"]
        self.assertTrue(exits["I_CTRL_SCHEMA_FROZEN"])
        self.assertFalse(exits["I_CTRL_INSTANCES_MATERIALIZED"])
        self.assertFalse(exits["RI2_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(exits["NATURAL_EFFECT_CLAIM_AUTHORIZED"])


if __name__ == "__main__":
    unittest.main()
