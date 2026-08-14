from __future__ import annotations
import argparse,csv,hashlib,json,re,subprocess
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
WORK_ORDER="vesta-pids-np4-track-n-official-survivability-retry-under-ns2-v0.3-and-ng1-gt-v0.1"
GT={"node_Nginx_Backdoor_06.csv":"28e8b199e9b8b4237be4d41e03d5e38ddd90455cdb6ac2051eb769fbc05ee9ff","node_Nginx_Backdoor_12.csv":"43947c3b0d48a04104ae6a913e2d25890e7465aeb8ec6eb9272fdb7519833986","node_Nginx_Backdoor_13.csv":"0925031e65b24e999d0406cb89accd0ac1a8ae5e31fb8caa2f8e3d95aa0147de"}
def canonical(v:Any)->bytes:return(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p:Path,v:Any)->None:p.write_bytes(canonical(v))
def decode(b:bytes)->str:
 if not b:return""
 enc="utf-16" if b.startswith((b"\xff\xfe",b"\xfe\xff")) or b[:256].count(b"\x00")>=4 else "utf-8"
 try:return b.decode(enc)
 except UnicodeDecodeError:return b.decode("mbcs",errors="replace")
def run(a:list[str])->dict[str,Any]:
 p=subprocess.run(a,capture_output=True,check=False);return{"argv":a,"exit_code":p.returncode,"stdout":decode(p.stdout),"stderr":decode(p.stderr)}
def wsl(*a:str)->dict[str,Any]:return run(["wsl.exe","-d","Ubuntu-22.04","--",*a])
def power(setting:str)->tuple[int|None,dict[str,Any]]:
 r=run(["powercfg.exe","/query","SCHEME_CURRENT","SUB_SLEEP",setting]);v=[int(x,16) for x in re.findall(r"0x[0-9a-fA-F]{8}",r["stdout"])];return(v[-2] if len(v)>=2 else None),r
def sha(p:Path)->str:
 d=hashlib.sha256()
 with p.open("rb") as s:
  for c in iter(lambda:s.read(8*1024*1024),b""):d.update(c)
 return d.hexdigest()
