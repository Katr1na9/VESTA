import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u5_natural_competition_audit.py"
AUDITOR = ROOT / "09-experiments/scripts/vesta_sds3_u5_nca_independent_auditor.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-natural-competition-audit-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u5_nca", SCRIPT)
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


class SDS3U5NaturalCompetitionAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_pins_match_and_gate_is_ready(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 18)
        self.assertTrue(report["semantic_checks"]["upstream_gate_ready"])

    def test_counts_recomputed_from_sealed_files(self):
        report = self.m.recompute_counts()
        self.assertEqual(report["recomputed"], {
            "N_ES_AWARE_CANDIDATES": 0,
            "N_COMPLETE_EXPLANATION_UNITS": 0,
            "N_INCOMPLETE_FAIL_CLOSED": 4,
            "N_INTER_UNIT_RELATIONS": 0,
            "N_COMPETITION_SETS": 0,
        })
        self.assertTrue(report["match"])

    def test_empty_emissions_are_byte_empty(self):
        report = self.m.audit_empty_emissions()
        self.assertTrue(report["pass"])
        self.assertTrue(all(row["bytes"] == 0 for row in report["rows"]))

    def test_incompleteness_stays_fail_closed_without_defaults(self):
        report = self.m.audit_incompleteness()
        self.assertEqual(report["N_INCOMPLETE_RECORDS_AUDITED"], 4)
        self.assertEqual(report["promoted_rows"], 0)
        self.assertEqual(report["silent_defaults_rows"], 0)
        self.assertTrue(report["pass"])

    def test_hidden_complete_unit_census_is_zero(self):
        report = self.m.audit_hidden_complete_units()
        self.assertEqual(report["HIDDEN_COMPLETE_UNIT_DROPS"], 0)
        self.assertEqual(report["HIDDEN_RELATION_DROPS"], 0)
        self.assertEqual(report["HIDDEN_SET_DROPS"], 0)
        self.assertTrue(report["pass"])

    def test_domain_verdict_links_zero_sets_to_zero_complete_units(self):
        artifacts = self.m.build_audit_artifacts(self.gov, independently_verified=False)
        verdict = artifacts["domain_verdict_report.json"]
        self.assertEqual(verdict["DOMAIN_VERDICT"], "NOT_EVALUABLE_NO_COMPLETE_UNITS")
        self.assertEqual(verdict["CAUSE_CODE"], "ZERO_COMPLETE_UNITS_DUE_TO_MISSING_REQUIRED_ES_FIELDS")
        self.assertFalse(verdict["complete_explanations_claimed_non_rival"])

    def test_no_rematerialization_or_engine_imports(self):
        forbidden = ("vesta_sds3_u5_es_aware_materialization", "vesta_sds3_es4", "vesta_sds3_es2",
                     "finite_domain", "mindiff", "vesta_sds2_support_discrimination_mechanism")
        for path in (SCRIPT, AUDITOR):
            self.assertFalse(any(fragment in name for fragment in forbidden for name in imports_in(path)))

    def test_fences_and_authorizations_remain_false(self):
        self.assertFalse(any(self.gov["audit_contract"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertFalse(self.gov["parallel_fence"]["hi1_artifacts_consumed"])

    def test_artifacts_are_deterministic(self):
        a = self.m.build_audit_artifacts(self.gov, independently_verified=False)
        b = self.m.build_audit_artifacts(self.gov, independently_verified=False)
        self.assertEqual(a, b)

    def test_write_scope_is_new_audit_directory_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "audit"
            artifacts = self.m.build_audit_artifacts(self.gov, independently_verified=False)
            self.m.write_audit_artifacts(target, artifacts)
            self.assertTrue((target / "domain_verdict_report.json").is_file())
            self.assertEqual(len(list(target.iterdir())), len(artifacts))


if __name__ == "__main__":
    unittest.main()
