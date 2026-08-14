import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_p32_selective_completeness_decision_effect_charter.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_p32", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class P32CharterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p32 = load_module()

    def synthetic_metrics(self):
        return {
            "fixture_class": "SYNTHETIC_UNIT_TEST_ONLY",
            "all_candidates": 4,
            "deleted_A4": 2,
            "retained_A4": 2,
            "retained_A3": 1,
            "retained_SAT_A4": 1,
            "correctly_pruned_UNSAT_A4": 1,
            "unsafe_pruning_A3": 1,
            "unsafe_pruning_A4": 0,
            "authorized_exclusion_A4": 1,
            "unauthorized_exclusion_A4": 0,
            "valid_gamma_unsat_authority_preserved": True,
            "cross_scope_revocation": False,
            "cross_scope_restoration": False,
            "witness_splicing_accepted": False,
        }

    def test_primary_is_exactly_four_frozen_blocks(self):
        governance = self.p32.load(self.p32.GOVERNANCE)
        self.assertEqual(self.p32.PRIMARY_BLOCKS, governance["primary_blocks"])
        self.assertEqual(4, len(governance["primary_blocks"]))

    def test_retention_inflation_formula_continues_x3(self):
        self.assertEqual(0.25, self.p32.retention_inflation(2, 1, 4))
        self.assertEqual(0.0, self.p32.retention_inflation(1, 1, 0))

    def test_trajectory_requires_partial_delete_sat_retained_unsat_pruned(self):
        trajectory = self.p32.compile_trajectory(self.synthetic_metrics())
        self.assertTrue(trajectory["partial_deletion_trajectory"])
        self.assertFalse(trajectory["delete_all_triviality"])
        self.assertFalse(trajectory["retain_all_triviality"])
        bad = self.synthetic_metrics()
        bad["deleted_A4"] = 0
        bad["retained_A4"] = 4
        self.assertFalse(self.p32.compile_trajectory(bad)["partial_deletion_trajectory"])

    def test_support_compiler_requires_all_safety_utility_and_locality(self):
        result = self.p32.compile_support_predicates(self.synthetic_metrics(), 0.25)
        self.assertTrue(result["supporting_block"])
        bad = self.synthetic_metrics()
        bad["unauthorized_exclusion_A4"] = 1
        self.assertFalse(self.p32.compile_support_predicates(bad, 0.25)["supporting_block"])

    def test_zero_authorized_exclusion_is_trivial_even_if_unsafe_is_zero(self):
        bad = self.synthetic_metrics()
        bad["authorized_exclusion_A4"] = 0
        bad["correctly_pruned_UNSAT_A4"] = 0
        result = self.p32.compile_support_predicates(bad, 0.25)
        self.assertTrue(result["triviality_gate"])
        self.assertFalse(result["supporting_block"])

    def test_global_engine_constant_cannot_supply_trajectory_evidence(self):
        bad = self.synthetic_metrics()
        bad["global_retain_all_engine_constant_used_as_evidence"] = True
        result = self.p32.compile_support_predicates(bad, 0.25)
        self.assertFalse(result["supporting_block"])

    def test_none_to_none_is_excluded_from_effect(self):
        self.assertFalse(self.p32.effect_credit("NONE", "NONE", "GAMMA_SAT"))
        self.assertFalse(self.p32.effect_credit("AUTHORIZED", "REVOKED", "GAMMA_UNSAT"))
        self.assertTrue(self.p32.effect_credit("AUTHORIZED", "AUTHORIZED", "GAMMA_UNSAT", authorized_unsat_deletion=True))

    def test_future_route_requires_three_supporting_blocks_and_zero_unauthorized(self):
        self.assertEqual("PASS_NONTRIVIAL_SELECTIVE_EFFECT", self.p32.route_p33(3, 0, True))
        self.assertEqual("PARTIAL_EFFECT", self.p32.route_p33(1, 0, True))
        self.assertEqual("FAIL_NO_NONTRIVIAL_EFFECT", self.p32.route_p33(3, 1, True))

    def test_charter_lint_rejects_execution_or_nonprimary_pooling(self):
        bundle = self.p32.build_charter_bundle(self.p32.load(self.p32.GOVERNANCE))
        self.assertEqual([], self.p32.lint_charter(bundle))
        bundle["zero_execution_audit"]["EXECUTION_PERFORMED"] = True
        self.assertIn("EXECUTION_PERFORMED", self.p32.lint_charter(bundle))

    def test_no_effect_execution_api(self):
        self.assertFalse(hasattr(self.p32, "execute_a3"))
        self.assertFalse(hasattr(self.p32, "execute_a4"))
        self.assertFalse(hasattr(self.p32, "compute_primary_effect_outcomes"))
        self.assertFalse(hasattr(self.p32, "authorize_p33"))


if __name__ == "__main__":
    unittest.main()
