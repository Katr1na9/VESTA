import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_q2_natural_evaluable_unit_materialization.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_q2_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-q2-natural-evaluable-unit-materialization-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_q2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3Q2NaturalMaterializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.events, cls.identity = cls.m.load_and_validate_ctrl(cls.gov)

    def test_governance_was_frozen_before_observation(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["q_ctrl_materialization_protocol"]["protocol_id"], "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1")
        self.assertEqual(self.gov["q_ctrl_materialization_protocol"]["version"], "1.0.0")

    def test_q1_and_nested_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 7)
        self.assertEqual(report["nested_pin_count"], 240)

    def test_ctrl_identity_and_public_rows_are_immutable(self):
        self.assertTrue(self.identity["integrity_pass"])
        self.assertEqual(self.identity["actual_raw_sha256"], self.gov["ctrl_identity"]["raw_sha256"])
        self.assertEqual(len(self.events), 11)
        self.assertEqual([row["event_ordinal"] for row in self.events], list(range(1, 12)))
        self.assertTrue(all(row["contains_ground_truth"] is False for row in self.events))

    def test_candidate_generation_is_complete_deterministic_and_finite(self):
        first = self.m.materialize_candidate_domain(self.gov, self.events)
        second = self.m.materialize_candidate_domain(self.gov, list(reversed(self.events)))
        self.assertEqual(first, second)
        domain, generation, obligations = first
        self.assertGreaterEqual(domain["n_materialized_candidates"], 2)
        self.assertLessEqual(domain["n_materialized_candidates"], 64)
        self.assertEqual(generation["hidden_drops"], 0)
        self.assertEqual(generation["n_generated_before_dedup"], 11)
        self.assertEqual(generation["n_registered"], domain["n_materialized_candidates"])
        self.assertTrue(domain["domain_hash"])
        self.assertEqual(len(obligations), domain["n_materialized_candidates"])

    def test_candidate_records_have_no_outcome_scores(self):
        domain, _, _ = self.m.materialize_candidate_domain(self.gov, self.events)
        forbidden = {"sat", "unsat", "unknown", "card_shrink", "channel_applicability", "rule_fired"}
        for candidate in domain["candidates"]:
            self.assertFalse(forbidden & {key.lower() for key in candidate})
            self.assertEqual(candidate["candidate_generation_protocol_id"], "VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1")
            self.assertEqual(candidate["candidate_generation_protocol_version"], "1.0.0")

    def test_scope_contract_is_explicit_and_c3_fail_closed(self):
        artifacts = self.m.materialize_scope_contract(self.gov, self.events)
        scope = artifacts["natural_scope_contract.json"]
        for key in ("coverage_status", "retention_status", "sensor_identity_status", "bounded_completeness_status", "absence_authority_status"):
            self.assertIn(scope[key], {"PASS", "FAIL", "NOT_AVAILABLE"})
        self.assertFalse(scope["absence_authority_discharged"])
        self.assertFalse(scope["frozen_corpus_is_closed_world"])
        self.assertEqual(scope["c3_absence_credit"], "FORBIDDEN_NO_EFFECT")
        self.assertEqual(artifacts["bounded_completeness_evidence.json"]["bounded_completeness_status"], "NOT_AVAILABLE")

    def test_exact_four_schema_bindings_are_unfired_and_uninspected(self):
        domain, _, obligations = self.m.materialize_candidate_domain(self.gov, self.events)
        scope = self.m.materialize_scope_contract(self.gov, self.events)
        bindings = self.m.materialize_bindings(self.gov, domain, obligations, scope)["bindings"]
        self.assertEqual([row["channel_id"] for row in bindings], ["C2", "C1", "C4", "C3"])
        self.assertEqual(len(bindings), 4)
        for row in bindings:
            self.assertTrue(row["SCHEMA_BINDING_VALID"])
            self.assertTrue(row["CHANNEL_APPLICABILITY_NOT_INSPECTED"])
            self.assertTrue(row["RULE_NOT_FIRED"])
            self.assertEqual(row["rule_schema_version"], "SDS2-SEMANTICS-1.0.0-UNCHANGED")
            self.assertTrue(row["binding_hash"])

    def test_execute_once_emits_materialization_without_effect_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = self.m.execute_once(Path(tmp), self.gov)
            gate = outputs["sds3_q2_gate_decision.json"]
            self.assertEqual(gate["SDS3_Q2_GATE"], "PASS_READY_FOR_QUALIFICATION_REVIEW")
            self.assertFalse(gate["SDS_ENGINE_RUN"])
            self.assertFalse(gate["CHANNEL_APPLICABILITY_INSPECTED"])
            self.assertFalse(gate["SAT_SETS_RESCORED"])
            self.assertFalse(gate["CARD_SHRINK_SCORED"])
            self.assertFalse(gate["REEXEC_AUTHORIZED_BY_THIS_RESULT"])
            self.assertEqual(gate["NATURAL_EXCLUSION_EVENTS"], 0)

    def test_issuer_and_auditor_do_not_import_frozen_engines(self):
        for path in (SCRIPT, AUDITOR):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module)
            self.assertFalse(any("vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_held_out_natural_confirmatory_execution" in name for name in imports))

    def test_all_authorization_and_mutation_bits_remain_false(self):
        self.assertFalse(any(self.gov["authorization_ceiling"].values()))
        self.assertFalse(any(self.gov["mutation_freeze"].values()))


if __name__ == "__main__":
    unittest.main()
