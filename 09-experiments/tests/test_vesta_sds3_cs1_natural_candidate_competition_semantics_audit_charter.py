import ast
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-cs1-natural-candidate-competition-semantics-audit-charter-v0.1.json"
ISSUER = ROOT / "09-experiments/scripts/vesta_sds3_cs1_natural_candidate_competition_semantics_audit_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_cs1_independent_auditor.py"


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class TestVestaSds3Cs1Charter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.issuer = module(ISSUER, "vesta_cs1_issuer")

    def run_once(self):
        temp = tempfile.TemporaryDirectory()
        out = Path(temp.name) / "out"
        result = self.issuer.run_once(out, self.gov)
        self.addCleanup(temp.cleanup)
        return out, result

    def test_governance_is_result_blind_and_non_authorizing(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["cs2_audit_outcomes_observed_before_freeze"])
        self.assertFalse(self.gov["authorization"]["CS2_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(self.gov["authorization"]["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"])

    def test_entry_pins_match(self):
        report = self.issuer.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 12)

    def test_competition_vocabulary_distinguishes_three_domain_types(self):
        out, _ = self.run_once()
        value = json.loads((out / "competition_semantics_vocabulary.json").read_text())
        self.assertEqual(set(value["domain_types"]), {"COMPETITIVE_ALTERNATIVE_CANDIDATES", "CO_TENABLE_COMPONENT_CANDIDATES", "MIXED_DOMAIN"})
        self.assertIn("at_most_one_under_full_natural_authority", value["definitions"]["COMPETITIVE_ALTERNATIVE_CANDIDATES"])

    def test_slot_kinds_are_exactly_four_without_silent_extension(self):
        out, _ = self.run_once()
        value = json.loads((out / "explanatory_slot_and_rivalry_predicates.json").read_text())
        self.assertEqual(value["explanatory_slot_kinds"], ["UNIQUE_OBJECT_SLOT", "UNIQUE_ROLE_SLOT", "UNIQUE_TEMPORAL_SLOT", "UNIQUE_CAUSAL_SLOT"])
        self.assertTrue(value["new_slot_kind_requires_schema_version_bump"])

    def test_protocol_is_outcome_blind_and_empty(self):
        out, _ = self.run_once()
        value = json.loads((out / "competition_set_construction_protocol.json").read_text())
        self.assertTrue(value["outcome_blind"])
        self.assertEqual(value["competition_sets"], [])
        self.assertEqual(value["independent_candidates"], [])
        self.assertEqual(value["unclassified_pending_cs2"], [])
        self.assertTrue(value["empty_competition_set_is_valid"])
        self.assertFalse(value["hidden_drop_allowed"])

    def test_non_implications_are_explicit(self):
        out, _ = self.run_once()
        value = json.loads((out / "competition_semantics_vocabulary.json").read_text())
        self.assertEqual(set(value["non_implications"]), {"SAME_PREDICATE_VOCABULARY_DOES_NOT_IMPLY_COMPETITION", "SHARED_SOURCE_POINTER_DOES_NOT_IMPLY_COMPETITION", "DISTINCT_CANDIDATE_ID_DOES_NOT_IMPLY_COMPETITION", "OBLIGATION_EXISTENCE_DOES_NOT_IMPLY_MUTEX"})

    def test_anti_laundering_forbids_exec_outcome_use(self):
        out, _ = self.run_once()
        value = json.loads((out / "anti_outcome_laundering_rules.json").read_text())
        self.assertTrue(value["ANTI_LAUNDERING_FROM_U4_EXEC_EXPLICIT"])
        self.assertIn("AUTHORITY_DISCHARGED_NULL", value["forbidden_inferences"])
        self.assertIn("SAT_11_TO_11_OR_CARD_SHRINK_FALSE", value["forbidden_inferences"])

    def test_zero_audit_honesty(self):
        out, _ = self.run_once()
        value = json.loads((out / "zero_audit_honesty_rules.json").read_text())
        self.assertEqual(value["N_COMPETITION_SETS_MATERIALIZED"], 0)
        self.assertEqual(value["N_CANDIDATES_CLASSIFIED"], 0)
        self.assertFalse(value["CS2_AUDIT_EXECUTED"])
        self.assertEqual(value["candidate_rivalry_judgments"], [])

    def test_downstream_policy_requires_new_owner_authorization(self):
        out, _ = self.run_once()
        value = json.loads((out / "downstream_authorization_policy.json").read_text())
        self.assertFalse(value["CS2_AUTHORIZED_BY_THIS_RESULT"])
        self.assertTrue(value["CS2_REQUIRES_NEW_OWNER_WORK_ORDER"])
        self.assertFalse(value["U4_POST_AUTHORITY_CONFIRMATORY_ALLOWED"])

    def test_parallel_fences_all_false(self):
        out, _ = self.run_once()
        value = json.loads((out / "parallel_fence_report.json").read_text())
        self.assertTrue(all(item is False for key, item in value.items() if key != "schema_version"))

    def test_exec_narrow_negative_is_preserved(self):
        out, _ = self.run_once()
        value = json.loads((out / "claim_ledger_immutability_report.json").read_text())
        self.assertTrue(value["EXEC_NARROW_NEGATIVE_PRESERVED"])
        self.assertEqual(value["SAT_BEFORE"], 11)
        self.assertEqual(value["SAT_AFTER"], 11)
        self.assertFalse(value["CARD_SHRINK"])

    def test_auditor_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
        self.assertFalse(any("cs1_natural_candidate_competition_semantics_audit_charter" in name for name in names))

    def test_independent_auditor_matches(self):
        out, _ = self.run_once()
        report = module(AUDITOR, "vesta_cs1_auditor").audit(out)
        self.assertEqual(report["status"], "MATCH")

    def test_gate_is_success_a_without_auto_authority(self):
        out, _ = self.run_once()
        gate = json.loads((out / "sds3_cs1_gate_decision.json").read_text())
        self.assertEqual(gate["SUCCESS_CRITERION"], "SUCCESS-A")
        self.assertEqual(gate["SDS3_CS1_GATE"], "PASS_READY_FOR_CS2_AUDIT")
        self.assertFalse(gate["CS2_AUTHORIZED_BY_THIS_RESULT"])
        self.assertFalse(gate["AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT"])
        self.assertEqual(gate["N_COMPETITION_SETS_MATERIALIZED"], 0)
        self.assertEqual(gate["N_CANDIDATES_CLASSIFIED"], 0)


if __name__ == "__main__":
    unittest.main()
