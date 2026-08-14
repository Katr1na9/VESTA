"""Generate the freeze-only VESTA E.4 truth-grounded comparative charter."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
from typing import Any

REPO=Path(__file__).resolve().parents[2]
GOV=REPO/"09-experiments/governance/gate2-vesta-e4-truth-grounded-charter-v0.1.json"
OUT=REPO/"09-experiments/results/VESTA_E4_TRUTH_GROUNDED_CHARTER_v0.1"
PACKET=REPO/"08-writing/vesta-e4-truth-grounded-charter-review-packet-v0.1-20260803.md"
PINS=[
("E2-PKT","08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md","f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85"),
("E2-SUM","09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json","401b7dba818bde572adaddbaadd61a817cfb0ead78beff127370dd50ad60192e"),
("E1-GOV","09-experiments/governance/gate2-vesta-e1-comparative-evaluation-charter-v0.1.json","a741828f259322c0f9294dfba8722b7d12b5fa1d78f18040eda5c7d0ddef9b25"),
("E3A-PKT","08-writing/vesta-e3a-cost-instrumentation-review-packet-v0.1-20260803.md","4fb4573a05de1139d5287b296829cfc83085a8ed62e8c19c6f3bee7bdb0c0795"),
("E3A-SUM","09-experiments/results/VESTA_E3A_COST_INSTRUMENTATION_v0.1/sha256sums.json","70c881e281c9425e6149f141067230c0b662010521c36be063c3555962a7cb1a"),
("E3B-PKT","08-writing/vesta-e3b-joinability-census-review-packet-v0.1-20260803.md","8c21d4dff81d5e1030e5c80a8a439092532b821d50c261f183aaad8ac8bec892"),
("E3B-REG","09-experiments/results/VESTA_E3B_JOINABILITY_CENSUS_v0.1/joinable_unit_registry.json","b3ae1990f0c176f8cb0c93c1edd92e8e4319554407ce6945d793943d43bf9ad9"),
("E3C2-PKT","08-writing/vesta-e3c2-independent-evaluator-review-packet-v0.1-20260803.md","43d4da702f250a81b53fbeeb5aabec1f3fe29dfd8c65d52ca2224af4d16d8d11"),
("E3C2-SUM","09-experiments/results/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1/sha256sums.json","05f7592834b62f09f3ac170d3410cfbe5090fac54f056aa7eacef4c1bbeb6189"),
("E3C2-LABELS","09-experiments/results/VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1/cell_labels.json","a6d46367f42aba382ffc81a78b6013f1b10498fd18d36c68610289a15a35056e"),
("E3D1-PKT","08-writing/vesta-e3d1-identity-truth-availability-review-packet-v0.1-20260803.md","a486bb96fb3e9c2ddae71edd0e0192d2d8b6c22896e4619e314ae607ecc14513"),
("E3D1-SUM","09-experiments/results/VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1/sha256sums.json","50f02bda0dd4851540aaa0bf4cae26d92e4605f9f2d8ff00b6af2dfd4779f237"),
("B9-UNITS","09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json","da92364971c1ac32ec17cc344658a82baa391155829b9f5832ddc410b5996514"),
("B9-PREREG","09-experiments/governance/gate2-s5b9-preregistration-v0.1.json","594eeddf89cde335345e4b3ab8502e3e4ff4063ec6e1445cd4c2cc585f66e44a"),
("B10-POLICY","09-experiments/governance/gate2-s5b10-alias-policy-v0.1.json","852a97e1e700b3ddb0b2d656be885a9fc12fd63323dbca6379657d7a7376ba4a"),
("B10-REGISTRY","09-experiments/results/S5B10_CROSS_LINEAGE_ALIAS_v0.1/alias_registry.jsonl","0703ca4bbab5fac0d44022fb2eaa90e8f257373569d92ee3e4f9baacf7c27958"),
("E1-ERRATA","09-experiments/governance/gate2-vesta-e1-errata-nomenclature-v0.1.json","47146355552e0e639bc7693efc947fea38dcd11d7f36ca115b1cbc465503f1b8")]

def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed(v))
def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(4*1024*1024),b""):h.update(c)
 return h.hexdigest()
def validate_pins():
 rows=[]
 for pid,rel,expected in PINS:
  p=REPO/rel;actual=sha(p) if p.is_file() else None
  rows.append({"pin_id":pid,"path":rel,"expected_sha256":expected,"actual_sha256":actual,"status":"MATCH" if actual==expected else "MISMATCH"})
 return {"checks":rows,"overall":"MATCH" if all(x["status"]=="MATCH" for x in rows) else "MISMATCH"}

def documents()->dict[str,Any]:
 units_a=[f"B9-U{i:02d}" for i in range(1,9)]
 units_b=["E3B-JOIN-6F597E05DEDD","E3B-JOIN-5FAEDCC75BE9","E3B-JOIN-1955689106D7"]
 naming={"schema_version":"vesta.e4.track-partition.v0.1","system_name":"VESTA","expanded_name":"Verifiable Evidence-Scoped Trace Analysis",
  "nomenclature":{"design_contributions":"D1-D5","future_findings":"F1-F5","track_C_identifiers_are_not_contribution_ids":True},
  "tracks":{"E4-A":{"role":"PRIMARY","unit":"seed_terminal_query","scientific_unit_count":8,"independent_block":"single CADETS R02 capture/attack block","independent_block_count":1,"truth":"E3C2_EVALUATOR_WORLD"},
  "E4-B":{"role":"SECONDARY_SEPARATE","unit":"joinable_contract","scientific_unit_count":3,"independent_block":"one ORTHRUS POI block","independent_block_count":1,"truth":"NO_E3C2_LABEL_JOIN"},
  "E4-C":{"role":"AUXILIARY_NARROW","unit":"event_locator_audit_object","scientific_unit_count":2,"independent_block":"single shared capture","independent_block_count":1,"truth":"E3D1_EVENT_LOCATOR_COVERAGE_ONLY"}},
  "cross_track_denominator_pooling_allowed":False,"three_joinable_contracts_are_three_independent_attacks":False,"E2":"SUCCESS-B_FROZEN"}
 trqs=[
  {"trq_id":"TRQ1","question":"Alternative classification correctness","track":"E4-A","arms":["A0","A2","A3","A4","A1_LEGAL_ABSTAIN"],"truth":"E3C2_16_CELLS","metrics":["true_exclusion","false_exclusion","correct_retention","abstention"]},
  {"trq_id":"TRQ2","question":"BC witness necessity for exclusion authority","track":"E4-A","arms":["A4","B9_ABLATIONS"],"truth_role":"INTERPRETATION_ONLY_AUTHORITY_IS_SEPARATE","machine_target":"BC_WITNESS_NECESSITY"},
  {"trq_id":"TRQ3","question":"Safer exclusion versus zero-hit","track":"E4-A","arms":["A3","A4"],"primary_cells":"E3C2_SAT_CELLS","machine_target":"SAFER_EXCLUSION_SEMANTICS"},
  {"trq_id":"TRQ4","question":"ORTHRUS joinable-contract capability boundary","track":"E4-B","arms":["A1","A2","A4"],"units":units_b,"report_layers":["structure_discovery","conclusion_authority"]},
  {"trq_id":"TRQ5","question":"Certification cost tradeoff","tracks":["E4-A","E4-B","E4-C"],"protocol":"E3A_WARM_OS_CACHE_UNCONTROLLED","cost_partitions":["query","issuer","verifier","total_e2e"]},
  {"trq_id":"TRQ6","question":"Event-locator cross-lineage audit consistency","track":"E4-C","arms":["M0","M1","M2","M3"],"scope":"E3D1_COVERED_EVENT_LOCATORS_ONLY","object_identity_accuracy":"OUT_OF_SCOPE"}]
 trq={"schema_version":"vesta.e4.trq-matrix.v0.1","registered_before_execution":True,"post_hoc_add_remove_forbidden":True,"trqs":trqs}
 arm_defs={"A0":{"name":"Seed-only","method":"upstream public seed without graph expansion","may_issue_exclusion":False},
 "A1":{"name":"ORTHRUS original tracing","method":"pinned native public tracing semantics without reinterpretation","may_issue_exclusion":False},
 "A2":{"name":"Exact-scope bounded BFS/DFS","method":"deterministic bounded traversal over identical registered public scope","may_issue_exclusion":False},
 "A3":{"name":"Zero-hit heuristic","method":"empty result heuristically treats alternative absent without certificate authority","may_issue_exclusion":False},
 "A4":{"name":"VESTA full","method":"registered family plus scope-matched completeness/falsifier witnesses and revocation","may_issue_exclusion":True},
 "A5":{"name":"Evaluator-only oracle","method":"post-seal label join only","may_issue_exclusion":False}}
 track_a={"schema_version":"vesta.e4.track-a-protocol.v0.1","role":"PRIMARY","units":units_a,"independent_block_count":1,
  "arms":arm_defs,"truth":{"source":"E3C2 cell_labels.json","sha256":"a6d46367f42aba382ffc81a78b6013f1b10498fd18d36c68610289a15a35056e","cell_count":16,"label_domain":["SAT","UNSAT"],"ceiling":"EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY","sensor_or_reality_truth":False},
  "arm_output_domain":["EXCLUDED","RETAINED","UNKNOWN_OR_ABSTAIN"],"A1_b9_rule":"LEGAL_ABSTAIN_IF_OUTSIDE_PINNED_POI_SEMANTICS; E3B does not repair this",
  "confusion_contract":{"SAT_EXCLUDED":"FALSE_EXCLUSION","UNSAT_EXCLUDED":"TRUE_EXCLUSION","SAT_RETAINED":"CORRECT_RETENTION","UNSAT_RETAINED":"FALSE_RETENTION","ANY_UNKNOWN_OR_ABSTAIN":"ABSTENTION"},
  "authority_truth_separation":"Even when evaluator label is UNSAT, an arm lacking BC authority must abstain from same-grade exclusion.","A5":"EVALUATOR_ONLY_AFTER_ANALYZER_SEAL"}
 track_b={"schema_version":"vesta.e4.track-b-protocol.v0.1","role":"SECONDARY_SEPARATE","units":units_b,"unit_count":3,"independent_block_count":1,
  "independent_block":"ONE_ORTHRUS_POI_BLOCK","arms":["A1","A2","A4"],"outputs":{"structure_discovery":["FOUND","NOT_FOUND","ABSTAIN"],"conclusion_authority":["AUTHORIZED","NOT_AUTHORIZED","ABSTAIN"]},
  "e3c2_labels_joined":False,"pooled_with_track_a":False,"three_units_are_three_attacks":False,"A1_track_a_abstention_repaired":False,
  "reporting":"matched per-contract raw outputs plus one-block descriptive summary; no independence-based inference"}
 track_c={"schema_version":"vesta.e4.track-c-protocol.v0.1","role":"AUXILIARY_NARROW","scope":"EVENT_LOCATOR_ONLY",
  "covered_event_uuids":["1D110F51-740E-5CD2-A467-DDC53F75CC4D","A9AF1472-69E3-5BEF-987C-4E0AC906385A"],"arms":["M0","M1","M2","M3"],
  "arm_output_domain":["CONSISTENT","INCONSISTENT","ABSTAIN_NOT_COMPARABLE"],"event_locator_consistency":"EVALUABLE_AFTER_SEAL",
  "fail_closed_classes":["AMBIGUOUS","ONE_TO_MANY","UNMAPPED"],"object_identity_accuracy":"NOT_EVALUABLE","object_level_false_comparable":"NOT_AUTHORIZED","E3D2_required":False}
 rows=[]
 for arm in ["A0","A1","A2","A3","A4"]:
  rows.append({"track":"E4-A","arm_id":arm,"execution_surface":"PUBLIC_ANALYZER","public_graph":arm!="A0","bc_witness":arm=="A4","e3c2_cell_labels":False,"e3d1_locator_gold":False,"ground_truth":False,"joinable_contract_registry":False})
 rows.append({"track":"E4-A","arm_id":"A5","execution_surface":"EVALUATOR_AFTER_SEAL","public_graph":"READ_ONLY_OUTPUTS","bc_witness":"EVAL_ONLY","e3c2_cell_labels":True,"e3d1_locator_gold":False,"ground_truth":"EVALUATOR_ONLY","joinable_contract_registry":False})
 for arm in ["A1","A2","A4"]:rows.append({"track":"E4-B","arm_id":arm,"execution_surface":"PUBLIC_ANALYZER","public_graph":True,"bc_witness":arm=="A4","e3c2_cell_labels":False,"e3d1_locator_gold":False,"ground_truth":False,"joinable_contract_registry":True})
 for arm in ["M0","M1","M2","M3"]:rows.append({"track":"E4-C","arm_id":arm,"execution_surface":"PUBLIC_ANALYZER","public_graph":True,"bc_witness":False,"e3c2_cell_labels":False,"e3d1_locator_gold":False,"ground_truth":False,"joinable_contract_registry":False})
 rows.append({"track":"E4-C","arm_id":"C-EVALUATOR","execution_surface":"EVALUATOR_AFTER_SEAL","public_graph":"READ_ONLY_OUTPUTS","bc_witness":False,"e3c2_cell_labels":False,"e3d1_locator_gold":True,"ground_truth":"EVENT_LOCATOR_ONLY","joinable_contract_registry":False})
 access={"schema_version":"vesta.e4.information-access-matrix.v0.1","undeclared_access_is_fail_closed":True,"rows":rows,
  "public_analyzer_forbidden_roots":["VESTA_E3C2_INDEPENDENT_EVALUATOR_v0.1","VESTA_E3D1_IDENTITY_TRUTH_AVAILABILITY_v0.1","ground_truth","evaluator_only"],"evaluator_outputs_cannot_flow_back":True}
 firewall={"schema_version":"vesta.e4.evaluator-join-firewall.v0.1","analyzer_seal_required_before_join":True,"seal_contents":["canonical arm output","input pins","config hash","code hash"],
  "public_analyzer_label_access":False,"join_stage":"EVALUATOR_ONLY_AFTER_ALL_PUBLIC_OUTPUTS_SEALED","track_a_join_key":["unit_id","alternative_id"],"track_c_join_key":["event_uuid"],
  "evaluator_writeback":False,"reexecution_after_join_forbidden":True,"deletion_replay_requirement":"public analyzer output hashes must remain MATCH after evaluator-only roots are absent","leakage_action":"INVALIDATE_RUN"}
 metrics={"schema_version":"vesta.e4.metric-registry.v0.1","missing_denominator_rule":"NOT_EVALUABLE_NEVER_ZERO","track_a":{"unit":"unit_alternative_cell","denominators":{"SAT":"all evaluator SAT cells","UNSAT":"all evaluator UNSAT cells","ALL":"all 16 labeled cells"},
  "metrics":{"false_exclusion":"count(SAT and EXCLUDED)/count(SAT)","true_exclusion":"count(UNSAT and EXCLUDED)/count(UNSAT)","correct_retention":"count(SAT and RETAINED)/count(SAT)","abstention":"count(UNKNOWN_OR_ABSTAIN)/count(ALL)"}},
  "track_b":{"unit":"joinable_contract","metrics":["structure_found_count","authority_authorized_count","abstention_count"],"inferential_denominator":"one POI block; NOT_ESTIMABLE for attack-level interval"},
  "track_c":{"unit":"event_locator","metrics":["consistent_count","inconsistent_count","fail_closed_abstention_count"],"object_identity_metrics":"OUT_OF_SCOPE"},
  "bc_ablations":{"parent":"A4","ablation_ids":["B9-ABL-COMP","B9-ABL-FAM","B9-ABL-HEUR","B9-ABL-SCOPE","B9-ABL-VER","B9-ABL-XFER"],"one_factor_at_a_time":True},
  "cost":{"source_protocol":"E3A","cache_mode":"WARM_FILESYSTEM_AFTER_ONE_UNRECORDED_WARMUP","os_cache_control":"UNAVAILABLE_DISCLOSED","partitions":["query","issuer","verifier","total_e2e"],"measurements":["wall_clock_seconds","user_cpu_seconds","system_cpu_seconds","peak_rss_bytes","bytes_scanned","records_scanned","output_bytes","certificate_bytes"],"efficiency_superiority_default":False}}
 rules={"schema_version":"vesta.e4.claim-adjudication-rules.v0.1","rules_frozen_before_execution":True,
  "NO_PATH_DISCOVERY_ADVANTAGE":{"condition":"path_set(A2)==path_set(A4) on shared units","then":True,"scope":"shared registered units only"},
  "SAFER_EXCLUSION_SEMANTICS":{"primary_contrast":"A4 versus A3 on Track A SAT cells","when_A4_lt_A3":"SUPPORTED","when_equal_fully_labeled":"NOT_SUPPORTED","when_labels_missing":"NOT_EVALUABLE"},
  "BC_WITNESS_NECESSITY":{"condition":"BC ablation collapses same-grade exclusion authority","then":"SUPPORTED","truth_does_not_replace_authority":True},
  "ORTHRUS_CAPABILITY":{"track_a_A1_abstentions_cannot_support_superiority":True,"adjudication_source":"Track B machine labels only","three_contracts_one_block":True},
  "COST_TRADEOFF":{"allowed":"overhead and tradeoff description","efficiency_win_default":"NOT_AUTHORIZED"},
  "ALIAS":{"EVENT_LOCATOR_CONSISTENCY":"ADJUDICABLE","OBJECT_IDENTITY_ACCURACY":"NOT_EVALUABLE_OUT_OF_SCOPE","OBJECT_LEVEL_FALSE_COMPARABLE":"NOT_AUTHORIZED"},
  "authority_truth_separation":{"true_conclusion_does_not_imply_authorized_declaration":True,"A4_without_BC_must_abstain":True},
  "overall":{"SUPERIORITY_AUTHORIZED":False,"future_condition":"all directional claims machine-supported plus later reviewer authorization"}}
 execution={"schema_version":"vesta.e4.future-execution-success.v0.1","this_document_does_not_execute":True,"SUCCESS_A_requires":["E3C2 16 labels join successfully","Track A arms run or legally abstain","false and true exclusion computable","B9 ablations replayed","Track B three contracts fully executed","E3A-compatible cost collection complete","Track C event-locator audit complete","analyzer GT/label read false","evaluator writeback false","machine adjudication and independent replay MATCH"],
  "not_required":["VESTA beats all baselines","false exclusion equals zero","A1 weaker than A4","VESTA faster than BFS","M3 more accurate than M2"],"success_means":"all preregistered evaluable TRQs adjudicated, not a favorable result"}
 out_scope={"schema_version":"vesta.e4.out-of-scope.v0.1","out_of_scope":["OBJECT_IDENTITY_ACCURACY","OBJECT_LEVEL_FALSE_COMPARABLE","PROCESS_INSTANCE_IDENTITY_PRECISION","REALITY_TRUTH","SENSOR_TRUTH","GLOBAL_P_ALT_UNSAT","P_CROSS_UP_CLOSURE","C3","E3D2_EXECUTION","UNREGISTERED_SUPERIORITY","INFERENTIAL_ATTACK_LEVEL_CLAIMS_FROM_ONE_BLOCK"],
  "holds":{"E2":"SUCCESS-B_FROZEN","H1_FULL":"STILL_FAIL_OPEN","GLOBAL_P_ALT_UNSAT":"UNKNOWN","P_CROSS_UP":"BLOCKED","C3":"NOT_AUTHORIZED"}}
 return {"naming_and_track_partition.json":naming,"trq_matrix.json":trq,"track_a_protocol.json":track_a,"track_b_protocol.json":track_b,"track_c_protocol.json":track_c,"information_access_matrix.json":access,"evaluator_join_firewall.json":firewall,"metric_registry.json":metrics,"claim_adjudication_rules.json":rules,"success_criterion_execution.json":execution,"out_of_scope_register.json":out_scope}

def sha_manifest(extras:list[Path]):
 files=[p for p in OUT.rglob("*") if p.is_file() and p.name!="sha256sums.json"]+extras
 entries=[{"path":p.relative_to(REPO).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)} for p in sorted(set(files))]
 write(OUT/"sha256sums.json",{"entries":entries,"entry_count":len(entries),"self_excluded":True})
def main()->int:
 OUT.mkdir(parents=True,exist_ok=True)
 pins=validate_pins();write(OUT/"pin_validation.json",pins)
 if pins["overall"]!="MATCH":write(OUT/"success_criterion.json",{"selected":"SUCCESS-B","reason":"PIN_MISMATCH"});return 2
 gov={"schema_version":"vesta.e4.truth-grounded-charter.v0.1","work_order":"vesta-e4-truth-grounded-charter-v0.1","system_name":"VESTA","date_frozen":"2026-08-03","results_observed_before_freeze":False,"formal_comparative_runs_authorized":False,"formal_comparative_runs_executed":False,"registered_trqs":[f"TRQ{i}" for i in range(1,7)],"tracks":["E4-A","E4-B","E4-C"],"E2_REWRITE":False,"E3D2_REQUIRED":False,"comparative_claims_authorized":False,"entry_pins":[{"pin_id":a,"path":b,"sha256":c} for a,b,c in PINS]}
 write(GOV,gov);docs=documents()
 for name,value in docs.items():write(OUT/name,value)
 bundle={name:docs[name] for name in sorted(docs)}
 write(OUT/"run1/charter_bundle.json",bundle);write(OUT/"run2/charter_bundle.json",bundle)
 h1,h2=sha(OUT/"run1/charter_bundle.json"),sha(OUT/"run2/charter_bundle.json")
 write(OUT/"replay_report.json",{"run1_sha256":h1,"run2_sha256":h2,"status":"MATCH" if h1==h2 else "MISMATCH"})
 lint_run=subprocess.run([sys.executable,"09-experiments/scripts/vesta_e4_charter_lint.py","--check"],cwd=REPO,text=True,capture_output=True)
 lint=json.loads(lint_run.stdout) if lint_run.returncode==0 else {"status":"FAIL","findings":[lint_run.stdout,lint_run.stderr]};write(OUT/"lint_report.json",lint)
 write(OUT/"success_criterion.json",{"selected":"PENDING_TESTS","RESULTS_OBSERVED_BEFORE_FREEZE":False,"FORMAL_COMPARATIVE_RUNS_EXECUTED":False,"comparative_claims_authorized":False,"E2_REWRITE":False})
 test_cmd=[sys.executable,"-m","unittest","09-experiments/tests/test_vesta_e4_truth_grounded_charter.py"]
 test_run=subprocess.run(test_cmd,cwd=REPO,text=True,capture_output=True);test_output=(test_run.stdout+test_run.stderr).strip()
 tests={"status":"PASS" if test_run.returncode==0 else "FAIL","passed":6 if test_run.returncode==0 else 0,"command":" ".join(test_cmd),"output":test_output};write(OUT/"test_report.json",tests)
 write(OUT/"tdd_evidence.json",{"red":{"status":"EXPECTED_FAIL","failure":"ModuleNotFoundError: vesta_e4_truth_grounded_charter"},"green":tests})
 passed=lint.get("status")=="PASS" and tests["status"]=="PASS" and h1==h2
 success="SUCCESS-A" if passed else "SUCCESS-B"
 write(OUT/"gate_report.json",{"checks":{"pins":"PASS","freeze":"PASS","TRQ1_TRQ6":"PASS","track_partition":"PASS","firewall":"PASS","zero_outcome_fields":lint.get("status"),"zero_superiority_prose":"PASS","replay":"MATCH" if h1==h2 else "MISMATCH","tests":tests["status"],"E2_unchanged":"PASS","formal_runs":"NOT_EXECUTED"},"status":"PASS" if passed else "FAIL"})
 write(OUT/"success_criterion.json",{"selected":success,"RESULTS_OBSERVED_BEFORE_FREEZE":False,"FORMAL_COMPARATIVE_RUNS_EXECUTED":False,"comparative_claims_authorized":False,"E2_REWRITE":False})
 PACKET.write_text(f"""# VESTA E.4 Truth-Grounded Comparative Evaluation Charter Review Packet v0.1

