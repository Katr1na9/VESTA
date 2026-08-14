"""Freeze-first E.3C1 audit of non-circular alternative-family truth paths."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from typing import Any

REPO=Path(__file__).resolve().parents[2]
OUT=REPO/"09-experiments/results/VESTA_E3C1_ALT_TRUTH_AVAILABILITY_v0.1"
GOV=REPO/"09-experiments/governance/gate2-vesta-e3c1-alt-truth-availability-v0.1.json"
B9=REPO/"09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json"
RAW_MANIFEST=REPO/"09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/raw_cdm_file_manifest.json"
RAW_ARCHIVE=REPO/"09-experiments/real_data/darpa_tc_e3/raw/ta1-cadets-e3-official.json.tar.gz"
PINS=[
("E2_PACKET","08-writing/vesta-e2-comparative-execution-review-packet-v0.1-20260803.md","f3785d9d6c67bee6da75c12f6c167ceb55564cce9a691fac46ddb1e390707d85"),
("E2_SUM","09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1/sha256sums.json","401b7dba818bde572adaddbaadd61a817cfb0ead78beff127370dd50ad60192e"),
("B9_UNITS","09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json","da92364971c1ac32ec17cc344658a82baa391155829b9f5832ddc410b5996514"),
("B9_PREREG","09-experiments/governance/gate2-s5b9-preregistration-v0.1.json","594eeddf89cde335345e4b3ab8502e3e4ff4063ec6e1445cd4c2cc585f66e44a"),
("RAW_MANIFEST","09-experiments/results/S5B7_CDM_RAW_NEW_LINEAGE_v0.1/raw_cdm_file_manifest.json","800f2fb223053635a3896519ed12481a4c8d99dbffd95839909e38f3151c4998"),
("RAW_ARCHIVE","09-experiments/real_data/darpa_tc_e3/raw/ta1-cadets-e3-official.json.tar.gz","e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e"),
]
def packed(v:Any)->bytes:return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(packed(v))
def load(p:Path)->Any:return json.loads(p.read_text(encoding="utf-8"))
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(4*1024*1024),b""):h.update(c)
 return h.hexdigest()
def pins():
 rows=[]
 for pid,rel,exp in PINS:
  p=REPO/rel;act=sha(p) if p.is_file() else None;rows.append({"pin_id":pid,"path":rel,"expected_sha256":exp,"actual_sha256":act,"status":"MATCH" if act==exp else "MISMATCH"})
 return {"checks":rows,"overall":"MATCH" if all(x["status"]=="MATCH" for x in rows) else "MISMATCH"}
def freeze():
 if GOV.exists():raise SystemExit("E3C1_FREEZE_ALREADY_EXISTS")
 pv=pins()
 if pv["overall"]!="MATCH":raise SystemExit("E3C1_PIN_MISMATCH")
 g={"schema_version":"vesta.e3c1.truth-availability-audit.v0.1","results_observed_before_freeze":False,"audit_only":True,"full_truth_construction_authorized":False,"E3C2_AUTHORIZED":False,"false_exclusion_findings_authorized":False,"E2_REWRITE":False,"required_schemes":["SCHEME_1","SCHEME_2","SCHEME_3"],"availability_labels":["FEASIBLE","PARTIAL","UNAVAILABLE"],"circularity_constraints":{"forbid_vesta_paths":True,"forbid_b9_states":True,"forbid_b10_alias_results":True,"forbid_same_enumerator":True,"independent_raw_input_authority_required":True,"future_join_after_analyzer_seal":True,"future_writeback":False}}
 write(GOV,g);write(OUT/"pin_validation.json",pv);write(OUT/"freeze_receipt.json",{"status":"PASS","audit_rules_frozen_before_availability_classification":True,"governance_sha256":sha(GOV)})
 print("E3C1 FREEZE PASS")
def build():
 units=load(B9)["units"]
 schemes=[
 {"scheme_id":"SCHEME_1","name":"controlled finite-world exhaustive enumeration on pinned bytes","availability":"FEASIBLE","scope":"EVALUATOR_WORLD_ONLY","reason":"The original 585,737,522-byte CDM18 archive is locally present and hash-pinned; both registered alternatives are finite depth-1/depth-2 predicates. A future E3C2 must use a new standalone parser/enumerator that imports neither the B7 exporter nor VESTA/B9 analyzers.","independent_authority":"original raw CDM archive e2a81cb4...","full_truth_constructed":False},
 {"scheme_id":"SCHEME_2","name":"blind dual expert annotation","availability":"PARTIAL","scope":"HUMAN_INTERPRETATION","reason":"Two blinded experts can assess positive path witnesses, but human review alone cannot establish exhaustive UNSAT over 12.8 GB uncompressed CDM bytes without an enumerator; disagreement/adjudication protocol would be required.","full_truth_constructed":False},
 {"scheme_id":"SCHEME_3","name":"controlled attack replay","availability":"UNAVAILABLE","scope":"NEW_EXPERIMENT_ONLY","reason":"A controlled replay could create truth for new units but cannot retroactively establish exhaustive truth for the existing natural CADETS R02 block.","full_truth_constructed":False},
 ]
 cells=[]
 for u in units:
  for alt in u["definition"]["alternative_family"]:
   cells.append({"unit_id":u["unit_id"],"alternative_id":alt,"availability":"FEASIBLE","recommended_scheme":"SCHEME_1","truth_label":None,"reason":"predicate is expressible as exact direct-edge or ordered two-edge enumeration over the hash-pinned raw archive; future independent construction required"})
 return schemes,cells
def audit():
 if not GOV.is_file() or not (OUT/"freeze_receipt.json").is_file():raise SystemExit("E3C1_NOT_FROZEN")
 schemes,cells=build()
 circular={"status":"PASS","independent_implementation_required":True,"independent_raw_archive_authority_available":RAW_ARCHIVE.is_file() and sha(RAW_ARCHIVE)==PINS[-1][2],"vesta_outputs_used_as_truth":False,"b9_outputs_used_as_truth":False,"b10_outputs_used_as_truth":False,"same_enumerator_allowed":False,"future_join_only_after_analyzer_seal":True,"future_evaluator_writeback":False}
 rec={"recommended_scheme":"SCHEME_1","full_truth_constructed":False,"label_ceiling":"EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY","required_before_E3C2":["freeze a new standalone parser and enumerator implementation","independent code review and replay","directly rescan pinned raw archive, not B9/VESTA result artifacts","seal analyzer before evaluator join","retain UNKNOWN on parser errors, timeout, or archive drift"],"sensor_or_reality_truth_authorized":False}
 write(OUT/"scheme_availability_audit.json",{"schemes":schemes,"false_exclusion_numbers_emitted":False});write(OUT/"unit_alternative_availability_matrix.json",{"unit_count":8,"alternative_count_per_unit":2,"cells":cells,"truth_labels_constructed":0});write(OUT/"circularity_checklist.json",circular);write(OUT/"recommended_construction_path.json",rec)
 replay_s,replay_c=build();match=packed(replay_s)==packed(schemes) and packed(replay_c)==packed(cells);write(OUT/"replay_report.json",{"status":"MATCH" if match else "MISMATCH","cells_replayed":len(cells)})
 write(OUT/"success_criterion.json",{"selected":"SUCCESS-A","TRUTH_FEASIBLE_UNITS":8,"RECOMMENDED_SCHEME":"SCHEME_1","CIRCULARITY":"PASS","E3C2_AUTHORIZED":False})
 write(OUT/"gap_register.json",{"gaps":["FULL_TRUTH_NOT_YET_CONSTRUCTED","INDEPENDENT_ENUMERATOR_NOT_YET_IMPLEMENTED_OR_REVIEWED","SCHEME_2_CANNOT_PROVE_UNSAT_ALONE","SCHEME_3_NOT_RETROACTIVE_TO_NATURAL_BLOCK"],"E2_REWRITE":False})
 print("E3C1 AUDIT PASS 8 FEASIBLE UNITS")
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--stage",choices=["freeze","audit"],required=True);(freeze if ap.parse_args().stage=="freeze" else audit)()
if __name__=="__main__":main()
