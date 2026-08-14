import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_held_out_natural_confirmatory_execution.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_exec_independent_verifier.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-natural-confirmatory-execution-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_exec", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3NaturalConfirmatoryExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_frozen_before_results_and_single_denominator(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["denominator_freeze"]["unit_ids"], ["SDS3U2-CTRL-BLOCK-0001"])
        self.assertEqual(self.gov["denominator_freeze"]["n_confirmatory_units"], 1)
        self.assertFalse(self.gov["denominator_freeze"]["denominator_expansion_allowed"])

    def test_direct_and_nested_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 18)
        self.assertEqual(report["nested_pin_count"], 203)

    def test_denominator_raw_identity_and_domain_are_unchanged(self):
        denominator = self.m.load_denominator(self.gov)
        self.assertTrue(denominator["integrity_pass"])
        self.assertEqual(denominator["raw_corpus_hash"], "ac761a0022a4d62fb0bf164171a74418bccb2161fe9ff527ff4ba0bc45acff63")
        self.assertEqual((denominator["byte_count"], denominator["event_count"]), (2406, 11))
        self.assertEqual(denominator["candidate_generation_protocol"], "NONE_IN_U2")

    def test_scope_contract_is_not_discharged_and_not_closed_world(self):
        report = self.m.adjudicate_scope_contract(self.gov)
        self.assertFalse(report["SCOPE_CONTRACT_ABSENCE_DISCHARGED"])
        self.assertFalse(report["frozen_corpus_is_closed_world"])
        self.assertFalse(report["zero_hit_is_exclusion"])

    def test_all_four_channels_are_adjudicated_with_allowed_labels(self):
        rows = self.m.adjudicate_channels(self.gov, self.m.load_denominator(self.gov), self.m.adjudicate_scope_contract(self.gov))
        self.assertEqual([row["channel"] for row in rows], ["C2", "C1", "C4", "C3"])
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["applicability"] in self.gov["allowed_applicability_labels"] for row in rows))
        self.assertTrue(all(row["applicability"] == "NOT_EVALUABLE" for row in rows))

    def test_c3_zero_hit_is_fail_closed_without_bc(self):
        rows = self.m.adjudicate_channels(self.gov, self.m.load_denominator(self.gov), self.m.adjudicate_scope_contract(self.gov))
        c3 = next(row for row in rows if row["channel"] == "C3")
        self.assertFalse(c3["exclusion_credit"])
        self.assertFalse(c3["zero_hit_counted_as_exclusion"])
        self.assertIn("UNDISCHARGED_SCOPE_CONTRACT", c3["reason_code"])

    def test_fixture_events_never_receive_natural_credit(self):
        artifacts = self.m.build_artifacts(self.gov, self.m.validate_pins(self.gov), reproducibility_verified=False)
        self.assertEqual(artifacts["per_exclusion_audit_chain.jsonl"], [])
        self.assertEqual(artifacts["verified_natural_exclusion_events.jsonl"], [])
        self.assertTrue(artifacts["fixture_noncredit_report.json"]["pass"])
        self.assertEqual(artifacts["fixture_noncredit_report.json"]["fixture_events_counted_as_natural"], 0)

    def test_sat_card_shrink_is_honestly_not_evaluable(self):
        artifacts = self.m.build_artifacts(self.gov, self.m.validate_pins(self.gov), reproducibility_verified=False)
        sat = artifacts["sat_before_after_report.json"]
        card = artifacts["card_shrink_adjudication.json"]
        self.assertEqual((sat["SAT_BEFORE"], sat["SAT_AFTER"]), (0, 0))
        self.assertEqual(sat["status"], "NOT_EVALUABLE_NO_FROZEN_NATURAL_CANDIDATE_DOMAIN")
        self.assertFalse(card["CARD_SHRINK"])
        self.assertFalse(card["primary_success"])

    def test_l4_l5_and_scenario_are_fail_closed(self):
        artifacts = self.m.build_artifacts(self.gov, self.m.validate_pins(self.gov), reproducibility_verified=False)
        self.assertFalse(artifacts["unique_candidate_adjudication.json"]["UNIQUE_CANDIDATE"])
        self.assertFalse(artifacts["certified_stop_eligibility.json"]["CERTIFIED_STOP_ELIGIBLE"])
        self.assertEqual(artifacts["scenario_taxonomy_adjudication.json"]["PRIMARY_SCENARIO"], "A")

    def test_authorizations_and_claim_ceiling_remain_closed(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertEqual(self.gov["claim_ceiling"], "ONE_CONTROLLED_NATURALISTIC_HELD_OUT_UNIT_EXISTENCE_OR_FEASIBILITY_ONLY")

    def test_executor_and_independent_verifier_do_not_mutate_frozen_sds2(self):
        for path in (SCRIPT, VERIFIER):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            writes = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"unlink", "rename", "replace"}]
            self.assertEqual(writes, [])
        verifier_tree = ast.parse(VERIFIER.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(verifier_tree):
            if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_held_out_natural_confirmatory_execution") for name in imports))


if __name__ == "__main__":
    unittest.main()
