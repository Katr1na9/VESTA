import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r41_compositional_authority_semantics.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r41", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VestaR41Tests(unittest.TestCase):
    def setUp(self):
        self.m = load_module()
        self.gov = json.loads((ROOT / self.m.GOV_REL).read_text(encoding="utf-8"))

    def test_freeze_only_and_zero_outcomes(self):
        self.assertTrue(self.gov["freeze_only"])
        self.assertFalse(self.gov["results_observed_before_freeze"])
        self.assertFalse(self.gov["hard_boundaries"]["COMPARATIVE_ARMS_EXECUTED"])
        self.assertFalse(self.gov["hard_boundaries"]["EFFECT_METRICS_COMPUTED"])

    def test_gamma_schema_is_per_scope_and_complete(self):
        schema = self.gov["gamma_schema"]
        required = set(schema["required"])
        self.assertEqual(required, {
            "gamma_id", "evidence_partition", "query_and_domain",
            "completeness_obligation", "witness_schema", "authority_state",
            "dependent_decisions",
        })
        self.assertEqual(schema["properties"]["authority_state"]["enum"], ["AUTHORIZED", "NONE", "REVOKED"])

    def test_authority_is_mapping_not_global_switch(self):
        mapping = self.gov["authority_mapping"]
        self.assertEqual(mapping["granularity"], "PER_GAMMA_MAPPING")
        self.assertFalse(mapping["global_authority_switch"])
        self.assertEqual(mapping["default_for_unverified_scope"], "NONE")

    def test_local_invalidation_preserves_unrelated_scope(self):
        states = {"gamma-sat": "AUTHORIZED", "gamma-unsat": "AUTHORIZED"}
        bindings = {"d-sat": ["gamma-sat"], "d-unsat": ["gamma-unsat"], "d-both": ["gamma-sat", "gamma-unsat"]}
        out = self.m.apply_invalidation(states, bindings, "gamma-sat")
        self.assertEqual(out["authority_after"], {"gamma-sat": "REVOKED", "gamma-unsat": "AUTHORIZED"})
        self.assertEqual(out["restored_decisions"], ["d-both", "d-sat"])
        self.assertEqual(out["preserved_decisions"], ["d-unsat"])
        self.assertFalse(out["global_retain_all"])

    def test_unknown_scope_invalidation_fails_closed(self):
        with self.assertRaises(KeyError):
            self.m.apply_invalidation({"g": "AUTHORIZED"}, {}, "missing")

    def test_r4_exit_criteria_complete_and_unclaimed(self):
        criteria = self.gov["exit_criteria"]
        self.assertEqual([row["id"] for row in criteria], [f"R4-E{i}" for i in range(1, 8)])
        self.assertEqual({row["id"] for row in criteria if row["critical"]}, {"R4-E3", "R4-E5", "R4-E6"})
        self.assertFalse(any(row["satisfied_in_r41"] for row in criteria))

    def test_antipattern_lint_detects_each_registered_pattern(self):
        for anti in self.gov["antipattern_registry"]:
            mutant = self.m.antipattern_fixture(anti)
            self.assertIn(anti, self.m.lint_semantics(mutant)["hits"])

    def test_frozen_charter_passes_antipattern_lint(self):
        bundle = self.m.build_freeze_bundle(self.gov)
        report = self.m.lint_semantics(bundle)
        self.assertEqual(report["hits"], [])
        self.assertEqual(report["status"], "PASS")

    def test_p31_is_not_r4_implementation(self):
        self.assertFalse(self.gov["p31_equals_r4"])
        self.assertFalse(self.gov["r4_implemented"])

    def test_parallel_results_are_forbidden_reads(self):
        for path in ["VESTA_R42/result.json", "VESTA_R43/result.json", "VESTA_R11/result.json"]:
            with self.assertRaises(ValueError):
                self.m.assert_allowed_read(path)

    def test_bundle_deterministic(self):
        a = self.m.build_freeze_bundle(self.gov)
        b = self.m.build_freeze_bundle(self.gov)
        self.assertEqual(self.m.canonical_bytes(a), self.m.canonical_bytes(b))


if __name__ == "__main__":
    unittest.main()
