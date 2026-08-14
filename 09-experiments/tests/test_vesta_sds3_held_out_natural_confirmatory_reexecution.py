import importlib.util, json, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SCRIPT=ROOT/"09-experiments/scripts/vesta_sds3_held_out_natural_confirmatory_reexecution.py"
GOV=ROOT/"09-experiments/governance/gate2-vesta-sds3-held-out-natural-confirmatory-reexecution-v0.1.json"

def load_module():
 spec=importlib.util.spec_from_file_location("vesta_sds3_reexec",SCRIPT);m=importlib.util.module_from_spec(spec);assert spec and spec.loader;sys.modules[spec.name]=m;spec.loader.exec_module(m);return m

class SDS3ReexecutionTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=load_module();cls.gov=json.loads(GOV.read_text(encoding="utf-8"));cls.inputs=cls.m.load_qualified_inputs(cls.gov)

 def test_governance_frozen_before_scoring(self):
  self.assertFalse(self.gov["results_observed_before_freeze"]);self.assertEqual(self.gov["denominator"]["unit_ids"],["SDS3U2-CTRL-BLOCK-0001"]);self.assertTrue(self.gov["natural_solving_protocol"]["sat_before_not_equal_registered_count_by_fiat"])

 def test_all_entry_and_nested_pins_match(self):
  r=self.m.validate_pins(self.gov);self.assertTrue(r["all_match"]);self.assertEqual(r["direct_pin_count"],18);self.assertEqual(r["qr_manifest_pin_count"],26);self.assertEqual(r["q2_manifest_pin_count"],27);self.assertEqual(r["qr_nested_pin_count"],309);self.assertEqual(r["q2_nested_pin_count"],270)

 def test_qualified_inputs_are_unchanged(self):
  i=self.inputs;self.assertEqual(i["domain"]["n_materialized_candidates"],11);self.assertEqual(i["domain"]["domain_hash"],"f2c42326234e0f4deb935f97b8a895469a0d0081f90de507de4246cf0a796a46");self.assertEqual(len(i["bindings"]["bindings"]),4);self.assertTrue(i["identity_integrity"])

 def test_sat_before_is_solved_from_obligations(self):
  r=self.m.solve_sat_before(self.gov,self.inputs);self.assertEqual(r["SAT_BEFORE"],len(r["sat_before_candidates"]));self.assertTrue(all(x["status"] in {"SAT","UNSAT","UNKNOWN"} for x in r["candidate_solver_rows"]));self.assertTrue(all("obligation_proofs" in x for x in r["candidate_solver_rows"]));self.assertFalse(r["registered_count_used_as_sat_by_fiat"])

 def test_l0_l2_use_frozen_engine_and_forbid_c3(self):
  r=self.m.evaluate_natural_channels(self.gov,self.inputs);self.assertEqual([x["channel"] for x in r["applicability"]],["C2","C1","C4","C3"]);self.assertEqual(r["applicability"][-1]["applicability"],"FORBIDDEN_NO_EFFECT");self.assertTrue(all(x["channel"]!="C3" for x in r["audit_chains"]));self.assertTrue(all(x["channel"]!="C3" for x in r["verified_exclusions"]));self.assertTrue(r["frozen_engine_invoked"]);self.assertTrue(r["frozen_verifier_invoked"])

 def test_card_shrink_is_only_cardinality_delta(self):
  before=self.m.solve_sat_before(self.gov,self.inputs);channels=self.m.evaluate_natural_channels(self.gov,self.inputs);r=self.m.adjudicate_effect(self.gov,before,channels);self.assertEqual(r["card"]["CARD_SHRINK"],r["sat"]["SAT_AFTER"]<r["sat"]["SAT_BEFORE"]);self.assertEqual(r["unique"]["UNIQUE_CANDIDATE"],r["sat"]["SAT_AFTER"]==1);self.assertFalse(r["card"]["applicability_or_rule_fire_substituted_for_card_shrink"])

 def test_stop_and_authorizations_fail_closed(self):
  before=self.m.solve_sat_before(self.gov,self.inputs);channels=self.m.evaluate_natural_channels(self.gov,self.inputs);r=self.m.adjudicate_effect(self.gov,before,channels);self.assertFalse(r["stop"]["CERTIFIED_STOP_ISSUED"]);self.assertFalse(r["gate"]["R13_AUTHORIZED_BY_THIS_RESULT"]);self.assertFalse(r["gate"]["R30_AUTHORIZED_BY_THIS_RESULT"]);self.assertFalse(r["gate"]["SUPERIORITY_AUTHORIZED"])

 def test_exactly_one_primary_scenario(self):
  before=self.m.solve_sat_before(self.gov,self.inputs);channels=self.m.evaluate_natural_channels(self.gov,self.inputs);r=self.m.adjudicate_effect(self.gov,before,channels);self.assertIn(r["scenario"]["PRIMARY_SCENARIO"],set("ABCDE"));self.assertEqual(sum(r["scenario"]["primary_flags"].values()),1)

 def test_execute_once_preserves_all_fences(self):
  with tempfile.TemporaryDirectory() as t:
   o=self.m.execute_once(Path(t),self.gov);g=o["sds3_reexec_gate_decision.json"];self.assertIn(g["SDS3_REEXEC_GATE"],{"PASS_CARD_SHRINK_TRUE","PASS_NO_CARD_SHRINK","PASS_NOT_EVALUABLE_RESIDUAL"});self.assertFalse(g["CTRL_RAW_BYTES_CHANGED"]);self.assertFalse(g["REMATERIALIZATION_PERFORMED"]);self.assertFalse(g["C3_ZERO_HIT_SMUGGLED"]);self.assertFalse(g["FIXTURE_EXCLUSION_COUNTED_AS_NATURAL"])

 def test_first_exec_is_preserved(self):
  r=self.m.first_exec_immutability(self.gov);self.assertTrue(r["FIRST_EXEC_NOT_EVALUABLE_PRESERVED"]);self.assertEqual(r["historical_gate"],"PASS_NOT_EVALUABLE_HOLES");self.assertFalse(r["rewritten_as_natural_no_effect"])

if __name__=="__main__":unittest.main()
