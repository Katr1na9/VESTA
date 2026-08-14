import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u1_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u1-natural-confirmatory-universe-acquisition-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u1", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3U1AcquisitionCharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_frozen_before_observation(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["selection_rule_id"], "SDS3U1-OUTCOME-BLIND-ACQUISITION-v1")
        self.assertEqual(self.gov["upstream_selection_rule_id"], "SDS3C-OUTCOME-BLIND-HELDOUT-v1")

    def test_pin_validation_rechecks_direct_and_all_165_nested_pins(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 15)
        self.assertEqual(report["nested_pin_count"], 165)

    def test_source_classes_have_full_visibility(self):
        rows = self.m.build_route_adjudication(self.gov)["routes"]
        self.assertEqual([row["source_class"] for row in rows], self.gov["source_priority_order"])
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["status"] in {"ROUTE_FEASIBLE", "ROUTE_INFEASIBLE", "ROUTE_UNKNOWN_PENDING_U2"} for row in rows))
        self.assertEqual(sum(row["status"] == "ROUTE_FEASIBLE" for row in rows), 1)

    def test_anti_laundering_and_permanent_exclusions(self):
        artifacts = self.m.build_artifacts(self.gov, self.m.validate_pins(self.gov))
        anti = artifacts["anti_laundering_clause.json"]
        exclusions = artifacts["permanent_exclusion_register.json"]
        self.assertTrue(anti["packaging_changes_never_restore_held_out_status"])
        self.assertEqual(len(exclusions["existing_13_block_ids"]), 13)
        self.assertTrue(exclusions["diagnostic_39_permanently_excluded"])

    def test_independence_schema_is_fail_closed(self):
        schema = self.m.build_artifacts(self.gov, self.m.validate_pins(self.gov))["independence_proof_schema.json"]
        self.assertEqual(schema["required_fields"], self.gov["independence_required_fields"])
        self.assertEqual(schema["unknown_treatment"], "CONTAMINATED_FOR_CONFIRMATORY_ELIGIBILITY")

    def test_controlled_capture_is_protocol_only(self):
        protocol = self.gov["controlled_capture_protocol"]
        self.assertEqual(protocol["analysis_after_seal"], "READ_ONLY")
        self.assertFalse(protocol["reshoot_or_filter_by_sds_applicability"])
        self.assertFalse(protocol["open_world_population_claim"])

    def test_execution_keeps_denominator_empty_and_all_effect_bits_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.execute_once(Path(tmp), self.gov)
            gate = json.loads((Path(tmp) / "sds3_u1_gate_decision.json").read_text(encoding="utf-8"))
            fences = json.loads((Path(tmp) / "parallel_fence_report.json").read_text(encoding="utf-8"))
            self.assertEqual(gate["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
            self.assertEqual(gate["CONFIRMATORY_SET_STATUS"], "PLACEHOLDER_REQUIRES_ISOLATION_PROOF")
            self.assertTrue(fences["all_effect_and_start_bits_false"])
            self.assertTrue(fences["all_authorization_bits_false"])

    def test_success_a_is_acquisition_readiness_not_effect(self):
        success = self.m.build_artifacts(
            self.gov, self.m.validate_pins(self.gov), reproducibility_verified=True
        )["success_criterion.json"]
        self.assertEqual(success["SUCCESS_CRITERION"], "SUCCESS-A")
        self.assertEqual(success["SDS3_U1_GATE"], "PASS_READY_FOR_U2_ACQUISITION")
        self.assertFalse(success["natural_effect_evaluated"])
        self.assertFalse(success["U2_AUTHORIZED_BY_THIS_RESULT"])

    def test_no_forbidden_effect_artifacts_declared(self):
        forbidden = {"confirmatory_unit_register.jsonl", "natural_observations.jsonl", "sat_after.json", "card_shrink.json", "channel_applicability.json"}
        self.assertFalse(forbidden & set(self.m.CORE_FILES))

    def test_independent_auditor_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_u1_natural_confirmatory_universe_acquisition_charter") for name in imports))


if __name__ == "__main__":
    unittest.main()
