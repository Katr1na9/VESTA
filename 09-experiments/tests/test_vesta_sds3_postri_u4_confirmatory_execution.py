import ast, importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
GOV=ROOT/"09-experiments/governance/gate2-vesta-sds3-postri-u4-confirmatory-execution-v0.1.json"
EXE=ROOT/"09-experiments/scripts/vesta_sds3_postri_u4_confirmatory_execution.py"
VER=ROOT/"09-experiments/scripts/vesta_sds3_postri_u4_exec_independent_verifier.py"
def mod(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class TestPostRiExec(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.gov=json.loads(GOV.read_text(encoding="utf-8"));cls.exe=mod(EXE,"postri_exec")
 def run_once(self):
    t=tempfile.TemporaryDirectory();o=Path(t.name)/"out";r=self.exe.execute_once(o,self.gov);self.addCleanup(t.cleanup);return o,r
 def test_governance_authorizes_only_this_exec(self):
    self.assertTrue(self.gov["OWNER_EXEC_AUTHORIZED"]);self.assertFalse(self.gov["REMATERIALIZATION_AUTHORIZED"]);self.assertFalse(self.gov["authorization_ceiling"]["R13_AUTO_AUTHORIZED"])
 def test_entry_pins(self):
    r=self.exe.validate_pins(self.gov);self.assertTrue(r["all_match"]);self.assertEqual(r["pin_count"],27)
 def test_all_33_instances_adjudicated(self):
    o,_=self.run_once();rows=[json.loads(x) for x in (o/"per_instance_applicability.jsonl").read_text().splitlines()];self.assertEqual(len(rows),33);self.assertEqual({x["channel_id"] for x in rows},{"C1","C2","C4"})
 def test_sat_before_is_obligation_resolved(self):
    o,_=self.run_once();r=json.loads((o/"sat_before_after_report.json").read_text());self.assertTrue(r["sat_before_derived_from_obligations_not_registered_count"]);self.assertEqual(r["UNKNOWN_COUNT"],0)
 def test_card_shrink_exact_endpoint(self):
    o,_=self.run_once();r=json.loads((o/"card_shrink_adjudication.json").read_text());self.assertEqual(r["CARD_SHRINK"],r["SAT_AFTER"]<r["SAT_BEFORE"] and r["UNKNOWN_COUNT"]==0)
 def test_c3_no_effect(self):
    o,_=self.run_once();r=json.loads((o/"c3_no_effect_obedience_report.json").read_text());self.assertTrue(r["pass"]);self.assertEqual(r["N_C3_INSTANCES_EVALUATED"],0)
 def test_stop_not_issued(self):
    o,_=self.run_once();r=json.loads((o/"certified_stop_eligibility.json").read_text());self.assertFalse(r["CERTIFIED_STOP_ISSUED"])
 def test_no_rematerialization_or_mutation(self):
    o,_=self.run_once();r=json.loads((o/"parallel_fence_report.json").read_text());self.assertTrue(all(v in (False,0) for k,v in r.items() if k!="schema_version"))
 def test_historical_negative_preserved(self):
    o,_=self.run_once();r=json.loads((o/"historical_negative_preservation_report.json").read_text());self.assertTrue(r["HISTORICAL_REEXEC_NEGATIVE_PRESERVED"])
 def test_scenario_taxonomy_valid(self):
    o,_=self.run_once();r=json.loads((o/"scenario_taxonomy_adjudication.json").read_text());self.assertIn(r["PRIMARY_SCENARIO"],["A","B","C","D","E"])
 def test_verifier_import_independence(self):
    tree=ast.parse(VER.read_text());names=[]
    for n in ast.walk(tree):
      if isinstance(n,ast.Import):names.extend(a.name for a in n.names)
      elif isinstance(n,ast.ImportFrom) and n.module:names.append(n.module)
    self.assertFalse(any(x in y for y in names for x in ("postri_u4_confirmatory_execution","vesta_sds2_support")))
 def test_independent_verifier(self):
    o,_=self.run_once();self.assertEqual(mod(VER,"postri_exec_ver").audit(o)["status"],"MATCH")
 def test_gate_never_auto_authorizes_followons(self):
    o,_=self.run_once();g=json.loads((o/"sds3_postri_exec_gate_decision.json").read_text());self.assertFalse(g["R13_AUTHORIZED_BY_THIS_RESULT"]);self.assertFalse(g["R30_AUTHORIZED_BY_THIS_RESULT"]);self.assertFalse(g["CERTIFIED_STOP_ISSUED"])
if __name__=="__main__":unittest.main()
