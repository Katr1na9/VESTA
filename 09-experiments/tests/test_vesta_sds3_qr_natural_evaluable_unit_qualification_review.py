import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_qr_natural_evaluable_unit_qualification_review.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_qr_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-qr-natural-evaluable-unit-qualification-review-v0.1.json"

def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_qr", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

class SDS3QRQualificationReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_frozen_before_adjudication(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["review_mode"], "READ_ONLY_INDEPENDENT_QUALIFICATION_NO_REMATERIALIZATION")

    def test_all_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual((report["direct_pin_count"], report["q2_manifest_pin_count"], report["q2_nested_pin_count"]), (12, 27, 270))

    def test_q_ctrl_qualification(self):
        reports = self.m.qualify_q_ctrl(self.gov)
        q = reports["q_ctrl_qualification_report.json"]
        h = reports["domain_hash_recompute.json"]
        census = reports["candidate_census_audit.json"]
        self.assertTrue(q["qualified"])
        self.assertEqual(q["n_candidates_qualified"], 11)
        self.assertTrue(h["match"])
        self.assertEqual(h["recomputed_domain_hash"], "f2c42326234e0f4deb935f97b8a895469a0d0081f90de507de4246cf0a796a46")
        self.assertEqual(census["hidden_drops"], 0)
        self.assertTrue(census["source_pointers_valid"])

    def test_gamma_partial_scope(self):
        reports = self.m.qualify_gamma_ctrl(self.gov)
        gamma = reports["gamma_ctrl_qualification_report.json"]
        c3 = reports["c3_ceiling_preservation_report.json"]
        self.assertEqual((gamma["coverage_status"], gamma["retention_status"], gamma["sensor_identity_status"]), ("PASS", "PASS", "PASS"))
        self.assertEqual(gamma["bounded_completeness_status"], "NOT_AVAILABLE")
        self.assertEqual(gamma["C1_C2_C4_SCOPE_QUALIFICATION"], "PASS")
        self.assertEqual(c3["C3_EFFECT"], "FORBIDDEN_NO_EFFECT")
        self.assertFalse(c3["absence_authority_discharged"])

    def test_b_ctrl_schema_only(self):
        reports = self.m.qualify_b_ctrl(self.gov)
        b = reports["b_ctrl_qualification_report.json"]
        self.assertTrue(b["qualified"])
        self.assertEqual(b["n_natural_bindings_qualified"], 4)
        self.assertEqual(b["channels"], ["C2", "C1", "C4", "C3"])
        self.assertTrue(reports["binding_hash_recompute.json"]["all_match"])
        self.assertTrue(b["channel_applicability_not_inspected"])
        self.assertTrue(b["rules_not_fired"])

    def test_identity_and_protocol(self):
        reports = self.m.qualify_identity_and_protocol(self.gov)
        identity = reports["ctrl_identity_immutability_report.json"]
        protocol = reports["protocol_freeze_report.json"]
        self.assertTrue(identity["integrity_pass"])
        self.assertFalse(identity["ctrl_raw_bytes_changed"])
        self.assertTrue(protocol["q2_artifacts_byte_identical"])
        self.assertFalse(protocol["candidate_protocol_changed"])
        self.assertTrue(protocol["sds_engine_pins_match"])

    def test_channel_matrix(self):
        matrix = self.m.build_channel_matrix()
        for channel in ("C1", "C2", "C4"):
            self.assertEqual(matrix["channels"][channel], "QUALIFIED_FOR_REEXEC_EVALUATION")
        self.assertEqual(matrix["channels"]["C3"], "FORBIDDEN_NO_EFFECT")

    def test_execute_once_non_authorizing(self):
        with tempfile.TemporaryDirectory() as tmp:
            gate = self.m.execute_once(Path(tmp), self.gov)["sds3_qr_gate_decision.json"]
            self.assertEqual(gate["SDS3_QR_GATE"], "PASS_READY_FOR_REEXEC_OWNER_AUTH")
            for key in ("REMATERIALIZATION_PERFORMED", "SDS_ENGINE_RUN", "CHANNEL_APPLICABILITY_INSPECTED", "SAT_SETS_RESCORED", "CARD_SHRINK_SCORED", "REEXEC_AUTHORIZED_BY_THIS_RESULT"):
                self.assertFalse(gate[key])

    def test_no_forbidden_imports(self):
        for path in (SCRIPT, AUDITOR):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
            imports += [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module]
            self.assertFalse(any("vesta_sds3_q2_natural_evaluable_unit_materialization" in name or "vesta_sds2_support_discrimination_mechanism" in name or "vesta_sds3_held_out_natural_confirmatory_execution" in name for name in imports))

    def test_all_fences_hold(self):
        self.assertFalse(any(self.gov["mutation_freeze"].values()))
        self.assertFalse(any(v for v in self.gov["execution_fences"].values() if isinstance(v, bool)))
        self.assertEqual(self.gov["execution_fences"]["natural_exclusion_events"], 0)
        self.assertFalse(any(self.gov["authorization_ceiling"].values()))

if __name__ == "__main__":
    unittest.main()
