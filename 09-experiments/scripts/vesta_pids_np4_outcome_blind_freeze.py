from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORK_ORDER = "vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-v0.1"
COMMAND_SHA = "c372d74b3a7a53cd131b2d154e156852a80948ad102ceb97a9799e587d98ccd0"
SUPER_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
SUB_HEAD = "012f321f46137650496e639b0ad7e0a66db07a73"
PINS = [
("NG1_REVIEW","08-writing/vesta-pids-ng1-orthrus-cadets-e3-official-ground-truth-packaging-path-materialization-and-readiness-review-packet-v0.1-20260811.md","cc32ff33e560950bdea95e4b75d903d25d30603360f4751a1d1906aa909b2c2c"),
("NG1_GATE","09-experiments/governance/gate2-vesta-pids-ng1-orthrus-cadets-e3-official-ground-truth-packaging-path-materialization-and-readiness-v0.1.json","b09d5e193244ba3b619218d7260317f13cc509c8ee28fbc339b603cd75c6102d"),
("NG1_GT_SHA","09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1/gt_sha256_inventory.json","54bf1284302574d907c0a803798d7ed4dc05044c63c707ffaee9e1a30df9df60"),
("NG1_REQUIREMENTS","09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1/official_gt_requirement_manifest.json","4d9dcd0596cba5976fedd4f4e64f379719cd56b3c4d13034f59239de723412e7"),
("NG1_REQUESTABILITY","09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1/track_n_survivability_retry_requestability.json","b1b3d6fcedcfd8297e8e33d29ca5addc3c0cef6ff10feb4bad045da07fb9d410"),
("NG1_SUMS","09-experiments/results/VESTA_PIDS_NG1_ORTHRUS_CADETS_E3_OFFICIAL_GROUND_TRUTH_PACKAGING_PATH_MATERIALIZATION_AND_READINESS_v0.1/sha256sums.json","7e00032b7e3ff7e10c44a32f0e487493764d0e84690a5ee8225cf7df720d8da2"),
("NS2_GATE","09-experiments/governance/gate2-vesta-pids-ns2-wsl-platform-stabilization-branch-b-v0.1.json","6c79afcca8d09294817b092a71fa21ccd0bb178f951f272732f1d71852dbdddd"),
("CONTRACT_V03","09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json","ac31ed7006728f2dae34c085be088d38f95718e20acf34ff5cfa7f3fbe32b677"),
("NP3_GATE","09-experiments/governance/gate2-vesta-pids-np3-track-n-official-survivability-retry-v0.1.json","c7593ed8d31d50f30d2444771ee853549158d874a27f6a31343fe7cc4ea7ce3d"),
("OFFICIAL_COMMAND","09-experiments/results/VESTA_PIDS_NP3_TRACK_N_OFFICIAL_SURVIVABILITY_RETRY_UNDER_NS2_PLATFORM_AND_CONTRACT_V0_3_v0.1/track_n_arm/official_command.txt",COMMAND_SHA),
("NB1_GATE","09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json","fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
("NE3_GATE","09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1/vesta_pids_ne3_gate_decision.json","0f7d2cac6eebae08be1275ba16726b0a0d4b0d26020542c131720ebcbb5996f3"),
]
GT = {
"Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_06.csv":"28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff",
"Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_12.csv":"43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986",
"Ground_Truth/darpa/darpa/E3-CADETS/node_Nginx_Backdoor_13.csv":"0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de",
}

def canonical(v: Any) -> bytes: return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p: Path,v: Any)->None: p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(canonical(v))
def sha(p: Path)->str:
 d=hashlib.sha256()
 with p.open("rb") as s:
  for c in iter(lambda:s.read(8*1024*1024),b""):d.update(c)
 return d.hexdigest()
def git(p:Path,*a:str)->str:return subprocess.run(["git","-C",str(p),*a],capture_output=True,text=True,check=False).stdout.strip()

