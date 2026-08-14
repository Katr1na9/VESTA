from __future__ import annotations
import argparse,hashlib,json,subprocess
from pathlib import Path
from typing import Any
WORK_ORDER="vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-v0.1"
def canonical(v:Any)->bytes:return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any)->None:p.write_bytes(canonical(v))
def sha(p:Path)->str:
 d=hashlib.sha256()
 with p.open("rb") as s:
  for c in iter(lambda:s.read(8*1024*1024),b""):d.update(c)
 return d.hexdigest()
def within(p:Path,r:Path)->bool:
 try:p.resolve().relative_to(r.resolve());return True
 except ValueError:return False
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--workspace",type=Path,required=True);ap.add_argument("--result",type=Path,required=True);ap.add_argument("--orthrus",type=Path,required=True);ap.add_argument("--np3-manifest",type=Path,required=True);ap.add_argument("--archive",type=Path,required=True);x=ap.parse_args();ws=x.workspace.resolve();res=x.result.resolve();ort=x.orthrus.resolve();src=(ort/"artifacts").resolve();arc=x.archive.resolve()
 if not all(within(p,ws) for p in [res,ort,src,arc]):raise SystemExit("NP4_CACHE_PATH_OUTSIDE_WORKSPACE")
 if arc.exists():raise SystemExit("NP4_ARCHIVE_ALREADY_EXISTS")
 if not src.is_dir():raise SystemExit("NP4_SOURCE_ARTIFACT_CACHE_MISSING")
 p1=json.loads((res/"p1_reaffirmation_decision.json").read_text())
 if p1.get("status")!="PASS" or p1.get("official_track_n_invocations_so_far")!=0:raise SystemExit("NP4_P1_NOT_AUTHORIZED")
 if (res/"track_n_arm").exists():raise SystemExit("NP4_ARM_ALREADY_EXISTS")
 proc=subprocess.run(["wsl.exe","-d","Ubuntu-22.04","--","pgrep","-af","src/orthrus.py"],capture_output=True,check=False)
 if proc.returncode==0:raise SystemExit("NP4_ORTHRUS_PROCESS_PRESENT")
 doc=json.loads(x.np3_manifest.read_text());expected={r["path"]:r for r in doc["files"]};actual={};mismatch=[];files=sorted(p for p in src.rglob("*") if p.is_file())
 for i,p in enumerate(files,1):
  rel=p.relative_to(src).as_posix().replace("\uf03a",":");row={"path":rel,"size_bytes":p.stat().st_size,"sha256":sha(p)};actual[rel]=row;e=expected.get(rel)
  if e is None or int(e["size_bytes"])!=row["size_bytes"] or e["sha256"]!=row["sha256"]:mismatch.append(rel)
  if i%200==0:print(json.dumps({"phase":"NP3_CACHE_HASH","files_hashed":i,"files_total":len(files)}),flush=True)
 missing=sorted(set(expected)-set(actual));extra=sorted(set(actual)-set(expected));match=len(files)==len(expected) and not mismatch and not missing and not extra
 report={"work_order":WORK_ORDER,"np3_manifest_sha256":sha(x.np3_manifest),"expected_file_count":len(expected),"actual_file_count":len(files),"n_mismatch":len(mismatch),"missing_paths":missing,"extra_paths":extra,"drvfs_colon_normalized":True,"status":"MATCH" if match else "MISMATCH"};write(res/"preexisting_np3_artifact_cache_validation.json",report)
 if not match:raise SystemExit("NP4_PREEXISTING_CACHE_MISMATCH")
 src.rename(arc);src.mkdir();archived=sum(1 for p in arc.rglob("*") if p.is_file());disp={"work_order":WORK_ORDER,"source":str(src),"archive":str(arc),"operation":"ATOMIC_DIRECTORY_MOVE_THEN_EMPTY_CACHE_RECREATE","prior_file_count":len(files),"archive_file_count":archived,"fresh_artifact_cache_file_count":sum(1 for p in src.rglob("*") if p.is_file()),"historical_files_deleted":False,"np3_history_preserved":True,"status":"PASS"};write(res/"preexisting_cache_disposition.json",disp);print(json.dumps({"status":"PASS","archived_files":archived,"fresh_cache_files":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
