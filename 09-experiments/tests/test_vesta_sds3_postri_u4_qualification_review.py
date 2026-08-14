import ast
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-qualification-review-v0.1.json"
REVIEWER = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_qualification_review.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_postri_u4_qr_independent_auditor.py"

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

class TestPostRiQr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.qr = module(REVIEWER, "postri_qr")

    def execute(self):
        temp = tempfile.TemporaryDirectory()
        out = Path(temp.name) / "out"
        result = self.qr.execute_once(out, self.gov)
        self.addCleanup(temp.cleanup)
        return out, result

    def test_governance_is_preoutcome_and_non_authorizing(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["qualification_outcomes_observed_before_freeze"])
        self.assertFalse(self.gov["review_protocol"]["REMATERIALIZATION_AUTHORIZED"])
        self.assertFalse(self.gov["authorization"]["EXEC_AUTHORIZED_BY_THIS_RESULT"])

    def test_all_32_pins_match(self):
        report = self.qr.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 32)

    def test_candidate_qualification(self):
        out, _ = self.execute()
        report = json.loads((out / "candidate_domain_qualification_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["U4_CANDIDATE_DOMAIN_QUALIFIED"])
        self.assertTrue(report["DOMAIN_HASH_RECOMPUTE_MATCH"])
        self.assertEqual(report["N_CANDIDATES_QUALIFIED"], 11)

    def test_scope_and_binding_qualification(self):
        out, _ = self.execute()
        report = json.loads((out / "scope_and_binding_qualification_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["pass"])
        self.assertFalse(report["ABSENCE_AUTHORITY_DISCHARGED"])
        self.assertEqual(report["binding_order"], ["C2", "C1", "C4", "C3"])

    def test_instance_qualification(self):
        out, _ = self.execute()
        report = json.loads((out / "rule_instance_qualification_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["U4_RULE_INSTANCES_QUALIFIED"])
        self.assertEqual(report["channel_census"], {"C1":11,"C2":11,"C3":0,"C4":11})
        self.assertEqual(report["HIDDEN_INSTANCE_DROPS"], 0)

    def test_frozen_ri2_verifier_core_matches(self):
        out, _ = self.execute()
        report = json.loads((out / "frozen_ri2_verifier_adapter_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "MATCH")
        self.assertFalse(report["outputs_written_or_rematerialized"])

    def test_diagnostic_noncontamination(self):
        out, _ = self.execute()
        report = json.loads((out / "diagnostic_noncontamination_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["instance_id_overlap_count"], 0)
        self.assertFalse(report["DIAGNOSTIC_RI2_MIXIN"])

    def test_lineage_and_denominator(self):
        out, _ = self.execute()
        report = json.loads((out / "denominator_lineage_immutability_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["pass"])
        self.assertFalse(report["U3_RAW_REUSED"])
        self.assertFalse(report["HISTORICAL_CTRL_PROMOTED"])

    def test_fences_remain_false_or_zero(self):
        out, _ = self.execute()
        report = json.loads((out / "parallel_fence_report.json").read_text(encoding="utf-8"))
        self.assertTrue(all(v in (False, 0) for k, v in report.items() if k != "schema_version"))

    def test_gate_requests_owner_auth_but_does_not_grant(self):
        out, _ = self.execute()
        gate = json.loads((out / "sds3_postri_qr_gate_decision.json").read_text(encoding="utf-8"))
        self.assertEqual(gate["SDS3_POSTRI_QR_GATE"], "PASS_READY_FOR_EXEC_OWNER_AUTH")
        self.assertTrue(gate["EXEC_AUTHORIZATION_REQUESTED"])
        self.assertFalse(gate["EXEC_AUTHORIZED_BY_THIS_RESULT"])

    def test_naturalness_ceiling_closed(self):
        out, _ = self.execute()
        report = json.loads((out / "naturalness_ceiling_report.json").read_text(encoding="utf-8"))
        self.assertTrue(report["pass"])
        self.assertFalse(report["CARD_SHRINK_CLAIMED"])

    def test_auditor_import_independence(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module: names.append(node.module)
        self.assertFalse(any(x in name for name in names for x in ("postri_u4_qualification_review","postri_u4_candidate","vesta_sds2")))

    def test_independent_auditor_matches(self):
        out, _ = self.execute()
        audit = module(AUDITOR, "postri_qr_auditor").audit(out)
        self.assertEqual(audit["status"], "MATCH")

if __name__ == "__main__": unittest.main()