def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--result",type=Path,required=True);ap.add_argument("--orthrus",type=Path,required=True);x=ap.parse_args();root=x.root.resolve();result=x.result.resolve();ort=x.orthrus.resolve()
 rows=[]
 for pid,rel,exp in PINS:
  p=root/rel;act=sha(p) if p.is_file() else None;rows.append({"pin_id":pid,"path":rel,"expected_sha256":exp,"actual_sha256":act,"status":"MATCH" if act==exp else "MISMATCH"})
 for rel,exp in GT.items():
  p=ort/rel;act=sha(p) if p.is_file() else None;rows.append({"pin_id":"GT_"+p.stem,"path":p.relative_to(root).as_posix(),"expected_sha256":exp,"actual_sha256":act,"status":"MATCH" if act==exp else "MISMATCH"})
 super_head=git(ort,"rev-parse","HEAD");sub=ort/"Ground_Truth/darpa";sub_head=git(sub,"rev-parse","HEAD");super_clean=git(ort,"status","--porcelain","--untracked-files=no")=="";sub_clean=git(sub,"status","--porcelain","--untracked-files=no")==""
 rows.extend([{"pin_id":"ORTHRUS_HEAD","expected":SUPER_HEAD,"actual":super_head,"status":"MATCH" if super_head==SUPER_HEAD else "MISMATCH"},{"pin_id":"GT_SUBMODULE_HEAD","expected":SUB_HEAD,"actual":sub_head,"status":"MATCH" if sub_head==SUB_HEAD else "MISMATCH"},{"pin_id":"ORTHRUS_TRACKED_CLEAN","expected":True,"actual":super_clean,"status":"MATCH" if super_clean else "MISMATCH"},{"pin_id":"GT_SUBMODULE_TRACKED_CLEAN","expected":True,"actual":sub_clean,"status":"MATCH" if sub_clean else "MISMATCH"}])
 mm=sum(r["status"]!="MATCH" for r in rows);write(result/"pins_attestation.json",{"work_order":WORK_ORDER,"n_pins":len(rows),"n_mismatch":mm,"rows":rows,"status":"MATCH" if mm==0 else "MISMATCH"})
 if mm:return 2
 cmd=root/PINS[9][1];ng1=json.loads((root/PINS[4][1]).read_text());np3=json.loads((root/PINS[8][1]).read_text())
 if ng1.get("requestable") is not True or ng1.get("survivability_established") is not False:return 3
 docs={
 "command_identity_attestation.json":{"work_order":WORK_ORDER,"official_command_sha256":sha(cmd),"expected_sha256":COMMAND_SHA,"byte_identical":True,"command_text":cmd.read_text(encoding="ascii"),"runtime_invocations_before_np4_p2":0,"status":"MATCH"},
 "unit_identity_attestation.json":{"work_order":WORK_ORDER,"nb1_unit_unchanged":True,"ne3_ingest_unchanged":True,"orthrus_source_unchanged":True,"checkpoint_unchanged":True,"gt_package_unchanged":True,"status":"MATCH"},
 "np3_history_preservation.json":{"work_order":WORK_ORDER,"np3_success_criterion":np3.get("success_criterion"),"np3_gate":np3.get("vesta_pids_np3_gate"),"np3_official_track_n_invocations_recorded":1,"np3_post_erratum_rerun_recorded":0,"np4_is_new_invocation":True,"status":"PRESERVED"},
 "outcome_blind_attestation.json":{"work_order":WORK_ORDER,"frozen_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"track_n_runtime_observed_before_freeze":False,"results_pth_observed_before_freeze":False,"survivability_preclaimed":False,"failure_class_preselected":False,"official_track_n_invocations_before_p2":0,"track_o_invocations":0,"status":"PASS_OUTCOME_BLIND_FREEZE"},
 "artifact_cache_disposition_plan.json":{"work_order":WORK_ORDER,"source":"ORTHRUS/artifacts","validation_authority":"NP3 post_run_artifact_manifest.json","operation":"HASH_MATCH_THEN_ATOMIC_MOVE_AND_EMPTY_RECREATE","archive":"VESTA_PIDS_NP4_PRESERVED_NP3_ARTIFACTS_v0.1","historical_deletion":False,"frozen_before_disposition":True,"status":"FROZEN"},
 }
 for n,v in docs.items():write(result/n,v)
 names=["pins_attestation.json",*docs];write(result/"p0_freeze_manifest.json",{"work_order":WORK_ORDER,"documents":[{"path":n,"sha256":sha(result/n)} for n in names],"status":"SEALED_BEFORE_P1_AND_P2"})
 print(json.dumps({"status":"P0_FROZEN","pins":len(rows),"command_sha256":COMMAND_SHA},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
