import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u2_natural_confirmatory_universe_acquisition.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u2_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u2-natural-confirmatory-universe-acquisition-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3U2AcquisitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_governance_frozen_before_acquisition(self):
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertEqual(self.gov["selection_rule_id"], "SDS3U1-OUTCOME-BLIND-ACQUISITION-v1")
        self.assertEqual(self.gov["route_census_order"], ["untouched_E5", "untouched_OpTC", "externally_preisolated_partition", "new_controlled_capture"])

    def test_all_u1_and_180_nested_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 13)
        self.assertEqual(report["nested_pin_count"], 180)

    def test_existing_e5_and_optc_candidates_are_contaminated(self):
        rows = self.m.build_existing_candidate_rows(self.gov)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["acquisition_status"] == "ACQUIRED_CONTAMINATED" for row in rows))
        self.assertTrue(all(row["development_overlap_verdict"] == "CONTAMINATED" for row in rows))

    def test_route_census_has_full_visibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.jsonl"
            self.m.perform_controlled_capture(self.gov, raw)
            rows = self.m.build_universe_rows(self.gov, raw)
            route = self.m.build_route_census(self.gov, rows)
            self.assertEqual([row["source_class"] for row in route["routes"]], self.gov["route_census_order"])
            self.assertEqual(route["hidden_drops"], 0)
            self.assertEqual(route["routes"][-1]["status"], "ACQUIRED_CLEAN")

    def test_controlled_capture_produces_nonempty_hash_pinned_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.jsonl"
            report = self.m.perform_controlled_capture(self.gov, raw)
            self.assertGreater(raw.stat().st_size, 0)
            self.assertEqual(report["raw_byte_hash"], self.m.fhash(raw))
            self.assertGreater(report["event_count"], 0)
            self.assertTrue(report["protocol_frozen_before_capture"])

    def test_unknown_is_fail_closed(self):
        self.assertEqual(self.m.normalize_overlap("UNKNOWN"), "CONTAMINATED")
        self.assertEqual(self.m.normalize_overlap("CLEAN"), "CLEAN")

    def test_acquisition_never_creates_confirmatory_register(self):
        self.assertNotIn("confirmatory_unit_register.jsonl", self.m.CORE_FILES)
        artifacts = self.m.build_artifacts(self.gov, [], self.m.validate_pins(self.gov), None)
        report = artifacts["confirmatory_nonclaim_report.json"]
        self.assertEqual(report["N_CONFIRMATORY_UNITS_REGISTERED"], 0)
        self.assertEqual(report["CONFIRMATORY_SET_STATUS"], "PLACEHOLDER_REQUIRES_ISOLATION_PROOF")

    def test_all_science_and_authorization_bits_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_issuer_does_not_import_sds_engine(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        self.assertFalse(any("sds2_support_discrimination" in name or "finite_domain" in name or "mindiff" in name for name in imports))

    def test_independent_auditor_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_u2_natural_confirmatory_universe_acquisition") for name in imports))


if __name__ == "__main__":
    unittest.main()