def git(p:Path,*a:str)->str:return subprocess.run(["git","-C",str(p),*a],capture_output=True,text=True,check=False).stdout.strip()
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--result",type=Path,required=True);ap.add_argument("--orthrus",type=Path,required=True);ap.add_argument("--wslconfig",type=Path,required=True);x=ap.parse_args();root=x.root.resolve();res=x.result.resolve();ort=x.orthrus.resolve()
 freeze=json.loads((res/"outcome_blind_attestation.json").read_text());pins=json.loads((res/"pins_attestation.json").read_text());
 if freeze.get("status")!="PASS_OUTCOME_BLIND_FREEZE" or pins.get("status")!="MATCH":return 3
 contract=json.loads((root/"09-experiments/results/VESTA_PIDS_NS2_WSL_PLATFORM_STABILIZATION_BRANCH_B_v0.1/resource_reaffirmation_contract_v0.3.json").read_text())
 config=x.wslconfig.read_text(encoding="ascii");mem=wsl("sh","-lc","grep -E '^(MemTotal|MemAvailable|SwapTotal|SwapFree):' /proc/meminfo");boot=wsl("cat","/proc/sys/kernel/random/boot_id");journal=wsl("sudo","cat","/etc/systemd/journald.conf.d/90-vesta-ns2-persistence.conf");active=wsl("systemctl","is-active","systemd-journald");pg=wsl("pg_isready");gpu=wsl("/opt/vesta-orthrus-py39/bin/python","-c","import json,torch;print(json.dumps({'cuda_available':torch.cuda.is_available(),'device_count':torch.cuda.device_count()},sort_keys=True))");standby,_=power("STANDBYIDLE");hibernate,_=power("HIBERNATEIDLE")
 vals={}
 for line in mem["stdout"].splitlines():
  m=re.match(r"^(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+)\s+kB",line)
  if m:vals[m.group(1)]=int(m.group(2))
 mb=vals.get("MemTotal",0)*1024;sb=vals.get("SwapTotal",0)*1024;delta=int(contract["requested_memory_bytes"])-mb
 health=json.loads(gpu["stdout"].strip().splitlines()[-1]) if gpu["exit_code"]==0 and gpu["stdout"].strip() else {}
 cchecks={"exact_wslconfig_match":config==contract["required_wslconfig_content_ascii"],"memtotal_equivalence_match":contract["equivalent_memtotal_lower_bytes_inclusive"]<=mb<=contract["equivalent_memtotal_upper_bytes_inclusive"],"delta_match":contract["required_delta_lower_bytes_inclusive"]<=delta<=contract["required_delta_upper_bytes_inclusive"],"swaptotal_match":sb==contract["requested_swap_bytes"]}
 nchecks={"vm_idle_timeout_match":"vmIdleTimeout=2147483647\n" in config,"gui_applications_off":"guiApplications=false\n" in config,"ac_standby_zero":standby==0,"ac_hibernate_zero":hibernate==0,"journal_dropin_match":journal["stdout"]=="[Journal]\nStorage=persistent\n","journal_active":active["exit_code"]==0 and active["stdout"].strip()=="active","postgres_ready":pg["exit_code"]==0 and "accepting connections" in pg["stdout"],"cuda_available":health.get("cuda_available") is True,"boot_id_present":bool(boot["stdout"].strip())}
 gtrows=[];base=ort/"Ground_Truth/darpa/darpa/E3-CADETS";sub=ort/"Ground_Truth/darpa"
 for name,exp in GT.items():
  p=base/name;opened=False;valid=False;rows=0;err=None
  try:
   with p.open("r",encoding="utf-8",newline="") as s:data=list(csv.reader(s))
   rows=len(data);opened=True;valid=bool(data) and all(len(r)>=3 and all(r[i] for i in range(3)) for r in data)
  except Exception as e:err=f"{type(e).__name__}: {e}"
  act=sha(p) if p.is_file() else None;gtrows.append({"name":name,"path":p.relative_to(root).as_posix(),"expected_sha256":exp,"actual_sha256":act,"sha_match":act==exp,"opened":opened,"rows":rows,"three_column_access":valid,"error":err,"status":"MATCH" if act==exp and opened and valid else "MISMATCH"})
 gtpass=all(r["status"]=="MATCH" for r in gtrows) and git(sub,"rev-parse","HEAD")=="012f321f46137650496e639b0ad7e0a66db07a73" and git(sub,"status","--porcelain","--untracked-files=no")==""
 cp=all(cchecks.values());np=all(nchecks.values());passed=cp and np and gtpass
 common={"work_order":WORK_ORDER};write(res/"v0_3_reaffirmation_decision.json",{**common,"contract_id":"resource_reaffirmation_contract_v0.3","checks":cchecks,"observed_memtotal_bytes":mb,"observed_swaptotal_bytes":sb,"observed_delta_requested_minus_memtotal_bytes":delta,"contract_v0_3_reaffirmed":cp,"status":"PASS" if cp else "FAIL"});write(res/"ns2_platform_reaffirmation.json",{**common,"checks":nchecks,"boot_id":boot["stdout"].strip(),"cuda_health":health,"ns2_platform_reaffirmed":np,"status":"PASS" if np else "FAIL"});write(res/"ng1_gt_reaffirmation.json",{**common,"submodule_commit":git(sub,"rev-parse","HEAD"),"rows":gtrows,"ng1_gt_reaffirmed":gtpass,"gt_synthesis_used":False,"status":"PASS" if gtpass else "FAIL"});write(res/"p1_probe.json",{**common,"captured_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"observed_memtotal_bytes":mb,"observed_memavailable_bytes":vals.get("MemAvailable",0)*1024,"observed_swaptotal_bytes":sb,"observed_swapfree_bytes":vals.get("SwapFree",0)*1024,"boot_id":boot["stdout"].strip(),"contract_checks":cchecks,"platform_checks":nchecks,"gt_rows":gtrows,"status":"PASS" if passed else "FAIL"});write(res/"p1_reaffirmation_decision.json",{**common,"contract_v0_3_reaffirmed":cp,"ns2_platform_reaffirmed":np,"ng1_gt_reaffirmed":gtpass,"track_n_authorized_after_p1":passed,"official_track_n_invocations_so_far":0,"status":"PASS" if passed else "FAIL"})
 print(json.dumps({"status":"PASS" if passed else "FAIL","memtotal":mb,"swap":sb,"boot_id":boot["stdout"].strip(),"gt_files_match":sum(r["status"]=="MATCH" for r in gtrows)},sort_keys=True));return 0 if passed else 2
if __name__=="__main__":raise SystemExit(main())