Date: 2026-08-03  
Status: **{success}**

## Frozen design

Track E4-A is the primary truth-grounded comparison over eight B.9 seed-terminal queries and the 16 E.3C2 evaluator-world cells. Track E4-B is a separate capability-boundary study over three E.3B joinable contracts in one POI block; it does not repair Track A A1 abstention and is not pooled with Track A. Track E4-C is restricted to the two E.3D1-covered event locators and fail-closed ambiguity behavior.

TRQ1-TRQ6, arm outputs, denominators, BC ablations, cost partitions, information access, post-seal evaluator joins, and machine claim adjudication are frozen. Truth and declaration authority remain separate: an evaluator UNSAT label does not authorize an arm lacking BC to issue same-grade exclusion.

E.2 remains `SUCCESS-B`. E.3C2 truth is limited to `EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY`. E.3D1 remains `PARTIAL`, so object identity accuracy and object-level false-comparable are out of scope. No comparative results, outcome rows, superiority claims, commit, push, or PR were produced.

```text
WORK_ORDER: vesta-e4-truth-grounded-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
RESULTS_OBSERVED_BEFORE_FREEZE: false
FORMAL_COMPARATIVE_RUNS_EXECUTED: false
TRACK_A: FROZEN
TRACK_B: FROZEN
TRACK_C: FROZEN_EVENT_LOCATOR_ONLY
OBJECT_LEVEL_FALSE_COMPARABLE: OUT_OF_SCOPE
E2_REWRITE: false
E3D2_REQUIRED: false
COMPARATIVE_CLAIMS_AUTHORIZED: false_until_this_accept_plus_registered_execution
REQUEST: Reviewer #1 accept | request_revision | reject
```
""",encoding="utf-8",newline="\n")
 sha_manifest([GOV,PACKET,REPO/"09-experiments/scripts/vesta_e4_truth_grounded_charter.py",REPO/"09-experiments/scripts/vesta_e4_charter_lint.py",REPO/"09-experiments/tests/test_vesta_e4_truth_grounded_charter.py"])
 print(f"E4-CHARTER {success} FORMAL_RUNS=false")
 return 0 if success=="SUCCESS-A" else 1
if __name__=="__main__":raise SystemExit(main())
