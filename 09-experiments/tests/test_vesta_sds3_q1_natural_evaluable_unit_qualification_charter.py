import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_q1_natural_evaluable_unit_qualification_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_q1_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-q1-natural-evaluable-unit-qualification-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_q1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3Q1QualificationCharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_subject_and_diagnosis_are_frozen_before_feasibility(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["subject_freeze"]["qualification_subject"], "SDS3U2-CTRL-BLOCK-0001")
        self.assertEqual(self.gov["exec_diagnosis_freeze"]["gate"], "PASS_NOT_EVALUABLE_HOLES")
        self.assertEqual(self.gov["exec_diagnosis_freeze"]["natural_effect_status"], "NOT_EVALUABLE_NOT_DISPROVEN")

    def test_direct_and_nested_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 19)
        self.assertEqual(report["nested_pin_count"], 221)

    def test_q_ctrl_schema_is_finite_complete_registration_and_outcome_blind(self):
        q = self.gov["q_ctrl_charter"]
        protocol = q["candidate_generation_protocol"]
        self.assertGreaterEqual(protocol["candidate_capacity"], 2)
        self.assertEqual(protocol["minimum_registered_candidates_for_card_shrink_evaluability"], 2)
        self.assertTrue(protocol["all_generated_candidates_registered"])
        self.assertFalse(protocol["hidden_drop_allowed"])
        self.assertFalse(protocol["post_generation_outcome_filter_allowed"])
        self.assertEqual(q["materialized_candidates"], [])
        self.assertIsNone(q["domain_hash"])

    def test_q_ctrl_forbids_outcome_gt_and_rule_fire_conditioning(self):
        forbidden = set(self.gov["q_ctrl_charter"]["forbidden_generation_inputs"])
        self.assertTrue({"SDS_OUTCOMES", "CHANNEL_APPLICABILITY", "SAT_RESULTS", "CARD_SHRINK", "GROUND_TRUTH", "EVALUATOR_LABELS", "ANTICIPATED_RULE_FIRE"} <= forbidden)

    def test_gamma_ctrl_has_scope_coverage_retention_sensor_and_bc_schemas(self):
        gamma = self.gov["gamma_ctrl_charter"]
        for key in ("declared_observable_schema", "coverage_obligation_schema", "retention_assumption_schema", "sensor_assumption_schema", "bounded_completeness_evidence_schema"):
            self.assertIn(key, gamma)
        self.assertFalse(gamma["frozen_corpus_is_closed_world"])
        self.assertEqual(gamma["c3_absence_credit_before_discharge"], "FORBIDDEN_NO_EFFECT")
        self.assertFalse(gamma["c1_c2_c4_require_c3_discharge"])
        self.assertFalse(gamma["absence_authority_discharged"])

    def test_b_ctrl_keeps_exact_four_semantics_and_no_synthetic_laundering(self):
        b = self.gov["b_ctrl_charter"]
        self.assertEqual(b["channel_priority"], ["C2", "C1", "C4", "C3"])
        self.assertEqual(set(b["per_channel_templates"]), {"C1", "C2", "C3", "C4"})
        self.assertTrue(b["no_fifth_channel"])
        self.assertTrue(b["synthetic_scope_rules_remain_fixture_only"])
        self.assertFalse(b["copy_synthetic_fixture_rule_as_natural_binding_allowed"])
        self.assertEqual(b["materialized_bindings"], [])

    def test_exit_predicates_distinguish_schema_freeze_from_q2_materialization(self):
        by_name = {row["name"]: row for row in self.gov["evaluability_exit_predicates"]}
        self.assertTrue(by_name["NATURAL_CANDIDATE_DOMAIN_SCHEMA_FROZEN"]["current"])
        self.assertTrue(by_name["NATURAL_SCOPE_CONTRACT_DECLARED"]["current"])
        self.assertTrue(by_name["NATURAL_RULE_BINDINGS_SCHEMA_FROZEN"]["current"])
        self.assertFalse(by_name["NATURAL_CANDIDATE_DOMAIN_FROZEN"]["current"])
        self.assertFalse(by_name["NATURAL_RULE_BINDINGS_MATERIALIZED"]["current"])

    def test_identity_fences_and_authorizations_all_remain_false(self):
        subject = self.gov["subject_freeze"]
        self.assertFalse(any(subject[key] for key in ("ctrl_raw_bytes_changed", "block_recut", "recapture", "confirmatory_identity_redefined", "denominator_expanded")))
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_issuer_materializes_charters_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.execute_once(Path(tmp), self.gov)
            q = json.loads((Path(tmp) / "q_ctrl_candidate_domain_charter.json").read_text(encoding="utf-8"))
            gamma = json.loads((Path(tmp) / "gamma_ctrl_scope_contract_charter.json").read_text(encoding="utf-8"))
            b = json.loads((Path(tmp) / "b_ctrl_natural_rule_binding_charter.json").read_text(encoding="utf-8"))
            self.assertEqual(q["materialized_candidates"], [])
            self.assertEqual(gamma["materialized_evidence"], [])
            self.assertEqual(b["materialized_bindings"], [])

    def test_issuer_and_auditor_do_not_import_exec_or_sds_engine(self):
        for path in (SCRIPT, AUDITOR):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
            self.assertFalse(any("vesta_sds3_held_out_natural_confirmatory_execution" in name or "vesta_sds2_support_discrimination_mechanism" in name for name in imports))
        auditor_tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imported = [alias.name for node in ast.walk(auditor_tree) if isinstance(node, ast.Import) for alias in node.names]
        self.assertFalse(any(name.endswith("vesta_sds3_q1_natural_evaluable_unit_qualification_charter") for name in imported))


if __name__ == "__main__":
    unittest.main()
