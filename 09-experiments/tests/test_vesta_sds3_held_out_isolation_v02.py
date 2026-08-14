import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_held_out_isolation_v02.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_isolation_v02_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-isolation-v0.2.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_iso_v02", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SDS3HeldOutIsolationV02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_subject_and_results_freeze(self):
        self.assertEqual(self.gov["primary_candidate"], "SDS3U2-CTRL-BLOCK-0001")
        self.assertFalse(self.gov["results_observed_before_isolation"])
        self.assertEqual(self.gov["selection_rule_id"], "SDS3C-OUTCOME-BLIND-HELDOUT-v1")

    def test_u2_and_all_193_nested_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["direct_pin_count"], 10)
        self.assertEqual(report["nested_pin_count"], 193)

    def test_raw_identity_bundle_recomputes(self):
        subject = self.m.load_subject(self.gov)
        self.assertTrue(subject["raw_hash_match"])
        self.assertTrue(subject["byte_count_match"])
        self.assertTrue(subject["event_count_match"])
        self.assertEqual(subject["block_id"], "SDS3U2-CTRL-BLOCK-0001")

    def test_timeline_is_strictly_ordered_and_no_sds_check(self):
        report = self.m.reconstruct_timeline(self.gov)
        self.assertTrue(report["strict_order_pass"])
        points = report["normalized_utc"]
        self.assertLess(datetime.fromisoformat(points["protocol_freeze"]), datetime.fromisoformat(points["capture_execution"]))
        self.assertLess(datetime.fromisoformat(points["capture_execution"]), datetime.fromisoformat(points["raw_byte_seal"]))
        self.assertLess(datetime.fromisoformat(points["raw_byte_seal"]), datetime.fromisoformat(points["isolation_review"]))
        self.assertEqual(report["sds_applicability_check"], "NOT_PERFORMED")

    def test_lineage_clearance_is_fail_closed_and_clean(self):
        report = self.m.build_lineage_report(self.gov)
        self.assertEqual(report["development_overlap_verdict"], "CLEAN")
        self.assertTrue(report["all_forbidden_roles_absent"])
        self.assertTrue(report["prior_use_census_complete"])

    def test_success_register_contains_exactly_primary_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.m.execute_once(Path(tmp), self.gov, reproducibility_verified=True)
            rows = self.m.load_rows(Path(tmp) / "confirmatory_unit_register.jsonl")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["block_id"], "SDS3U2-CTRL-BLOCK-0001")
            self.assertEqual(rows[0]["register_label"], "controlled-naturalistic confirmatory unit")

    def test_contaminated_units_are_rejected_not_promoted(self):
        rows = self.m.build_rejected_rows(self.gov)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["decision"] == "REJECTED" for row in rows))
        self.assertFalse({row["block_id"] for row in rows} & {"SDS3U2-CTRL-BLOCK-0001"})

    def test_naturalness_ceiling_and_authorizations(self):
        ceiling = self.gov["naturalness_ceiling"]
        self.assertEqual(ceiling["allowed_register_label"], "controlled-naturalistic confirmatory unit")
        self.assertFalse(ceiling["open_world_population_claim"])
        self.assertFalse(ceiling["cross_capture_general_evidence_claim"])
        self.assertFalse(any(self.gov["authorization"].values()))

    def test_scope_contract_reminder_is_frozen_without_absence_execution(self):
        reminder = self.gov["scope_contract_reminder"]
        self.assertFalse(reminder["frozen_corpus_is_closed_world"])
        self.assertTrue(reminder["absence_exclusion_requires_declared_scope_contract"])
        self.assertEqual(
            reminder["required_preconditions"],
            {
                "coverage": "REQUIRED_NOT_EVALUATED",
                "retention": "REQUIRED_NOT_EVALUATED",
                "bounded_completeness": "REQUIRED_NOT_EVALUATED",
            },
        )
        self.assertFalse(reminder["absence_effect_evaluated"])

    def test_issuer_does_not_import_sds_engine(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
        self.assertFalse(any("sds2_support_discrimination" in name or "finite_domain" in name or "mindiff" in name for name in imports))

    def test_independent_auditor_does_not_import_issuer(self):
        tree = ast.parse(AUDITOR.read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
        self.assertFalse(any(name.endswith("vesta_sds3_held_out_isolation_v02") for name in imports))


if __name__ == "__main__":
    unittest.main()
