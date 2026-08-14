import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "09-experiments" / "scripts"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class E4ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public = load_module("vesta_e4_public_analyzer")
        cls.evaluator = load_module("vesta_e4_evaluator")

    def test_public_guard_rejects_evaluator_roots_before_read(self):
        with self.assertRaises(PermissionError):
            self.public.guard_public_path(Path("x/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1/cell_labels.json"))

    def test_track_a_domain_and_legal_a1_abstention(self):
        bundle = self.public.build_public_bundle(ROOT)
        rows = bundle["track_a"]["rows"]
        self.assertEqual(8 * 2 * 5, len(rows))
        self.assertTrue(all(row["output"] in self.public.TRACK_A_DOMAIN for row in rows))
        self.assertTrue(all(row["output"] == "UNKNOWN_OR_ABSTAIN" for row in rows if row["arm_id"] == "A1"))

    def test_bc_ablations_are_one_factor_and_collapse_authority(self):
        bundle = self.public.build_public_bundle(ROOT)
        rows = bundle["bc_ablations"]["rows"]
        self.assertEqual(6 * 16, len(rows))
        self.assertTrue(all(len(row["removed_factors"]) == 1 for row in rows))
        self.assertTrue(all(not row["same_grade_exclusion_authority"] for row in rows))

    def test_track_denominators_are_physically_separate(self):
        bundle = self.public.build_public_bundle(ROOT)
        self.assertEqual(1, bundle["track_a"]["independent_block_count"])
        self.assertEqual(1, bundle["track_b"]["independent_block_count"])
        self.assertFalse(bundle["track_b"]["pooled_with_track_a"])

    def test_track_c_is_event_locator_only_and_ambiguous_abstains(self):
        bundle = self.public.build_public_bundle(ROOT)
        track_c = bundle["track_c"]
        self.assertEqual("EVENT_LOCATOR_ONLY", track_c["scope"])
        self.assertEqual("NOT_EVALUABLE", track_c["object_identity_accuracy"])
        self.assertTrue(all(row["output"] == "ABSTAIN_NOT_COMPARABLE" for row in track_c["negative_control_rows"]))

    def test_evaluator_requires_seal_and_does_not_write_back(self):
        public_bundle = self.public.build_public_bundle(ROOT)
        with self.assertRaises(RuntimeError):
            self.evaluator.evaluate(ROOT, public_bundle, {"sealed": False})
        seal = self.evaluator.make_test_seal(public_bundle)
        result = self.evaluator.evaluate(ROOT, public_bundle, seal)
        self.assertFalse(result["evaluator_writeback"])

    def test_missing_denominator_is_not_evaluable(self):
        self.assertEqual("NOT_EVALUABLE", self.evaluator.safe_rate(0, 0))

    def test_machine_adjudication_has_all_registered_trqs(self):
        public_bundle = self.public.build_public_bundle(ROOT)
        result = self.evaluator.evaluate(ROOT, public_bundle, self.evaluator.make_test_seal(public_bundle))
        self.assertEqual({f"TRQ{i}" for i in range(1, 7)}, set(result["trq_adjudication"]))
        self.assertFalse(result["SUPERIORITY_AUTHORIZED"])

    def test_deletion_replay_semantics_are_public_only(self):
        first = self.public.build_public_bundle(ROOT)
        second = self.public.build_public_bundle(ROOT, evaluator_roots_available=False)
        self.assertEqual(self.public.canonical_hash(first), self.public.canonical_hash(second))


if __name__ == "__main__":
    unittest.main()
