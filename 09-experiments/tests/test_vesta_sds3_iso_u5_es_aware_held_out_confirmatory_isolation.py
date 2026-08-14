import ast
import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_u5_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-u5-es-aware-held-out-confirmatory-isolation-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_iso_u5", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def imports_in(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


class SDS3ISOU5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 24)

    def test_subject_is_only_u5_and_historical_subjects_are_excluded(self):
        subject = self.gov["subject_identity_pin"]
        self.assertEqual(subject["unit_id"], "SDS3U5-ESAWARE-CTRL-BLOCK-0001")
        self.assertEqual(self.gov["n_target_units"], 1)
        self.assertNotIn(subject["unit_id"], self.gov["forbidden_subjects"])
        self.assertIn("SDS3U4-POSTT0-CTRL-BLOCK-0001", self.gov["forbidden_subjects"])
        self.assertIn("SDS3U3-POSTRI-CTRL-BLOCK-0001", self.gov["forbidden_subjects"])

    def test_timeline_recomputation_is_strict_and_primary(self):
        report = self.m.recompute_timeline(self.gov)
        self.assertTrue(report["strict_order_pass"])
        self.assertEqual(report["timeline_authority"], "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY")
        self.assertFalse(report["file_mtime_used_to_override_declared_order"])

    def test_raw_identity_recomputation_matches_seal(self):
        report = self.m.recompute_raw_identity(self.gov)
        self.assertTrue(report["pass"])
        self.assertEqual(report["raw_sha256_recomputed"], "e2f5e37d5f7769315eb25f3c5d68750bd34001034a30bf093e77a6d46f9fecbb")
        self.assertEqual(report["byte_count_recomputed"], 2519)
        self.assertEqual(report["event_count_recomputed"], 12)

    def test_single_attempt_and_anti_shopping(self):
        report = self.m.single_attempt_and_anti_shopping(self.gov)
        self.assertTrue(report["pass"])
        self.assertEqual(report["N_CAPTURE_ATTEMPTS"], 1)
        self.assertEqual(report["marker_file_count"], 1)
        self.assertEqual(report["raw_file_count"], 1)
        self.assertTrue(report["dry_validation_noncount_proven"])

    def test_lineage_preserves_u3_rejection_and_u4_separation(self):
        report = self.m.lineage_checks(self.gov)
        self.assertTrue(report["pass"])
        self.assertTrue(report["u5_distinct_from_u3"])
        self.assertTrue(report["u5_distinct_from_u4"])
        self.assertTrue(report["u3_rejection_preserved"])
        self.assertTrue(report["u4_non_es_aware_separated"])

    def test_stack_and_protocol_are_immutable(self):
        report = self.m.stack_and_protocol_checks(self.gov)
        self.assertTrue(report["pass"])
        self.assertTrue(report["STACK_UNCHANGED"])
        self.assertTrue(report["PROTOCOL_PACKAGE_UNCHANGED"])

    def test_registration_is_fail_closed(self):
        eligibility = self.m.adjudicate(self.gov)
        self.assertTrue(eligibility["eligible"])
        rejected = copy.deepcopy(eligibility)
        rejected["timeline_pass"] = False
        register = self.m.build_registration(self.gov, rejected)
        self.assertEqual(register["status"]["CONFIRMATORY_SET_STATUS"], "ISOLATION_REJECTED")
        self.assertEqual(register["status"]["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
        self.assertEqual(register["rows"], [])

    def test_success_registration_has_exactly_one_u5_row(self):
        register = self.m.build_registration(self.gov, self.m.adjudicate(self.gov))
        self.assertEqual(register["status"]["CONFIRMATORY_SET_STATUS"], "ISOLATED_AND_PINNED")
        self.assertEqual(register["status"]["N_CONFIRMATORY_UNITS_REGISTERED"], 1)
        self.assertEqual(len(register["rows"]), 1)
        self.assertEqual(register["rows"][0]["unit_id"], "SDS3U5-ESAWARE-CTRL-BLOCK-0001")
        self.assertEqual(register["rows"][0]["credit_scope"], "ELIGIBILITY_ONLY")

    def test_all_fences_and_authorizations_are_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertFalse(self.gov["results_observed_before_isolation_decision"])

    def test_auditor_is_independent_and_no_engine_imports_exist(self):
        forbidden = ("vesta_sds3_iso_u5_es_aware_held_out_confirmatory_isolation",
                     "vesta_sds3_es4_es_aware_candidate_generator", "vesta_sds3_es2_explanation_unit_compiler",
                     "vesta_sds2_support_discrimination_mechanism", "finite_domain", "mindiff")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports_in(AUDITOR)))
        self.assertFalse(any(fragment in name for fragment in forbidden[1:] for name in imports_in(SCRIPT)))


if __name__ == "__main__":
    unittest.main()
