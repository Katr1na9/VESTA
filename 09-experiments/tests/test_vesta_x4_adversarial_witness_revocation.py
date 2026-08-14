import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "09-experiments/scripts/vesta_x4_adversarial_witness_revocation.py"
SPEC = importlib.util.spec_from_file_location("vesta_x4", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class VestaX4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gov = MODULE.load_json(MODULE.GOVERNANCE)
        cls.units = MODULE.build_baseline_units(cls.gov)

    def test_registered_matrix_is_exactly_eleven(self):
        self.assertEqual(11, len(self.gov["attacks"]))
        self.assertEqual(11, len(set(self.gov["attacks"])))

    def test_at_least_three_legal_baselines(self):
        self.assertGreaterEqual(len(self.units), 3)
        self.assertTrue(all(x["baseline_status"] == "AUTHORIZED" for x in self.units))
        self.assertTrue(all(x["authorized_exclusion_count_baseline"] >= 1 for x in self.units))

    def test_all_pins_match(self):
        report = MODULE.validate_pins(self.gov)
        self.assertEqual("MATCH", report["status"])

    def test_baseline_verifies_and_deletes(self):
        for unit in self.units:
            result = MODULE.verify_certificate(unit["certificate"], unit["verifier_policy"])
            self.assertEqual("ACCEPT", result["verifier_accept"])
            self.assertEqual("AUTHORIZED", result["authority_state_after"])
            self.assertEqual("DELETED", result["candidate_state"])

    def test_every_attack_rejects_and_restores(self):
        for unit in self.units:
            for attack_id in self.gov["attacks"]:
                case = MODULE.apply_attack(unit, attack_id)
                result = MODULE.verify_attack_case(case, unit["verifier_policy"])
                self.assertEqual("REJECT", result["verifier_accept"], (unit["unit_id"], attack_id, result))
                self.assertIn(result["authority_state_after"], {"REVOKED", "NOT_AUTHORIZED"})
                self.assertEqual("RESTORED_DELETED_CANDIDATES", result["decision_recovery"])

    def test_clean_restore_reauthorizes(self):
        for unit in self.units:
            recovered = MODULE.verify_certificate(unit["certificate"], unit["verifier_policy"])
            self.assertEqual("ACCEPT", recovered["verifier_accept"])
            self.assertEqual("DELETED", recovered["candidate_state"])

    def test_mutation_and_truncation_are_independent_verifier_cases(self):
        for attack_id in ("A-VERIFIER-TRUNCATE", "A-ISSUER-MUTATION"):
            case = MODULE.apply_attack(self.units[0], attack_id)
            self.assertTrue(case["independent_verifier"])
            self.assertEqual("ACCEPT", case["issuer_claim"])
            self.assertEqual("REJECT", MODULE.verify_attack_case(case, self.units[0]["verifier_policy"])["verifier_accept"])

    def test_no_effect_measurement_or_p31_substrate(self):
        self.assertTrue(self.gov["mechanism_only"])
        self.assertFalse(self.gov["effect_claimed"])
        self.assertFalse(self.gov["p31_substrate_consumed"])
        self.assertFalse(self.gov["x3_case_b_rewritten"])

    def test_dual_execution_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = MODULE.execute_run(root / "run1", self.gov)
            b = MODULE.execute_run(root / "run2", self.gov)
            self.assertEqual(MODULE.tree_digest(root / "run1"), MODULE.tree_digest(root / "run2"))
            self.assertEqual(a, b)

    def test_attack_coverage_is_n_by_eleven(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = MODULE.execute_run(Path(tmp) / "run", self.gov)
            self.assertEqual(len(self.units) * 11, result["attack_case_count"])
            self.assertEqual(0, result["unexpected_accept_count"])


if __name__ == "__main__":
    unittest.main()
