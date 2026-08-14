import ast
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_materialization.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_sds3_u5_es_aware_materialization_independent_verifier.py"
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-materialization-v0.1.json"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_sds3_u5_es_mat", SCRIPT)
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


class SDS3U5ESAwareMaterializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_module()
        cls.gov = json.loads(GOV.read_text(encoding="utf-8"))

    def test_all_entry_pins_match(self):
        report = self.m.validate_pins(self.gov)
        self.assertTrue(report["all_match"])
        self.assertEqual(report["pin_count"], 29)

    def test_natural_specs_use_only_u5_sealed_rows_and_annotations(self):
        specs = self.m.build_natural_specs(self.gov)
        self.assertEqual(len(specs), 4)
        self.assertTrue(all(row["source_class"] == "SEALED_PUBLIC_EVENT_BYTES" for row in specs))
        self.assertTrue(all(row["fixture_id"].startswith("U5-NATURAL-") for row in specs))
        self.assertTrue(all(not row["requested_silent_defaults"] for row in specs))
        self.assertTrue(all(row["source_unit_id"] == "SDS3U5-ESAWARE-CTRL-BLOCK-0001" for row in specs))

    def test_frozen_es4_and_es2_fail_closed_without_defaults(self):
        result = self.m.materialize_once(self.gov)
        self.assertEqual(result["n_inputs"], 4)
        self.assertEqual(len(result["generated_candidates"]), 0)
        self.assertEqual(len(result["incompleteness_records"]), 4)
        self.assertTrue(all(row["status"] == "INCOMPLETE_FAIL_CLOSED" for row in result["incompleteness_records"]))
        self.assertEqual(result["silent_defaults_used"], 0)

    def test_count_ledger_accounts_every_input_and_all_drops(self):
        result = self.m.materialize_once(self.gov)
        ledger = self.m.build_count_ledger(result)
        self.assertEqual(ledger["N_ES_AWARE_CANDIDATES"], 0)
        self.assertEqual(ledger["N_COMPLETE_EXPLANATION_UNITS"], 0)
        self.assertEqual(ledger["N_INCOMPLETE_FAIL_CLOSED"], 4)
        self.assertEqual(ledger["HIDDEN_CANDIDATE_DROPS"], 0)
        self.assertEqual(ledger["HIDDEN_RELATION_DROPS"], 0)
        self.assertEqual(ledger["HIDDEN_SET_DROPS"], 0)
        self.assertEqual(ledger["N_INPUTS_ACCOUNTED"], 4)

    def test_branch_hint_is_narrow_negative_for_zero_complete_units(self):
        result = self.m.materialize_once(self.gov)
        self.assertEqual(self.m.branch_hint(self.m.build_count_ledger(result)), "U5_ES_NARROW_NEGATIVE_NO_COMPLETE_UNITS")

    def test_empty_relations_and_sets_are_explicit_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.m.materialize_once(self.gov)
            self.m.write_materialized(Path(tmp), self.m.build_artifacts(self.gov, result, verified=False))
            self.assertTrue((Path(tmp) / "generated_es_aware_candidates.jsonl").is_file())
            self.assertTrue((Path(tmp) / "explanation_units.jsonl").is_file())
            self.assertTrue((Path(tmp) / "inter_unit_relations.jsonl").is_file())
            self.assertTrue((Path(tmp) / "competition_sets.jsonl").is_file())
            self.assertEqual((Path(tmp) / "competition_sets.jsonl").read_bytes(), b"")

    def test_all_fences_and_authorizations_are_false(self):
        self.assertFalse(any(self.gov["fences"].values()))
        self.assertFalse(any(self.gov["authorization"].values()))
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["materialization_outcomes_observed_before_freeze"])

    def test_frozen_tools_are_not_imported_by_name_or_retuned(self):
        forbidden = ("vesta_sds3_u5_es_aware_materialization", "finite_domain", "mindiff",
                     "vesta_sds2_support_discrimination_mechanism")
        self.assertFalse(any(fragment in name for fragment in forbidden for name in imports_in(VERIFIER)))
        self.assertFalse(any(fragment in name for fragment in forbidden[1:] for name in imports_in(SCRIPT)))

    def test_provenance_vacuity_is_explicit_not_claimed_nonzero(self):
        result = self.m.materialize_once(self.gov)
        report = self.m.build_provenance_report(result)
        self.assertEqual(report["N_COMPLETE_UNITS_CHECKED"], 0)
        self.assertTrue(report["FIELD_PROVENANCE_RECOMPUTE_MATCH"])
        self.assertEqual(report["interpretation"], "VACUOUS_TRUE_ZERO_COMPLETE_UNITS")

    def test_raw_and_stack_are_never_written(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("U4_POST_T0", source)
        self.assertNotIn("U3_POST_RI", source)
        self.assertNotIn("write_bytes(raw", source)
        self.assertNotIn("write_text(raw", source)


if __name__ == "__main__":
    unittest.main()
