import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_pids_hi1_shared_reconstruction_interface_orthrus_baseline_charter.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_pids_hi1_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi1-shared-reconstruction-interface-orthrus-baseline-charter-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_pids_hi1_charter", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class VestaPidsHi1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_heritage_and_support_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 6)
        self.assertEqual(report["mismatch_count"], 0)

    def test_external_anchors_are_exact_and_byte_pinned(self):
        ext = self.gov["external_anchor_observation"]
        self.assertEqual(ext["orthrus"]["commit"], "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543")
        self.assertEqual(ext["pidsmaker"]["commit"], "32602734bc9f896be5fc0f03f0a185c967cd6624")
        for source in (ext["orthrus"], ext["pidsmaker"]):
            self.assertTrue(source["files"])
            self.assertTrue(all(len(row["sha256"]) == 64 for row in source["files"]))

    def test_baseline_scope_is_honest_code_path_extraction(self):
        artifacts = self.m.build_artifacts(self.gov)
        baseline = artifacts["baseline_reproduction_report.json"]
        self.assertEqual(baseline["equivalent_code_path_contract_extraction"], "PASS")
        self.assertTrue(baseline["full_run_status"].startswith("NOT_EXECUTED"))
        self.assertFalse(baseline["metrics_reproduced"])
        self.assertEqual({row["stage"] for row in baseline["stages_observed"]}, {"graph_construction", "edge_featurization", "detection", "attack_reconstruction"})

    def test_reconstruction_input_freezes_visibility_and_forbids_gt(self):
        charter = self.m.interface_charters()["reconstruction_input_charter.json"]
        self.assertIn("provenance_graph_handle", charter["required_fields"])
        self.assertIn("anomaly_seeds", charter["required_fields"])
        self.assertIn("anomaly_scores", charter["required_fields"])
        self.assertIn("detector_intermediate_outputs", charter["required_fields"])
        self.assertEqual(charter["ground_truth_visibility"], "FORBIDDEN_FOR_POLICY")
        self.assertIn("y_true", charter["evaluator_only_fields"])

    def test_action_charter_is_only_a_stub(self):
        charter = self.m.interface_charters()["reconstruction_action_charter.json"]
        self.assertEqual(charter["catalog_status"], "SCHEMA_STUB_ONLY")
        self.assertEqual(charter["selection_policy"], "NOT_IMPLEMENTED")
        self.assertEqual(charter["ranking_policy"], "NOT_IMPLEMENTED")
        self.assertFalse(charter["HA1_ACTION_CATALOG_IMPLEMENTED"])

    def test_output_and_certificate_do_not_assert_uniqueness_or_stop(self):
        charters = self.m.interface_charters()
        output = charters["reconstruction_output_charter.json"]
        cert = charters["certificate_stub_charter.json"]
        self.assertIn("NOT uniqueness", output["empty_hypotheses_meaning"])
        self.assertEqual(set(cert["status_enum"]), {"STOP", "CONTINUE", "UNKNOWN"})
        self.assertTrue(cert["stub_only"])
        self.assertFalse(cert["issuance_authorized"])

    def test_object_types_are_hard_separated(self):
        rules = self.m.interface_charters()["object_separation_rules.json"]
        self.assertEqual(set(rules["hard_distinct_objects"]), {"EvidenceGraph", "SelectedSubgraph", "TraceHypotheses", "FrontierActions"})
        self.assertEqual(rules["node_equals_candidate"], "FORBIDDEN")
        self.assertEqual(rules["trace_hypothesis_status"], "FUTURE_HT1_SCHEMA_NOT_IMPLEMENTED")

    def test_fairness_requires_identical_visible_inputs(self):
        rules = self.m.interface_charters()["fairness_and_visibility_freeze_rules.json"]
        self.assertTrue(rules["same_detector_seed_graph_scores_required"])
        self.assertEqual(rules["ground_truth_policy_visibility"], "FORBIDDEN")
        self.assertEqual(rules["missing_or_mismatched_input_action"], "NOT_COMPARABLE")
        self.assertFalse(rules["comparative_run_performed"])

    def test_cost_model_is_accounting_not_policy(self):
        cost = self.m.interface_charters()["cost_model_charter.json"]
        self.assertEqual(cost["accounting_basis"], "NEWLY_MATERIALIZED_UNIQUE_PUBLIC_OBJECTS")
        self.assertEqual(len(cost["units"]), 3)
        self.assertEqual(cost["policy_objective"], "NOT_DEFINED_HERE")
        self.assertFalse(cost["comparative_cost_run"])

    def test_all_fences_and_u5_immutability_hold(self):
        self.assertFalse(any(self.gov["fences"].values()))
        artifacts = self.m.build_artifacts(self.gov)
        ledger = artifacts["claim_ledger_immutability_report.json"]
        self.assertTrue(ledger["U5_ES_MAT_NARROW_NEGATIVE_PRESERVED"])
        self.assertEqual(ledger["U5_COMPLETE_EXPLANATION_UNITS"], 0)
        self.assertFalse(ledger["U5_NATURAL_RIVALRY_ESTABLISHED"])

    def test_emit_once_contains_every_required_charter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.m.emit_once(root, self.gov)
            for name in self.m.CORE:
                self.assertTrue((root / name).is_file(), name)
            self.assertTrue(json.loads((root / "antipattern_lint_report.json").read_text(encoding="utf-8"))["pass"])

    def test_independent_auditor_does_not_import_issuer_or_engines(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        forbidden = ("vesta_pids_hi1_shared", "orthrus", "pidsmaker", "vesta_sds", "finite_domain", "mindiff")
        self.assertFalse(any(fragment in name for name in imports for fragment in forbidden))


if __name__ == "__main__":
    unittest.main()
