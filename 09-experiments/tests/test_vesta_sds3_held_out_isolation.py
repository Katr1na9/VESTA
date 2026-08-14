import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_held_out_isolation.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_isolation_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_isolation", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3HeldOutIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_charter_selection_rule_is_unchanged(self):
        self.assertEqual(self.gov["selection_rule_id"], "SDS3C-OUTCOME-BLIND-HELDOUT-v1")

    def test_frozen_candidate_and_exclusion_counts(self):
        self.assertEqual(len(self.gov["candidate_block_ids"]), 13)
        self.assertEqual(len(self.gov["diagnostic_pair_ids"]), 39)
        self.assertEqual(len(self.gov["diagnostic_card_ids"]), 8)
        self.assertEqual(len(self.gov["p3_development_block_ids"]), 12)
        self.assertEqual(self.gov["phase1_historical_block_ids"], ["C05-darpa-e3-cadets"])
        self.assertEqual(len(self.gov["sds2_fixture_ids"]), 19)

    def test_allowed_paths_do_not_include_forbidden_outcome_surfaces(self):
        for path in self.gov["allowed_selection_input_paths"]:
            self.assertFalse(any(fragment in path for fragment in self.gov["forbidden_selection_path_fragments"]))

    def test_identity_sources_match_frozen_lists(self):
        observed = self.m.recompute_identity_sets(self.gov)
        self.assertEqual(observed["candidate_block_ids"], sorted(self.gov["candidate_block_ids"]))
        self.assertEqual(observed["diagnostic_pair_ids"], sorted(self.gov["diagnostic_pair_ids"]))
        self.assertEqual(observed["p3_development_block_ids"], sorted(self.gov["p3_development_block_ids"]))
        self.assertEqual(observed["fixture_ids"], sorted(self.gov["sds2_fixture_ids"]))

    def test_candidate_census_is_complete_and_all_ineligible(self):
        census = self.m.build_candidate_census(self.gov)
        self.assertEqual(len(census), 13)
        self.assertEqual({row["unit_id"] for row in census}, set(self.gov["candidate_block_ids"]))
        self.assertTrue(all(row["eligibility"] == "INELIGIBLE" for row in census))
        self.assertEqual(sum(row["overlap_with_diagnostic_39"] for row in census), 8)

    def test_success_b_keeps_confirmatory_register_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.m.execute_once(out, self.gov)
            self.assertEqual((out / "confirmatory_unit_register.jsonl").read_bytes(), b"")
            status = json.loads((out / "confirmatory_set_status.json").read_text(encoding="utf-8"))
            self.assertEqual(status["CONFIRMATORY_SET_STATUS"], "PLACEHOLDER_REQUIRES_ISOLATION_PROOF")
            self.assertEqual(status["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
            self.assertEqual(status["N_ELIGIBLE"], 0)

    def test_pin_validation_rechecks_charter_and_nested_stack(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 14)
        self.assertEqual(report["nested_pin_count"], 146)
        self.assertEqual(report["identity_source_pin_count"], 5)

    def test_all_effect_and_authorization_bits_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_pseudo_success_bans_are_enforced(self):
        lint = self.m.build_antipattern_lint(self.gov, self.m.build_candidate_census(self.gov))
        self.assertTrue(lint["pass"])
        self.assertTrue(lint["checks"]["nonempty_candidate_census_not_natural_effect"])
        self.assertTrue(lint["checks"]["isolation_incomplete_not_exec_authorization"])

    def test_independent_auditor_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_held_out_isolation") for name in names))


if __name__ == "__main__":
    unittest.main()
