import importlib.util
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds1_support_discrimination_semantics_charter.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds1-support-discrimination-semantics-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS1CharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.artifacts = cls.m.build_artifacts(cls.gov)

    def test_exactly_four_channels_and_priority(self):
        channels = self.gov["allowed_effect_channels"]
        self.assertEqual([row["channel_id"] for row in channels], ["C1", "C2", "C3", "C4"])
        self.assertEqual(sorted((row["priority"], row["name"]) for row in channels),
                         [(1, "EXPLICIT_CONTRADICTION"), (2, "EXCLUSIVE_BINDING"),
                          (3, "NONTRANSFERABLE_SUPPORT"), (4, "BC_AUTHORIZED_REQUIRED_ABSENCE")])

    def test_failure_codes_complete_and_unique(self):
        codes = [code for channel in self.gov["allowed_effect_channels"] for code in channel["failure_codes"]]
        self.assertEqual(len(codes), 15)
        self.assertEqual(len(codes), len(set(codes)))

    def test_no_effect_rules_are_hard(self):
        required = {"PAYLOAD_DIFFERENCE_ALONE", "SOURCE_POINTER_DIFFERENCE_ALONE", "OBS_SEPARATED_ALONE",
                    "BOTH_ASYMMETRY_ALONE", "ZERO_HIT_WITHOUT_BC"}
        self.assertEqual(set(self.gov["no_effect_rules"]), required)

    def test_bc_is_fail_closed(self):
        bc = self.artifacts["bounded_completeness_obligation_schema.json"]
        self.assertEqual(bc["properties"]["bc_status"]["enum"], ["BC_PROVABLE", "BC_NOT_PROVABLE", "UNKNOWN"])
        self.assertIn("ABS_NO_BC", bc["x-fail-closed-codes"])
        self.assertEqual(bc["x-zero-hit-without-bc"], "NO_EFFECT")

    def test_audit_chain_requires_every_link(self):
        schema = self.artifacts["exclusion_audit_chain_schema.json"]
        self.assertEqual(schema["required"], self.gov["audit_chain"]["required_order"])
        self.assertEqual(schema["properties"]["channel"]["enum"], ["C1", "C2", "C3", "C4"])

    def test_diagnostic_split_is_exact_and_not_confirmatory(self):
        split = self.artifacts["diagnostic_vs_confirmatory_split_policy.json"]
        self.assertEqual(len(split["diagnostic_pair_ids"]), 39)
        self.assertEqual(len(set(split["diagnostic_pair_ids"])), 39)
        self.assertFalse(split["diagnostic_is_confirmatory_denominator"])
        self.assertEqual(split["confirmatory_set"], "PLACEHOLDER_REQUIRES_SDS3_CHARTER")

    def test_zero_execution_and_authorization(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        decision = self.artifacts["sds1_gate_decision.json"]
        self.assertFalse(decision["EXECUTION_PERFORMED"])
        self.assertFalse(decision["SAT_SETS_RESCORED"])

    def test_exit_predicates_unevaluated(self):
        sds2 = self.artifacts["sds2_implementation_exit_predicates.json"]
        sds3 = self.artifacts["sds3_confirmatory_exit_predicates.json"]
        self.assertEqual(sds2["status"], "UNEVALUATED")
        self.assertEqual(sds3["status"], "UNEVALUATED")

    def test_charter_validation_passes(self):
        report = self.m.validate_charter(self.gov, self.artifacts)
        self.assertTrue(report["pass"])
        self.assertEqual(report["n_allowed_channels"], 4)


if __name__ == "__main__":
    unittest.main()
