import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_held_out_confirmatory_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-confirmatory-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_charter", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3HeldOutCharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_placeholder_is_explicitly_nonexecutable(self):
        selection = self.gov["confirmatory_selection"]
        self.assertEqual(selection["status"], "PLACEHOLDER_REQUIRES_ISOLATION_PROOF")
        self.assertFalse(selection["execution_authorized_by_this_charter"])
        self.assertFalse(selection["universe_currently_available"])

    def test_selection_is_outcome_blind_and_has_no_hidden_drop(self):
        selection = self.gov["confirmatory_selection"]
        self.assertFalse(selection["selection_uses_channel_firing"])
        self.assertFalse(selection["selection_uses_sat_outcomes"])
        self.assertFalse(selection["selection_uses_attack_class_or_evaluator_truth"])
        self.assertTrue(any("retain all rows" in step for step in selection["algorithm"]))

    def test_reason_codes_cover_required_ineligibility(self):
        codes = {row["code"] for row in self.gov["reason_codes"]}
        self.assertIn("INELIGIBLE_DIAGNOSTIC_39_OVERLAP", codes)
        self.assertIn("INELIGIBLE_SYNTHETIC_FIXTURE", codes)
        self.assertIn("INELIGIBLE_OUTCOME_PEEK_RISK", codes)
        self.assertIn("INELIGIBLE_INDEPENDENCE_UNDOCUMENTED", codes)

    def test_endpoint_layers_are_exact_and_card_shrink_is_primary(self):
        layers = self.gov["endpoint_layers"]
        self.assertEqual([row["layer"] for row in layers], ["L0", "L1", "L2", "L3", "L4", "L5"])
        self.assertEqual([row["name"] for row in layers if row["primary"]], ["CARD_SHRINK"])
        self.assertEqual(self.gov["primary_endpoint"], "CARD_SHRINK")

    def test_endpoint_noncollapse_is_explicit(self):
        rules = set(self.gov["noncollapse_rules"])
        self.assertTrue({"L0_NE_L3", "L1_NE_L3", "L2_NE_L3", "L4_NE_L5"}.issubset(rules))

    def test_scenarios_a_to_e_are_frozen_and_non_authorizing(self):
        scenarios = {row["code"]: row for row in self.gov["scenario_taxonomy"]}
        self.assertEqual(set(scenarios), set("ABCDE"))
        self.assertEqual(scenarios["C"]["readiness"], "MAY_REQUEST_R1.3_WORK_ORDER")
        self.assertIn("C3_STILL_CLOSED", scenarios["E"]["readiness"])

    def test_all_execution_and_claim_fences_remain_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_generated_placeholder_registry_is_zero_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.m.execute_once(out, self.gov)
            self.assertEqual((out / "confirmatory_unit_register.jsonl").read_bytes(), b"")
            gate = json.loads((out / "sds3_charter_gate_decision.json").read_text(encoding="utf-8"))
            self.assertEqual(gate["SDS3_CHARTER_GATE"], "PASS_READY_FOR_SDS3_EXEC_ISOLATION")
            self.assertEqual(gate["N_CONFIRMATORY_UNITS_REGISTERED"], 0)

    def test_pin_validation_rechecks_direct_and_nested(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 8)
        self.assertEqual(report["nested_pin_count"], 138)

    def test_independent_auditor_source_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_held_out_confirmatory_charter") for name in names))


if __name__ == "__main__":
    unittest.main()
