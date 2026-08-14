import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "09-experiments/scripts"))
from vesta_e4_truth_grounded_charter import OUT, GOV

def load(path): return json.loads(path.read_text(encoding="utf-8"))

class VestaE4CharterTests(unittest.TestCase):
    def test_freeze_and_no_execution(self):
        gov=load(GOV)
        self.assertFalse(gov["results_observed_before_freeze"])
        self.assertFalse(gov["formal_comparative_runs_authorized"])
        self.assertFalse(gov["formal_comparative_runs_executed"])
        self.assertFalse(load(OUT/"success_criterion.json")["comparative_claims_authorized"])

    def test_exact_trqs_and_tracks(self):
        trq=load(OUT/"trq_matrix.json")
        self.assertEqual({f"TRQ{i}" for i in range(1,7)}, {x["trq_id"] for x in trq["trqs"]})
        part=load(OUT/"naming_and_track_partition.json")
        self.assertEqual(8, part["tracks"]["E4-A"]["scientific_unit_count"])
        self.assertEqual(1, part["tracks"]["E4-B"]["independent_block_count"])
        self.assertFalse(part["cross_track_denominator_pooling_allowed"])

    def test_truth_firewall(self):
        access=load(OUT/"information_access_matrix.json")
        public=[x for x in access["rows"] if x["execution_surface"]=="PUBLIC_ANALYZER"]
        self.assertTrue(public)
        self.assertTrue(all(not x["e3c2_cell_labels"] for x in public))
        firewall=load(OUT/"evaluator_join_firewall.json")
        self.assertTrue(firewall["analyzer_seal_required_before_join"])
        self.assertFalse(firewall["evaluator_writeback"])

    def test_object_identity_is_out_of_scope(self):
        scope=load(OUT/"out_of_scope_register.json")
        self.assertIn("OBJECT_LEVEL_FALSE_COMPARABLE", scope["out_of_scope"])
        track_c=load(OUT/"track_c_protocol.json")
        self.assertEqual("EVENT_LOCATOR_ONLY", track_c["scope"])
        self.assertEqual("NOT_EVALUABLE", track_c["object_identity_accuracy"])

    def test_machine_rules_and_authority_truth_separation(self):
        rules=load(OUT/"claim_adjudication_rules.json")
        self.assertEqual("SUPPORTED", rules["SAFER_EXCLUSION_SEMANTICS"]["when_A4_lt_A3"])
        self.assertEqual("NOT_SUPPORTED", rules["SAFER_EXCLUSION_SEMANTICS"]["when_equal_fully_labeled"])
        self.assertTrue(rules["authority_truth_separation"]["true_conclusion_does_not_imply_authorized_declaration"])

    def test_lint_replay_pins(self):
        self.assertEqual("PASS", load(OUT/"lint_report.json")["status"])
        self.assertEqual("MATCH", load(OUT/"replay_report.json")["status"])
        self.assertEqual("MATCH", load(OUT/"pin_validation.json")["overall"])

if __name__ == "__main__": unittest.main()
