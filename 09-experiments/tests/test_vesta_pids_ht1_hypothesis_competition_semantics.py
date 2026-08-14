from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_ht1_hypothesis_competition_semantics_compiler.py"
SPEC = importlib.util.spec_from_file_location("ht1_compiler", MODULE)
HT1 = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HT1)


class HT1SemanticsTests(unittest.TestCase):
    def setUp(self):
        self.exclusive = HT1.synthetic_slot("S1", "ARTIFACT_CREATOR", "EXACTLY_ONE", authority=True)
        self.multi = HT1.synthetic_slot("S2", "IMPACT_CAUSE", "MULTI_ALLOWED", authority=True)
        self.unknown = HT1.synthetic_slot("S3", "ARTIFACT_CREATOR", "UNKNOWN", authority=False)
        self.h1 = HT1.synthetic_hypothesis("H1", self.exclusive, "actor-A")
        self.h2 = HT1.synthetic_hypothesis("H2", self.exclusive, "actor-B")

    def test_t1_entry_pin_mismatch_fails_closed(self):
        self.assertEqual(HT1.entry_pin_gate(False), "FAIL_ENTRY_PIN_MISMATCH")

    def test_t2_hi4_gate_must_match(self):
        self.assertFalse(HT1.hi4_gate_valid("BLOCKED"))

    def test_t3_track_n_state_import_rejected(self):
        h = dict(self.h1, track_n_private_state_imported=True)
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INVALID")

    def test_t4_unknown_question_not_silently_other(self):
        self.assertFalse(HT1.validate_question_type("UNKNOWN_X", None))

    def test_t5_other_declared_requires_extension(self):
        self.assertFalse(HT1.validate_question_type("OTHER_DECLARED", None))

    def test_t6_slot_key_excludes_score_metric_gt(self):
        self.assertFalse(HT1.slot_key_fields_allowed(["scope_id", "model_score"]))

    def test_t7_missing_authority_does_not_default_exclusive(self):
        self.assertFalse(HT1.validate_cardinality_authority("EXACTLY_ONE", None)["valid"])

    def test_t8_gt_cardinality_authority_rejected(self):
        a = HT1.synthetic_authority("GROUND_TRUTH_LABEL")
        self.assertFalse(HT1.validate_cardinality_authority("EXACTLY_ONE", a)["valid"])

    def test_t9_post_hoc_frequency_authority_rejected(self):
        a = HT1.synthetic_authority("OBSERVED_RUN_FREQUENCY")
        self.assertFalse(HT1.validate_cardinality_authority("AT_MOST_ONE", a)["valid"])

    def test_t10_missing_field_not_complete(self):
        h = dict(self.h1); h.pop("visibility_provenance")
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INCOMPLETE_FAIL_CLOSED")

    def test_t11_broken_continuity_not_complete(self):
        h = dict(self.h1, trace_continuity_valid=False)
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INCOMPLETE_FAIL_CLOSED")

    def test_t12_missing_lineage_not_complete(self):
        h = dict(self.h1, identity_lineage=None)
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INCOMPLETE_FAIL_CLOSED")

    def test_t13_gt_on_hypothesis_surface_invalid(self):
        h = dict(self.h1); h["visibility_provenance"] = {"ground_truth_visible": True, "evaluator_output_visible": False}
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INVALID")

    def test_t14_evaluator_output_on_surface_invalid(self):
        h = dict(self.h1); h["visibility_provenance"] = {"ground_truth_visible": False, "evaluator_output_visible": True}
        self.assertEqual(HT1.validate_hypothesis(h, self.exclusive)["status"], "INVALID")

    def test_t15_same_subgraph_not_same_hypothesis(self):
        h = dict(self.h2, selected_subgraph_ref=self.h1["selected_subgraph_ref"])
        self.assertNotEqual(HT1.hypothesis_hash(self.h1), HT1.hypothesis_hash(h))

    def test_t16_same_answer_signature_is_duplicate(self):
        h = dict(self.h2, canonical_answer_signature=self.h1["canonical_answer_signature"])
        self.assertEqual(HT1.classify_pair(self.h1, h, self.exclusive), "DUPLICATE_EQUIVALENT")

    def test_t17_exclusive_distinct_complete_answers_compete(self):
        self.assertEqual(HT1.classify_pair(self.h1, self.h2, self.exclusive), "COMPETING_EXCLUSIVE")

    def test_t18_multi_allowed_distinct_answers_compatible(self):
        a = HT1.synthetic_hypothesis("A", self.multi, "cause-A")
        b = HT1.synthetic_hypothesis("B", self.multi, "cause-B")
        self.assertEqual(HT1.classify_pair(a, b, self.multi), "COMPATIBLE_COEXISTENT")

    def test_t19_incomplete_pair_unresolved(self):
        h = dict(self.h2, completeness_status="INCOMPLETE_FAIL_CLOSED")
        self.assertEqual(HT1.classify_pair(self.h1, h, self.exclusive), "UNRESOLVED_INCOMPLETE")

    def test_t20_different_slots_not_competing(self):
        h = HT1.synthetic_hypothesis("H3", self.multi, "cause-A")
        self.assertNotEqual(HT1.classify_pair(self.h1, h, None), "COMPETING_EXCLUSIVE")

    def test_t21_same_seed_different_question_not_same_slot(self):
        a = HT1.synthetic_slot("A", "ENTRY_ORIGIN", "UNKNOWN", authority=False, seed="seed-1")
        b = HT1.synthetic_slot("B", "IMPACT_CAUSE", "UNKNOWN", authority=False, seed="seed-1")
        self.assertNotEqual(a["slot_key"], b["slot_key"])

    def test_t22_duplicates_not_two_competition_members(self):
        h = dict(self.h2, canonical_answer_signature=self.h1["canonical_answer_signature"])
        self.assertNotEqual(HT1.form_competition_set([self.h1, h], self.exclusive)["formation_status"], "FORMED")

    def test_t23_incomplete_not_admitted(self):
        h = dict(self.h2, completeness_status="INCOMPLETE_FAIL_CLOSED")
        self.assertNotEqual(HT1.form_competition_set([self.h1, h], self.exclusive)["formation_status"], "FORMED")

    def test_t24_unknown_cardinality_not_formed(self):
        a = HT1.synthetic_hypothesis("A", self.unknown, "actor-A")
        b = HT1.synthetic_hypothesis("B", self.unknown, "actor-B")
        self.assertEqual(HT1.form_competition_set([a, b], self.unknown)["formation_status"], "NOT_FORMED_UNKNOWN_CARDINALITY")

    def test_t25_multi_allowed_not_formed(self):
        a = HT1.synthetic_hypothesis("A", self.multi, "cause-A")
        b = HT1.synthetic_hypothesis("B", self.multi, "cause-B")
        self.assertEqual(HT1.form_competition_set([a, b], self.multi)["formation_status"], "NOT_FORMED_MULTI_ALLOWED")

    def test_t26_noncompeting_pair_rejected(self):
        h = HT1.synthetic_hypothesis("H3", self.multi, "cause-A")
        self.assertNotEqual(HT1.form_competition_set([self.h1, h], self.exclusive)["formation_status"], "FORMED")

    def test_t27_set_id_excludes_model_score(self):
        self.assertFalse(HT1.competition_id_fields_allowed(["slot_key", "model_score"]))

    def test_t28_one_primary_relation_only(self):
        result = HT1.classify_pair_record(self.h1, self.h2, self.exclusive)
        self.assertEqual(len(result["primary_relations"]), 1)

    def test_t29_precedence_is_frozen(self):
        self.assertEqual(HT1.relation_precedence_hash(), HT1.FROZEN_RELATION_PRECEDENCE_HASH)

    def test_t30_natural_record_access_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"natural_record_access": True}))

    def test_t31_track_f_implementation_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"track_f_implementation": True}))

    def test_t32_vesta_policy_implementation_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"vesta_policy_implementation": True}))

    def test_t33_ha1_hm1_artifact_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"ha1_implementation": True}))

    def test_t34_superiority_output_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"superiority_output": True}))

    def test_t35_u5_reuse_rejected(self):
        self.assertFalse(HT1.forbidden_activity_gate({"u5_reuse": True}))

    def test_t36_no_auto_authorization(self):
        self.assertFalse(HT1.downstream_authorization_gate({"HT2": True}))

    def test_t37_verifier_cannot_import_compiler(self):
        self.assertFalse(HT1.verifier_import_gate(["vesta_pids_ht1_hypothesis_competition_semantics_compiler"]))

    def test_t38_replay_mismatch_fails(self):
        self.assertEqual(HT1.replay_gate("a", "b"), "MISMATCH")

    def test_t39_all_ten_fixtures_match_expected(self):
        report = HT1.run_synthetic_fixtures()
        self.assertEqual(report["passed"], 10)

    def test_t40_classifier_symmetric_and_order_deterministic(self):
        self.assertEqual(HT1.classify_pair(self.h1, self.h2, self.exclusive), HT1.classify_pair(self.h2, self.h1, self.exclusive))
        self.assertEqual(HT1.canonical_pair_order(self.h1, self.h2), HT1.canonical_pair_order(self.h2, self.h1))


if __name__ == "__main__":
    unittest.main()
