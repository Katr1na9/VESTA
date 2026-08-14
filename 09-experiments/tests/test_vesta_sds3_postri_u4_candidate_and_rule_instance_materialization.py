import ast
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ISSUER_PATH = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_candidate_and_rule_instance_materialization.py"
AUDITOR_PATH = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_cim_independent_auditor.py"
GOV_PATH = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-candidate-and-rule-instance-materialization-v0.1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestPostRiCim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gov = json.loads(GOV_PATH.read_text(encoding="utf-8"))
        cls.issuer = load_module(ISSUER_PATH, "postri_cim_issuer")

    def materialize(self):
        temp = tempfile.TemporaryDirectory()
        out = Path(temp.name) / "out"
        result = self.issuer.execute_once(out, self.gov)
        self.addCleanup(temp.cleanup)
        return out, result

    def test_governance_is_preoutcome_and_non_authorizing(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["materialization_outcomes_observed_before_freeze"])
        self.assertFalse(self.gov["authorization"]["EXEC_AUTHORIZED_BY_THIS_RESULT"])

    def test_all_entry_pins_match(self):
        report = self.issuer.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 32)

    def test_u4_raw_identity_and_public_rows(self):
        events, report = self.issuer.load_and_validate_u4(self.gov)
        self.assertEqual(len(events), 11)
        self.assertTrue(report["integrity_pass"])
        self.assertFalse(report["contains_ground_truth"])

    def test_candidate_domain_is_deterministic_and_complete(self):
        events, _ = self.issuer.load_and_validate_u4(self.gov)
        a = self.issuer.materialize_candidate_domain(self.gov, events)
        b = self.issuer.materialize_candidate_domain(self.gov, list(reversed(events)))
        self.assertEqual(a, b)
        domain, generation, obligations = a
        self.assertIsNotNone(domain["domain_hash"])
        self.assertEqual(generation["hidden_candidate_drops"], 0)
        self.assertTrue(generation["all_generated_candidates_registered"])
        self.assertEqual(len(obligations), domain["n_materialized_candidates"])

    def test_scope_is_open_world_and_no_absence_authority(self):
        events, _ = self.issuer.load_and_validate_u4(self.gov)
        scope = self.issuer.materialize_scope_contract(self.gov, events)
        self.assertEqual(scope["natural_scope_contract.json"]["bounded_completeness_status"], "NOT_AVAILABLE")
        self.assertFalse(scope["natural_scope_contract.json"]["absence_authority_discharged"])
        self.assertFalse(scope["natural_scope_contract.json"]["frozen_corpus_is_closed_world"])

    def test_bindings_are_fixed_schema_only(self):
        events, _ = self.issuer.load_and_validate_u4(self.gov)
        domain, _, obligations = self.issuer.materialize_candidate_domain(self.gov, events)
        bindings = self.issuer.materialize_bindings(self.gov, domain, obligations)
        self.assertEqual([row["channel"] for row in bindings["bindings"]], ["C2", "C1", "C4", "C3"])
        self.assertTrue(all(row["CHANNEL_APPLICABILITY_NOT_INSPECTED"] for row in bindings["bindings"]))
        self.assertTrue(all(row["RULE_NOT_FIRED"] for row in bindings["bindings"]))

    def test_frozen_ri2_core_enumerates_all_legal_combinations(self):
        out, result = self.materialize()
        receipt = json.loads((out / "enumeration_completeness_receipt.json").read_text(encoding="utf-8"))
        self.assertTrue(receipt["complete"])
        self.assertEqual(receipt["expected_count"], receipt["emitted_count"])
        self.assertEqual(receipt["N_INSTANCES_MATERIALIZED"], result["n_instances"])

    def test_no_c3_instance_and_confirmatory_input_class_only(self):
        out, _ = self.materialize()
        rows = [json.loads(line) for line in (out / "natural_rule_instances.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertFalse(any(row["channel_id"] == "C3" for row in rows))
        self.assertTrue(all(row["result_class"] == "POST_RI_CONFIRMATORY_INPUT_MATERIALIZATION" for row in rows))
        self.assertTrue(all(not row["confirmatory_claim"] for row in rows))

    def test_instance_manifest_hash_is_present_and_exact(self):
        out, _ = self.materialize()
        receipt = json.loads((out / "instance_manifest_hash.json").read_text(encoding="utf-8"))
        self.assertTrue(receipt["present"])
        self.assertEqual(receipt["sha256"], self.issuer.sha256_file(out / "instance_manifest.json"))

    def test_all_fences_remain_false_or_zero(self):
        out, _ = self.materialize()
        fences = json.loads((out / "parallel_fence_report.json").read_text(encoding="utf-8"))
        for key, value in fences.items():
            if key == "schema_version":
                continue
            self.assertIn(value, (False, 0), key)

    def test_independent_auditor_does_not_import_issuer_or_sds(self):
        tree = ast.parse(AUDITOR_PATH.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        self.assertFalse(any("postri_u4_candidate" in item or "vesta_sds2" in item or "ri2_natural_rule_instance_compiler" in item for item in imports))

    def test_independent_auditor_matches(self):
        out, _ = self.materialize()
        auditor = load_module(AUDITOR_PATH, "postri_cim_auditor")
        report = auditor.audit(out)
        self.assertEqual(report["status"], "MATCH")

    def test_unified_gate_is_ready_only_for_qualification_review(self):
        out, _ = self.materialize()
        gate = json.loads((out / "sds3_postri_cim_gate_decision.json").read_text(encoding="utf-8"))
        self.assertEqual(gate["SDS3_POSTRI_CIM_GATE"], "PASS_READY_FOR_QUALIFICATION_REVIEW")
        self.assertTrue(gate["QUALIFICATION_REVIEW_REQUESTED"])
        self.assertFalse(gate["QUALIFICATION_REVIEW_AUTO_PASSED"])
        self.assertFalse(gate["EXEC_AUTHORIZED_BY_THIS_RESULT"])

    def test_historical_and_u3_separation(self):
        out, _ = self.materialize()
        separation = json.loads((out / "historical_separation_and_u3_rejection_report.json").read_text(encoding="utf-8"))
        self.assertTrue(separation["pass"])
        self.assertFalse(separation["U3_RAW_REUSED"])
        self.assertFalse(separation["HISTORICAL_CTRL_PROMOTED"])
        self.assertFalse(separation["RI2_DIAGNOSTIC_INSTANCES_CREDITED"])


if __name__ == "__main__":
    unittest.main()
