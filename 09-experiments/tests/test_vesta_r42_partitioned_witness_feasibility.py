import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_r42_partitioned_witness_feasibility.py"


def load_module():
    spec = importlib.util.spec_from_file_location("vesta_r42", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class R42Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r42 = load_module()

    def contract(self):
        return {
            "block_id": "B",
            "QUALIFYING_SELECTIVE_BLOCK": True,
            "mask_operator": "M_RETENTION_SHARD_SELECTIVE_LOSS",
            "phi_sat": {"scope_id": "HOT_SUPPORT_SCOPE", "scope_members": ["h"], "scope_contract_hash": "a" * 64, "claim": "ALL_HOT_SCOPE_SUPPORT_PRESENT"},
            "phi_unsat": {"scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE", "scope_members": ["s"], "scope_contract_hash": "b" * 64, "claim": "ALL_SEALED_SCOPE_SUPPORT_ABSENT"},
            "sealed_completeness_surface": {"finite_domain": True, "closure_commitment": "c" * 64, "returned_set_commitment": "d" * 64},
            "registered_support_ids": ["h", "s"],
            "world_present_ids": ["h", "s", "x"],
            "masked_e_present_ids": ["s", "x"],
            "source_family_sha256": "e" * 64,
            "source_world_sha256": "f" * 64,
        }

    def test_selective_loss_removes_hot_and_preserves_sealed(self):
        view = self.r42.materialize_selective_view(self.contract(), {"present_support_ids": ["h", "s", "x"]})
        self.assertEqual(["s", "x"], view["present_support_ids"])
        self.assertEqual(["h"], view["removed_support_ids"])
        self.assertTrue(view["sealed_scope_preserved"])
        self.assertFalse(view["selection_used_content"])

    def test_gamma_registry_uses_disjoint_contracts_and_witnesses(self):
        view = self.r42.materialize_selective_view(self.contract(), {"present_support_ids": ["h", "s", "x"]})
        registry = self.r42.build_gamma_registry(self.contract(), view)
        sat, unsat = registry["gammas"]
        self.assertNotEqual(sat["evidence_partition"]["partition_id"], unsat["evidence_partition"]["partition_id"])
        self.assertNotEqual(sat["witness_schema"]["witness_commitment_sha256"], unsat["witness_schema"]["witness_commitment_sha256"])
        self.assertEqual(set(), set(sat["query_and_domain"]["members"]) & set(unsat["query_and_domain"]["members"]))

    def test_local_invalidation_preserves_unrelated_authority(self):
        result = self.r42.apply_local_invalidation(
            {"g-sat": "NONE", "g-unsat": "AUTHORIZED"},
            {"delete-sat": ["g-sat"], "delete-unsat": ["g-unsat"]},
            "g-sat",
        )
        self.assertEqual("AUTHORIZED", result["authority_after"]["g-unsat"])
        self.assertEqual(["delete-sat"], result["restored_decisions"])
        self.assertEqual(["delete-unsat"], result["preserved_decisions"])
        self.assertFalse(result["global_retain_all"])

    def test_exit_battery_requires_all_critical_criteria(self):
        evidence = {f"R4-E{i}": True for i in range(1, 8)}
        self.assertEqual("R42_PASS", self.r42.label_block(evidence, True))
        evidence["R4-E5"] = False
        self.assertEqual("R42_FAIL", self.r42.label_block(evidence, True))

    def test_missing_verifier_path_fails_not_not_evaluable(self):
        evidence = {f"R4-E{i}": True for i in range(1, 8)}
        self.assertEqual("R42_FAIL", self.r42.label_block(evidence, False))

    def test_route_gate(self):
        self.assertEqual("PASS_READY_FOR_R43", self.r42.route_gate(3))
        self.assertEqual("PARTIAL", self.r42.route_gate(1))
        self.assertEqual("FAIL_R4_NOT_FEASIBLE_ON_P31_SUBSTRATE", self.r42.route_gate(0))

    def test_antipattern_lint_rejects_global_switch(self):
        bad = {"global_authority_switch": True, "shared_single_bc": False, "cascade_revoke_all": False, "witness_splice": False, "p31_claimed_as_implementation": False}
        self.assertIn("GLOBAL_SWITCH_DISGUISED_AS_MULTI_LABEL", self.r42.lint_antipatterns(bad)["hits"])

    def test_hard_boundaries_have_no_effect_api(self):
        self.assertFalse(hasattr(self.r42, "run_a3_a4"))
        self.assertFalse(hasattr(self.r42, "compute_unsafe_pruning"))
        self.assertFalse(hasattr(self.r42, "authorize_p32"))


if __name__ == "__main__":
    unittest.main()
