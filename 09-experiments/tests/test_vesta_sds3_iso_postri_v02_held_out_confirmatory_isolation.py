import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_iso_postri_v02_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-iso-postri-v02-held-out-confirmatory-isolation-v0.1.json"
U4_ROOT = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_iso_postri_v02", SCRIPT)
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


class SDS3ISOPostRIV02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 20)

    def test_subject_is_only_u4_and_forbidden_subjects_are_excluded(self):
        subject = self.gov["subject_identity_pin"]
        self.assertEqual(subject["unit_id"], "SDS3U4-POSTT0-CTRL-BLOCK-0001")
        self.assertEqual(self.gov["n_target_units"], 1)
        self.assertNotIn(subject["unit_id"], self.gov["forbidden_subjects"])
        self.assertIn("SDS3U3-POSTRI-CTRL-BLOCK-0001", self.gov["forbidden_subjects"])
        self.assertIn("SDS3U2-CTRL-BLOCK-0001", self.gov["forbidden_subjects"])

    def test_timeline_recomputation_is_strict_and_timezone_normalized(self):
        report = self.m.recompute_timeline(self.gov)
        self.assertTrue(report["strict_order_pass"])
        self.assertEqual(report["timeline_authority"], "DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY")
        self.assertFalse(report["file_mtime_used_to_override_declared_order"])

    def test_raw_seal_recomputation_matches_immutable_identity(self):
        report = self.m.recompute_raw_seal(self.gov)
        self.assertTrue(report["pass"])
        self.assertEqual(report["raw_sha256_recomputed"], "da9bb288914a91dd388da99a35a145f64b92cb98154a16be958e1cf232632104")
        self.assertEqual(report["byte_count_recomputed"], 2378)
        self.assertEqual(report["event_count_recomputed"], 11)

    def test_attempt_census_and_dry_validation_noncount(self):
        report = self.m.attempt_and_access_census(self.gov)
        self.assertEqual(report["N_CAPTURE_ATTEMPTS"], 1)
        self.assertEqual(report["marker_file_count"], 1)
        self.assertEqual(report["raw_file_count"], 1)
        self.assertTrue(report["dry_validation_noncount_proven"])

    def test_lineage_is_clean_and_u3_rejection_is_preserved(self):
        report = self.m.lineage_checks(self.gov)
        self.assertTrue(report["pass"])
        self.assertTrue(report["u4_distinct_from_u3"])
        self.assertTrue(report["u3_rejection_preserved"])
        self.assertFalse(report["u3_confirmatory_credit"])

    def test_registration_is_fail_closed(self):
        eligibility = self.m.adjudicate(self.gov)
        self.assertTrue(eligibility["eligible"])
        rejected = copy.deepcopy(eligibility)
        rejected["timeline_pass"] = False
        register = self.m.build_registration(self.gov, rejected)
        self.assertEqual(register["status"]["CONFIRMATORY_SET_STATUS"], "REJECTED")
        self.assertEqual(register["status"]["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
        self.assertEqual(register["rows"], [])

    def test_success_registration_has_exactly_one_u4_row(self):
        register = self.m.build_registration(self.gov, self.m.adjudicate(self.gov))
        self.assertEqual(register["status"]["CONFIRMATORY_SET_STATUS"], "ISOLATED_AND_PINNED")
        self.assertEqual(register["status"]["N_CONFIRMATORY_UNITS_REGISTERED"], 1)
        self.assertEqual(len(register["rows"]), 1)
        self.assertEqual(register["rows"][0]["unit_id"], "SDS3U4-POSTT0-CTRL-BLOCK-0001")

    def test_all_fences_and_authorizations_are_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertFalse(self.gov["results_observed_before_freeze"])

    def test_auditor_is_independent_and_no_engine_imports_exist(self):
        forbidden = ("vesta_sds3_iso_postri_v02_held_out_confirmatory_isolation",
                     "vesta_sds2_support_discrimination_mechanism", "vesta_sds3_ri2_natural_rule_instance_compiler",
                     "finite_domain", "mindiff")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports_in(AUDITOR)))
        engine_forbidden = forbidden[1:]
        self.assertFalse(any(fragment in name for fragment in engine_forbidden for name in imports_in(SCRIPT)))


if __name__ == "__main__":
    unittest.main()
