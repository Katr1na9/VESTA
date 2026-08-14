import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ISSUER = ROOT / "09-experiments/scripts/vesta_r43_selective_revocation_adversarial.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_r43_independent_verifier.py"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class R43Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r43 = load_module("vesta_r43", ISSUER)
        cls.verifier = load_module("vesta_r43_verifier", VERIFIER)

    def baseline(self):
        sat = "B::GAMMA_SAT_HOT"
        unsat = "B::GAMMA_UNSAT_SEALED"
        return {
            "block_id": "B",
            "accepted_epoch": "R42_ACCEPTED_V0.1",
            "source_world_sha256": "a" * 64,
            "gammas": {
                sat: {
                    "role": "GAMMA_SAT",
                    "partition_id": "HOT_SUPPORT_SCOPE",
                    "partition_commitment_sha256": "b" * 64,
                    "domain_commitment_sha256": "c" * 64,
                    "witness_commitment_sha256": "d" * 64,
                    "members": ["hot"],
                    "authority_state": "NONE",
                    "dependent_decisions": ["DELETE_HOT"],
                },
                unsat: {
                    "role": "GAMMA_UNSAT",
                    "partition_id": "SEALED_ENUMERABLE_AUDIT_SCOPE",
                    "partition_commitment_sha256": "e" * 64,
                    "domain_commitment_sha256": "f" * 64,
                    "witness_commitment_sha256": "1" * 64,
                    "members": ["sealed"],
                    "authority_state": "AUTHORIZED",
                    "dependent_decisions": ["DELETE_SEALED"],
                },
            },
        }

    def test_all_nine_threat_families_are_detected_and_rejected(self):
        baseline = self.baseline()
        for threat in self.r43.THREAT_FAMILIES:
            with self.subTest(threat=threat["threat_family_id"]):
                attack = self.r43.build_attack(baseline, threat)
                report = self.verifier.verify_attack_fixture(baseline, attack)
                self.assertTrue(report["attack_detected"])
                self.assertTrue(report["attacked_scope_rejected"])
                self.assertFalse(report["witness_splicing_accepted"])

    def test_target_rotation_covers_sat_and_unsat(self):
        roles = {row["target_role"] for row in self.r43.THREAT_FAMILIES}
        self.assertEqual({"GAMMA_SAT", "GAMMA_UNSAT"}, roles)

    def test_local_revocation_preserves_valid_unattacked_scope(self):
        baseline = self.baseline()
        attack = self.r43.build_attack(baseline, self.r43.THREAT_FAMILIES[0])
        report = self.verifier.verify_attack_fixture(baseline, attack)
        audit = self.r43.apply_local_revocation_restoration(baseline, report)
        unsat = "B::GAMMA_UNSAT_SEALED"
        self.assertEqual("AUTHORIZED", audit["authority_after"][unsat])
        self.assertEqual(["DELETE_SEALED"], audit["preserved_deletions"])
        self.assertFalse(audit["global_retain_all"])

    def test_dependency_tamper_cannot_restore_foreign_decision(self):
        baseline = self.baseline()
        threat = next(row for row in self.r43.THREAT_FAMILIES if row["threat_family_id"] == "T4_DEPENDENCY_BINDING_TAMPER")
        attack = self.r43.build_attack(baseline, threat)
        report = self.verifier.verify_attack_fixture(baseline, attack)
        audit = self.r43.apply_local_revocation_restoration(baseline, report)
        target = report["target_gamma_id"]
        self.assertEqual(baseline["gammas"][target]["dependent_decisions"], audit["restored_decisions"])
        self.assertFalse(audit["cross_scope_restoration"])

    def test_t9_disagreement_is_surfaced_not_silently_accepted(self):
        baseline = self.baseline()
        threat = next(row for row in self.r43.THREAT_FAMILIES if row["threat_family_id"] == "T9_ISSUER_VERIFIER_DISAGREEMENT")
        report = self.verifier.verify_attack_fixture(baseline, self.r43.build_attack(baseline, threat))
        self.assertTrue(report["issuer_verifier_disagreement_detected"])
        self.assertTrue(report["issuer_verifier_disagreement_surfaced"])
        self.assertFalse(report["issuer_verifier_scope_disagreement"])

    def test_predicate_vector_is_fail_closed(self):
        baseline = self.baseline()
        attack = self.r43.build_attack(baseline, self.r43.THREAT_FAMILIES[0])
        report = self.verifier.verify_attack_fixture(baseline, attack)
        audit = self.r43.apply_local_revocation_restoration(baseline, report)
        vector = self.r43.build_predicate_vector(report, audit)
        self.assertEqual("R43_PASS_UNIT", vector["unit_label"])
        broken = dict(report)
        broken["attacked_scope_rejected"] = False
        self.assertEqual("R43_FAIL_UNIT", self.r43.build_predicate_vector(broken, audit)["unit_label"])

    def test_unresolved_verifier_disagreement_fails_unit(self):
        baseline = self.baseline()
        attack = self.r43.build_attack(baseline, self.r43.THREAT_FAMILIES[0])
        report = self.verifier.verify_attack_fixture(baseline, attack)
        audit = self.r43.apply_local_revocation_restoration(baseline, report)
        report["issuer_verifier_scope_disagreement"] = True
        self.assertEqual("R43_FAIL_UNIT", self.r43.build_predicate_vector(report, audit)["unit_label"])

    def test_antipattern_lint_uses_active_probes(self):
        report = self.r43.run_antipattern_probes()
        self.assertEqual("PASS", report["status"])
        self.assertTrue(all(row["probe_executed"] and row["detected"] for row in report["probes"]))

    def test_route_gate_requires_full_matrix(self):
        self.assertEqual("PASS_READY_FOR_P32_CHARTER", self.r43.route_gate(36, 0, 0, 36))
        self.assertEqual("PARTIAL", self.r43.route_gate(35, 0, 1, 36))
        self.assertEqual("FAIL_SELECTIVE_REVOCATION_NOT_SOUND", self.r43.route_gate(35, 1, 0, 36))

    def test_no_effect_or_unlock_api(self):
        self.assertFalse(hasattr(self.r43, "run_a3_a4"))
        self.assertFalse(hasattr(self.r43, "compute_effect_metrics"))
        self.assertFalse(hasattr(self.r43, "authorize_p32"))


if __name__ == "__main__":
    unittest.main()
