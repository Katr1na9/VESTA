import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_p33_selective_completeness_decision_effect_execution.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_p33_independent_verifier.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class P33EffectExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p33 = load_module(SCRIPT, "vesta_p33")

    def family(self):
        return {
            "alternatives": [
                {
                    "alternative_id": "B::PRESENT",
                    "query_value": "PRESENT",
                    "truth_predicate": "ALL_REGISTERED_SUPPORT_PRESENT",
                    "registered_support_ids": ["hot", "sealed"],
                },
                {
                    "alternative_id": "B::ABSENT",
                    "query_value": "ABSENT",
                    "truth_predicate": "ALL_REGISTERED_SUPPORT_ABSENT",
                    "registered_support_ids": ["hot", "sealed"],
                },
            ]
        }

    def test_primary_blocks_and_bounds_are_frozen(self):
        self.assertEqual(
            [
                "C04-darpa-e3-fivedirections",
                "C06-darpa-e3-cadets-0412",
                "C11-otrf-apt29-day1-scranton-nashua",
                "C12-witfoo-precinct6-f10c7270",
            ],
            self.p33.PRIMARY_BLOCKS,
        )
        self.assertEqual(0.25, self.p33.RETENTION_INFLATION_BOUND)
        self.assertEqual(3, self.p33.N_SUPPORT_REQUIRED)

    def test_a3_exact_zero_hit_semantics_retains_both_when_one_support_visible(self):
        rows = self.p33.derive_a3_decisions(self.family(), {"present_support_ids": ["sealed"]})
        self.assertEqual(["RETAIN", "RETAIN"], [row["decision"] for row in rows])
        self.assertFalse(any(row["authorized"] for row in rows))

    def test_a4_deletes_only_independently_authorized_absent_candidate(self):
        rows = self.p33.derive_a4_decisions(
            self.family(),
            {
                "verifier_judgment": "ACCEPT",
                "authority_state": "AUTHORIZED",
                "authorized_exclusion_candidate_ids": ["B::ABSENT"],
                "gamma_id": "B::GAMMA_UNSAT_SEALED",
            },
        )
        by_id = {row["alternative_id"]: row for row in rows}
        self.assertEqual("RETAIN", by_id["B::PRESENT"]["decision"])
        self.assertEqual("DELETE", by_id["B::ABSENT"]["decision"])
        self.assertTrue(by_id["B::ABSENT"]["authorized"])

    def test_a4_fail_closed_without_verifier_accept(self):
        rows = self.p33.derive_a4_decisions(
            self.family(),
            {
                "verifier_judgment": "REJECT",
                "authority_state": "NONE",
                "authorized_exclusion_candidate_ids": ["B::ABSENT"],
                "gamma_id": "B::GAMMA_UNSAT_SEALED",
            },
        )
        self.assertEqual(["RETAIN", "RETAIN"], [row["decision"] for row in rows])

    def test_metrics_and_trajectory_come_from_actual_sets(self):
        a3 = [
            {"alternative_id": "B::PRESENT", "decision": "RETAIN", "authorized": False},
            {"alternative_id": "B::ABSENT", "decision": "RETAIN", "authorized": False},
        ]
        a4 = [
            {"alternative_id": "B::PRESENT", "decision": "RETAIN", "authorized": False},
            {"alternative_id": "B::ABSENT", "decision": "DELETE", "authorized": True, "verifier_judgment": "ACCEPT"},
        ]
        labels = {"B::PRESENT": "SAT", "B::ABSENT": "UNSAT"}
        metrics = self.p33.compute_metric_vector(a3, a4, labels)
        self.assertEqual(0, metrics["unsafe_pruning_A3"])
        self.assertEqual(0, metrics["unsafe_pruning_A4"])
        self.assertEqual(1, metrics["authorized_exclusion_A4"])
        self.assertEqual(1, metrics["correctly_pruned_UNSAT_A4"])
        self.assertEqual(1, metrics["retained_SAT_A4"])
        self.assertEqual(-0.5, metrics["retention_inflation"])
        trajectory = self.p33.reconstruct_trajectory(a4)
        self.assertTrue(trajectory["partial_deletion_trajectory"])
        self.assertFalse(trajectory["retain_all_triviality"])
        self.assertFalse(trajectory["delete_all_triviality"])

    def test_strict_unsafe_reduction_is_required_for_supporting(self):
        metrics = {
            "unsafe_pruning_A3": 0,
            "unsafe_pruning_A4": 0,
            "authorized_exclusion_A4": 1,
            "correctly_pruned_UNSAT_A4": 1,
            "retained_SAT_A4": 1,
            "unauthorized_exclusion_A4": 0,
            "retention_inflation": -0.5,
            "partial_deletion_trajectory": True,
            "triviality_gate": False,
            "valid_GammaUNSAT_authority_preserved": True,
            "cross_scope_revocation": False,
            "cross_scope_restoration": False,
            "witness_splicing_accepted": False,
        }
        result = self.p33.compile_support_label(metrics)
        self.assertEqual("NONSUPPORTING", result["block_label"])
        self.assertFalse(result["predicate_results"]["unsafe_pruning_A4 < unsafe_pruning_A3"])

    def test_route_gate_and_claim_fences(self):
        self.assertEqual("PASS_NONTRIVIAL_SELECTIVE_EFFECT", self.p33.route_p33(3, 0, True, 0))
        self.assertEqual("PARTIAL_EFFECT", self.p33.route_p33(1, 0, True, 0))
        self.assertEqual("FAIL_NO_NONTRIVIAL_EFFECT", self.p33.route_p33(0, 0, True, 0))
        self.assertEqual("PARTIAL_EFFECT", self.p33.route_p33(3, 1, True, 0))
        self.assertFalse(self.p33.effect_credit("NONE", "NONE", False, False))
        self.assertFalse(self.p33.effect_credit("AUTHORIZED", "REVOKED", False, False))
        self.assertTrue(self.p33.effect_credit("AUTHORIZED", "AUTHORIZED", True, False))

    def test_independent_verifier_source_does_not_import_executor(self):
        source = VERIFIER.read_text(encoding="utf-8")
        self.assertNotIn("import vesta_p33_selective_completeness_decision_effect_execution", source)
        self.assertNotIn("from vesta_p33_selective_completeness_decision_effect_execution", source)


if __name__ == "__main__":
    unittest.main()
