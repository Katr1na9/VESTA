import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_ri2_natural_rule_instance_compiler.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_ri2_independent_verifier.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-ri2-natural-rule-instance-compiler-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_ri2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3RI2CompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))
        cls.inputs = cls.m.load_inputs(cls.gov)

    def test_governance_frozen_before_compilation_and_all_pins_match(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 21)

    def test_entry_contract_is_ri1_i_ctrl_v1_and_reexec_negative(self):
        self.assertEqual(self.gov["entry_state"]["i_ctrl_charter_id"], "VESTA-I-CTRL-v1")
        self.assertEqual(self.gov["entry_state"]["reexec_gate"], "PASS_NO_CARD_SHRINK")
        self.assertEqual(self.gov["entry_state"]["reexec_primary_scenario"], "A")

    def test_complete_enumeration_materializes_33_diagnostic_instances(self):
        result = self.m.enumerate_instances(self.gov, self.inputs)
        self.assertEqual(result["expected_count"], 33)
        self.assertEqual(len(result["instances"]), 33)
        self.assertEqual(result["hidden_drops"], [])
        self.assertEqual(result["unexpected_instances"], [])

    def test_instances_have_exact_legal_channels_and_no_c3(self):
        instances = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        self.assertEqual({row["channel_id"] for row in instances}, {"C2", "C1", "C4"})
        self.assertNotIn("C3", {row["channel_id"] for row in instances})
        self.assertEqual({c: sum(row["channel_id"] == c for row in instances) for c in ("C2", "C1", "C4")},
                         {"C2": 11, "C1": 11, "C4": 11})

    def test_materialization_flags_are_mechanism_only(self):
        for row in self.m.enumerate_instances(self.gov, self.inputs)["instances"]:
            self.assertTrue(row["MATERIALIZED"])
            self.assertTrue(row["APPLICABILITY_NOT_INSPECTED"])
            self.assertTrue(row["RULE_NOT_FIRED"])
            self.assertEqual(row["result_class"], "MECHANISM_DIAGNOSTIC")
            self.assertFalse(row["confirmatory_claim"])

    def test_instance_ids_hashes_and_order_are_deterministic(self):
        first = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        second = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        self.assertEqual(first, second)
        self.assertEqual([row["determinism_key"] for row in first], sorted(row["determinism_key"] for row in first))
        self.assertEqual(len({row["instance_id"] for row in first}), 33)
        self.assertEqual(len({row["instance_hash"] for row in first}), 33)
        for row in first:
            self.assertEqual(row["instance_id"], self.m.recompute_instance_id(row))
            self.assertEqual(row["instance_hash"], self.m.recompute_instance_hash(row))

    def test_each_obligation_is_registered_once_per_legal_channel(self):
        instances = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        obligations = {row["obligation_id"] for row in self.inputs["obligations"]}
        for channel in ("C2", "C1", "C4"):
            refs = [row["candidate_obligation_refs"][0] for row in instances if row["channel_id"] == channel]
            self.assertEqual(set(refs), obligations)
            self.assertEqual(len(refs), len(set(refs)))

    def test_hidden_drop_is_detected_fail_closed(self):
        compiled = self.m.enumerate_instances(self.gov, self.inputs)
        dropped = compiled["instances"][:-1]
        census = self.m.completeness_census(self.gov, self.inputs, dropped)
        self.assertEqual(len(census["hidden_drops"]), 1)
        self.assertFalse(census["complete"])

    def test_c3_binding_is_excluded_even_if_present_in_frozen_input(self):
        self.assertIn("C3", {row["channel"] for row in self.inputs["bindings"]})
        instances = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        self.assertEqual(sum(row["channel_id"] == "C3" for row in instances), 0)

    def test_unknown_channel_fails_closed(self):
        altered = copy.deepcopy(self.inputs)
        extra = copy.deepcopy(altered["bindings"][0])
        extra["channel"] = extra["channel_id"] = "C5"
        altered["bindings"].append(extra)
        with self.assertRaisesRegex(ValueError, "UNREGISTERED_CHANNEL"):
            self.m.enumerate_instances(self.gov, altered)

    def test_outcome_fields_do_not_change_compilation(self):
        baseline = self.m.enumerate_instances(self.gov, self.inputs)["instances"]
        altered = copy.deepcopy(self.inputs)
        for row in altered["obligations"]:
            row["outcome_status"] = "MUST_BE_IGNORED_SENTINEL"
        self.assertEqual(baseline, self.m.enumerate_instances(self.gov, altered)["instances"])

    def test_compile_writes_empty_effect_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = self.m.compile_diagnostic(Path(tmp), self.gov)
            self.assertEqual(summary["n_instances"], 33)
            effect = json.loads((Path(tmp) / "effect_non_evaluation_report.json").read_text(encoding="utf-8"))
            self.assertFalse(any(effect[key] for key in ("EFFECT_EVALUATION", "SDS_ENGINE_RUN", "CHANNEL_APPLICABILITY_INSPECTED", "RULES_FIRED", "SAT_SETS_RESCORED", "CARD_SHRINK_SCORED")))
            self.assertEqual(effect["NATURAL_EXCLUSION_EVENTS"], 0)

    def test_verifier_does_not_import_compiler_reexec_or_sds(self):
        tree = ast.parse(VERIFIER.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_sds3_ri2_natural_rule_instance_compiler", "vesta_sds2_support_discrimination_mechanism", "vesta_sds3_held_out_natural_confirmatory_reexecution")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports))


if __name__ == "__main__":
    unittest.main()
