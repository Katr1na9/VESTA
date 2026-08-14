import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_held_out_confirmatory_isolation.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-held-out-confirmatory-isolation-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_iso_postri", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def imports_in(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            result.append(node.module)
    return result


class SDS3ISOPostRIIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_eighteen_entry_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 18)
        self.assertEqual(report["mismatch_count"], 0)

    def test_subject_identity_and_raw_seal_recompute(self):
        subject = self.m.load_subject(self.gov)
        self.assertEqual(subject["unit_id"], "SDS3U3-POSTRI-CTRL-BLOCK-0001")
        self.assertEqual(subject["capture_id"], "SDS3U3-POSTRI-CTRL-20260804-A")
        self.assertTrue(subject["raw_sha256_match"])
        self.assertTrue(subject["byte_count_match"])
        self.assertTrue(subject["event_count_match"])
        self.assertEqual(subject["event_count"], 11)
        self.assertEqual(subject["byte_count"], 2572)

    def test_timeline_declared_timestamp_is_fail_closed(self):
        report = self.m.reconstruct_timeline(self.gov)
        self.assertEqual(report["timeline_authority"], "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY")
        self.assertFalse(report["strict_order_pass"])
        self.assertEqual(report["timeline_integrity"], "FAIL")
        self.assertEqual(report["failure_code"], "STACK_DECLARED_FREEZE_NOT_BEFORE_U3_PROTOCOL_FREEZE")
        self.assertTrue(report["diagnostic_file_times_precede_protocol_freeze"])
        self.assertFalse(report["diagnostic_file_times_override_declared_timestamp"])

    def test_dry_validation_noncount_and_single_attempt(self):
        report = self.m.build_dry_validation_report(self.gov)
        self.assertEqual(report["dry_validation_runs_before_attempt"], 1)
        self.assertFalse(report["dry_validation_created_marker"])
        self.assertFalse(report["dry_validation_created_raw"])
        self.assertEqual(report["capture_attempt_count"], 1)
        self.assertTrue(report["dry_validation_noncount_proven"])

    def test_lineage_and_historical_ctrl_separation(self):
        lineage = self.m.build_lineage_report(self.gov)
        self.assertTrue(lineage["lineage_clean"])
        self.assertTrue(lineage["historical_ctrl_separated"])
        self.assertEqual(lineage["prior_use_census"], "UNUSED_FOR_POST_RI_CONFIRMATORY")

    def test_timeline_failure_prevents_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.execute_once(Path(tmp), self.gov, reproducibility_verified=True)
            register = self.m.load_rows(Path(tmp) / "confirmatory_unit_register.jsonl")
            status = json.loads((Path(tmp) / "confirmatory_set_status.json").read_text(encoding="utf-8"))
        self.assertEqual(register, [])
        self.assertEqual(status["CONFIRMATORY_SET_STATUS"], "REJECTED")
        self.assertEqual(status["N_CONFIRMATORY_UNITS_REGISTERED"], 0)

    def test_all_noncontinuation_and_authorization_bits_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_issuer_and_auditor_are_independent_of_science_engine(self):
        forbidden = ("finite_domain", "mindiff", "sds2_support_discrimination", "ri2_natural_rule_instance")
        self.assertFalse(any(any(token in name for token in forbidden) for name in imports_in(SCRIPT)))
        self.assertFalse(any(name.endswith("vesta_sds3_iso_postri_held_out_confirmatory_isolation") for name in imports_in(AUDITOR)))


if __name__ == "__main__":
    unittest.main()
