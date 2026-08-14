import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds2_support_discrimination_mechanism.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds2-support-discrimination-mechanism-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS2MechanismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.rules, cls.fixtures = cls.m.build_registries(cls.gov)
        cls.results = {fixture["fixture_id"]: cls.m.evaluate_fixture(fixture, cls.rules, cls.gov) for fixture in cls.fixtures}

    def test_exact_channel_set_and_priority(self):
        self.assertEqual(self.gov["scope_freeze"]["channel_priority"], ["C2", "C1", "C4", "C3"])
        self.assertEqual({rule["channel"] for rule in self.rules.values()}, {"C1", "C2", "C3", "C4"})

    def test_all_positive_fixtures_emit_exclusion(self):
        positives = [fixture for fixture in self.fixtures if fixture["expected_outcome"] == "EXCLUSION_EVENT"]
        self.assertEqual(len(positives), 4)
        for fixture in positives:
            result = self.results[fixture["fixture_id"]]
            self.assertEqual(result["outcome"], "EXCLUSION_EVENT")
            self.assertTrue(result["exclusion_credit_fixture_only"])
            self.assertTrue(self.m.audit_chain_complete(result["audit_chain"], self.gov))

    def test_all_failure_codes_exercised(self):
        expected = {code for channel in json.loads((ROOT / "09-experiments/results/VESTA_SDS1_SUPPORT_DISCRIMINATION_SEMANTICS_CHARTER_v0.1/allowed_effect_channel_register.json").read_text(encoding="utf-8"))["channels"] for code in channel["failure_codes"]}
        observed = {result["failure_code"] for result in self.results.values() if result["outcome"] == "FAIL_CLOSED"}
        self.assertEqual(observed, expected)
        self.assertEqual(len(observed), 15)

    def test_adversarial_fixtures_never_emit_unsat(self):
        for fixture in self.fixtures:
            if fixture["expected_outcome"] == "FAIL_CLOSED":
                result = self.results[fixture["fixture_id"]]
                self.assertEqual(result["outcome"], "FAIL_CLOSED")
                self.assertIsNone(result["audit_chain"])
                self.assertFalse(result["exclusion_credit_fixture_only"])

    def test_zero_hit_without_bc_fails_closed(self):
        result = self.results["FX-FAIL-ABS-NOBC"]
        self.assertEqual(result["failure_code"], "ABS_NO_BC")
        self.assertEqual(result["outcome"], "FAIL_CLOSED")

    def test_payload_and_pointer_difference_have_no_exclusion(self):
        self.assertEqual(self.results["FX-FAIL-CONTRA-RULE"]["failure_code"], "CONTRA_RULE_NOT_REGISTERED")
        self.assertEqual(self.results["FX-FAIL-EXCL-NOTREG"]["failure_code"], "EXCL_NOT_REGISTERED")

    def test_observation_hash_mismatch_fails_closed(self):
        fixture = dict(next(row for row in self.fixtures if row["fixture_id"] == "FX-PASS-C2"))
        fixture["sealed_observation_sha256"] = "0" * 64
        result = self.m.evaluate_fixture(fixture, self.rules, self.gov)
        self.assertEqual(result["outcome"], "FAIL_CLOSED")
        self.assertEqual(result["failure_code"], "CONTRA_OBS_DOES_NOT_ENTALL_F")

    def test_missing_audit_link_never_validates(self):
        chain = dict(self.results["FX-PASS-C1"]["audit_chain"])
        chain.pop("authority_or_bc_justification")
        self.assertFalse(self.m.audit_chain_complete(chain, self.gov))

    def test_fixture_battery_is_nonconfirmatory(self):
        self.assertEqual(len(self.fixtures), 19)
        self.assertTrue(all(row["fixture_class"] == "SYNTHETIC_NONCONFIRMATORY" for row in self.fixtures))
        self.assertFalse(self.gov["scope_freeze"]["diagnostic_is_confirmatory_denominator"])

    def test_all_science_and_authorization_fences_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))


if __name__ == "__main__":
    unittest.main()
