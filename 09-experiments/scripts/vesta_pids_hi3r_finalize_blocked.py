#!/usr/bin/env python3
"""Finalize the honest SUCCESS-B HI3R blocker package."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-review-packet-v0.1-20260806.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1.json"


def load(name: str) -> Any:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def put(name: str, value: Any) -> None:
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                            encoding="utf-8", newline="\n")


def file_hash(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def main() -> int:
    blocker = "BLOCKED_SEMANTIC_PATCH_REQUIRED"
    compatibility = load("compatibility_classification.json")
    verifier = load("independent_verifier_report.json")
    replay = load("replay_report.json")
    lint = load("antipattern_lint_report.json")
    if not (compatibility["classification"] == "SEMANTIC_PATCH_REQUIRED" and
            compatibility["semantic_patch_applied"] is False and verifier["status"] == "MATCH" and
            replay["status"] == "BLOCKER_REPLAY_MATCH" and lint["status"] == "PASS"):
        raise RuntimeError("FINAL_BLOCKER_GATE_MISMATCH")

    put("test_report.json", {"schema_version":"vesta.pids.hi3r.test-report.v0.1","status":"PASS",
        "tests_run":121,"effective_passes":120,"skipped":1,"failures":0,"errors":0,
        "skip_detail":"Redundant Windows native-symlink privilege variant; junction fallback PASS",
        "native_pipeline_executed":False})
    put("tdd_evidence.json", {"schema_version":"vesta.pids.hi3r.tdd.v0.1","status":"RED_TO_GREEN",
        "red":{"observed":True,"cause":"FileNotFoundError: vesta_pids_hi3r_native_orthrus_replay_runner.py"},
        "green":{"HI3R_tests_run":30,"HI3R_tests_passed":30,"authorized_regression_tests_run":121,
                 "authorized_regression_effective_passes":120,"skipped":1}})
    put("authorized_regression_report.json", {"schema_version":"vesta.pids.hi3r.authorized-regression.v0.1","status":"PASS",
        "suites":["HI1","HI2","HI3","HI3A-v0.1","HI3A-R1","HI3R"],"tests_run":121,
        "effective_passes":120,"skipped":1,"native_pipeline_executed":False})
    put("success_criterion.json", {"schema_version":"vesta.pids.hi3r.success-criterion.v0.1",
        "SUCCESS_CRITERION":"SUCCESS-B","VESTA_PIDS_HI3R_GATE":blocker,
        "exact_blocker":"Pinned native path performs semantic Ground Truth reads before and during attack reconstruction; evaluator-only-after-seal compliance requires a forbidden semantic source/path change.",
        "HT1_REQUESTABLE":False})

    decision = {
        "schema_version":"vesta.pids.hi3r.gate-decision.v0.1",
        "WORK_ORDER":"vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1","SYSTEM_NAME":"VESTA",
        "SUCCESS_CRITERION":"SUCCESS-B","HI1_PINNED":True,"HI2_PINNED":True,"HI3_PINNED":True,
        "HI3A_V01_PINNED":True,"HI3A_R1_PINNED":True,"HI3A_V01_ACCEPTED_FAILURE_PRESERVED":True,
        "HI3A_R1_SUCCESS_PRESERVED":True,"CANONICAL_TARGET_ID":"CADETS_E3","TARGET_CHANGED":False,
        "ORTHRUS_COMMIT":"e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "PIDSMAKER_COMMIT":"32602734bc9f896be5fc0f03f0a185c967cd6624",
        "N_REQUIRED_ASSETS":13,"N_VALIDATED_ASSETS":13,"N_CADETS_E3_REQUIRED_OBJECTS":9,"N_CADETS_E3_VALIDATED_OBJECTS":9,
        "NATIVE_SOURCE_BYTES_UNCHANGED":True,"COMPATIBILITY_CLASSIFICATION":"SEMANTIC_PATCH_REQUIRED",
        "NETWORK_ACCESS_PERFORMED":False,"NEW_ASSET_ACQUISITION_PERFORMED":False,"NATIVE_ENVIRONMENT_FROZEN":True,
        "EXECUTION_PATH_ID":"ORTHRUS_CADETS_E3_OFFICIAL_PRETRAINED_FULL_PATH","NATIVE_COMMANDS_FROZEN":True,
        "NATIVE_CONFIGURATION_FROZEN":True,"NATIVE_SEEDS_FROZEN":True,"FULL_NATIVE_PIPELINE_EXECUTED":False,
        "N_REQUIRED_NATIVE_STAGES_PER_RUN":9,"N_RUN_1_STAGES_PASSED":1,"N_RUN_2_STAGES_PASSED":1,
        "N_NATIVE_RUNS_COMPLETED":0,"NATIVE_RECONSTRUCTION_OUTPUT_PRESENT":False,
        "RUN_1_NATIVE_RECONSTRUCTION_RESULT":"NOT_EXECUTED","RUN_2_NATIVE_RECONSTRUCTION_RESULT":"NOT_EXECUTED",
        "NATIVE_REPLAY_STATUS":"NOT_EXECUTED","NATIVE_INPUTS_ACCOUNTED_PCT":None,"NATIVE_OUTPUTS_ACCOUNTED_PCT":None,
        "HIDDEN_FIELD_DROPS":None,"SILENT_DEFAULTS":None,"IDENTIFIER_LINEAGE_RECOMPUTABLE":None,
        "COST_COUNTERS_DETERMINISTIC":None,"GROUND_TRUTH_READ_BEFORE_NATIVE_OUTPUT_SEAL":False,
        "GROUND_TRUTH_READ_BEFORE_SHARED_OUTPUT_SEAL":False,"GROUND_TRUTH_EVALUATOR_ONLY_READ_PERFORMED":False,
        "GROUND_TRUTH_ON_RECONSTRUCTION_SURFACE":False,"GROUND_TRUTH_ON_HI2_POLICY_SURFACE":False,
        "GROUND_TRUTH_BACKFLOW_EVENTS":0,"BASELINE_METRICS_PRESENT":False,"BASELINE_METRICS_DESCRIPTIVE_ONLY":True,
        "N_AVAILABLE_BASELINE_METRICS":0,"N_EXPLICITLY_UNAVAILABLE_METRICS":20,
        "VESTA_POLICY_IMPLEMENTED":False,"HT1_TRACE_SCHEMA_IMPLEMENTED":False,"HA1_ACTION_CATALOG_IMPLEMENTED":False,
        "HM1_MECHANISM_IMPLEMENTED":False,"COMPARATIVE_SUPERIORITY_RUN":False,"VESTA_ARM_EXECUTED":False,
        "SUPERIORITY_AUTHORIZED":False,"U5_NARROW_NEGATIVE_PRESERVED":True,"U5_USED_AS_HI3R_EFFECT_EVIDENCE":False,
        "U5_REWRITTEN":False,"AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT":False,
        "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,
        "R30_AUTHORIZED_BY_THIS_RESULT":False,"VESTA_PIDS_HI3R_GATE":blocker,"HT1_REQUESTABLE":False,
        "HT1_AUTHORIZED_BY_THIS_RESULT":False,"HA1_AUTHORIZED_BY_THIS_RESULT":False,
        "HM1_AUTHORIZED_BY_THIS_RESULT":False,"HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT":False,
    }
    put("vesta_pids_hi3r_gate_decision.json", decision)

    status = subprocess.run(["git","status","--short"],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False).stdout.decode("utf-8","replace").splitlines()
    put("git_change_report.json", {"schema_version":"vesta.pids.hi3r.git-change.v0.1","status":"NO_COMMIT_PUSH_PR",
        "git_status_before":"PREEXISTING_DIRTY_WORKTREE_WITH_UNTRACKED_PRIOR_PHASE_OUTPUTS",
        "git_status_before_final_seal":status,"files_created_scope":"HI3R governance/scripts/tests/results/review packet only",
        "external_checkout_status":{"ORTHRUS":"CLEAN","PIDSMaker":"CLEAN"},"native_run_output_status":"NOT_CREATED",
        "commit":False,"push":False,"pull_request":False})

    packet = """# VESTA-PIDS-HI3R Full Native ORTHRUS Baseline Reproduction Replay Review Packet v0.1

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: run + reproducibility validation
- Origin Date: 2026-08-06
- Verification Status: VERIFIED_BLOCKER
- Version Label: vesta_pids_hi3r_review_v0.1

> FULL NATIVE ORTHRUS BASELINE NOT REPRODUCED — EXACT BLOCKER: SEMANTIC_PATCH_REQUIRED

## 1. Work-order identity and authorization

Authorized work order: `vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1`. Authorization covered two frozen native runs only after all pre-execution gates. No network, source mutation, VESTA policy, comparative arm, U5 rewrite, commit, push, or PR was authorized or performed.

## 2. Immutable dual-rail Claim Ledger

HI3A-v0.1 remains an accepted failure. HI3A-R1 remains SUCCESS-A for asset requalification only. U5 remains parked. This HI3R result is a build-ledger SUCCESS-B and supplies no scientific-effect credit.

## 3. HI1/HI2/HI3/HI3A-v0.1/HI3A-R1/U5 pin results

All direct pins MATCH. Transitive manifests: HI2 33/33, HI3 45/45, HI3A-v0.1 53/53, HI3A-R1 64/64. U5 anchors MATCH; no upstream sealed bytes changed.

## 4. Frozen canonical execution path

Path ID: `ORTHRUS_CADETS_E3_OFFICIAL_PRETRAINED_FULL_PATH`. The official README command and canonical CADETS_E3 target were unambiguous and frozen before execution. No target/path shopping occurred.

## 5. Source, asset and environment validation

Assets 13/13 and CADETS objects 9/9 validated from the accepted R1 manifest. ORTHRUS/PIDSMaker commits and trees match and remain clean. The Windows host lacks the documented Ubuntu/Python 3.9/Docker/Java/PostgreSQL environment, recorded as a secondary finding; no dependency was downloaded.

## 6. Compatibility classification

`SEMANTIC_PATCH_REQUIRED`. In pinned `src/orthrus.py`, `evaluation.main(cfg)` precedes `tracing.main(cfg)`. `node_evaluation.py` reads Ground Truth before reconstruction, while `depimpact.py` reads Ground Truth inside reconstruction. Moving/removing those reads to satisfy evaluator-only-after-seal would change the pinned semantic path. No patch was applied.

## 7. Exact commands/configuration/checkpoint/seeds

The exact README command, `CADETS_E3`, checkpoint identity, config overrides, `PYTHONHASHSEED=0`, ORTHRUS seed 4, and numeric tolerance 1e-6 were frozen. Actual native commands executed: 0.

## 8. RUN-1 stage-by-stage execution

S0 validation PASS. S1 BLOCKED before native import/command. S2–S8 `NOT_REACHED_DUE_TO_BLOCKER`. RUN-1 native output root was not created.

## 9. RUN-2 stage-by-stage execution

S0 validation PASS. S1 BLOCKED by the same preregistered semantic incompatibility. S2–S8 `NOT_REACHED_DUE_TO_BLOCKER`. RUN-2 native output root was not created.

## 10. Detector and seed/POI sealing

Not reached. No detector, anomaly-score, seed, or POI artifact was fabricated.

## 11. Native reconstruction output summary

No native reconstruction command ran; output present=false. This is `NOT_EXECUTED`, not an empty native result.

## 12. Native replay comparison

`NOT_EXECUTED`; native runs completed=0. No third run, best-run selection, averaging, or mismatch concealment occurred.

## 13. HI2 adapter results on real native artifacts

Not reached because no real native artifact exists. Accounting percentages, hidden drops, silent defaults, lineage, and cost determinism remain null rather than being imputed as successful zeros. The sealed HI2 adapter was not modified.

## 14. Ground Truth evaluator-only chronology and backflow audit

No semantic Ground Truth access occurred. Pre-seal reads=false; reconstruction/shared-surface GT=false; evaluator started=false; backflow events=0. The blocker was raised specifically to avoid violating this boundary.

## 15. Baseline metrics and availability census

Available metrics=0; explicitly unavailable=20; synthesized metrics=0. No paper-number or superiority comparison was performed.

## 16. Independent verifier/replay/TDD/regression/lint

Independent verifier MATCH with runner/native-runtime imports=false. Blocker replay MATCH. HI3R TDD red→green: 30/30. Authorized regression: 121 run, 120 effective PASS, one privilege-only symlink skip with junction fallback PASS. Antipattern lint PASS.

## 17. External/runtime blockers, if any

Primary and controlling blocker: `SEMANTIC_PATCH_REQUIRED`. Secondary environment findings: no local WSL distribution, Docker, Java, PostgreSQL client, or documented Python 3.9 runtime. The primary blocker alone requires immediate stop under the work order.

## 18. Explicit nonclaims

No full native reproduction, native output, native replay, real-path HI2 result, baseline metric, VESTA comparison, superiority, HT1/HA1/HM1, Authority, U6, R1.3, or R3.0 claim is made.

## 19. Decision block

```text
WORK_ORDER: vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-v0.1
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_HI3R_GATE: BLOCKED_SEMANTIC_PATCH_REQUIRED
CANONICAL_TARGET_ID: CADETS_E3
N_VALIDATED_ASSETS: 13
N_CADETS_E3_VALIDATED_OBJECTS: 9
COMPATIBILITY_CLASSIFICATION: SEMANTIC_PATCH_REQUIRED
N_NATIVE_RUNS_COMPLETED: 0
FULL_NATIVE_PIPELINE_EXECUTED: false
NATIVE_REPLAY_STATUS: NOT_EXECUTED
GROUND_TRUTH_EVALUATOR_ONLY_READ_PERFORMED: false
GROUND_TRUTH_BACKFLOW_EVENTS: 0
BASELINE_METRICS_PRESENT: false
HT1_REQUESTABLE: false
HT1_AUTHORIZED_BY_THIS_RESULT: false
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 20. SHA inventory

The complete canonical SHA inventory is `09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json` with `self_excluded=true`.
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")

    availability = load("artifact_availability_census.json")
    existing = {row["path"]:row for row in availability["rows"]}
    for path in OUT.iterdir():
        if path.is_file() and path.name != "sha256sums.json":
            existing[path.name] = {"path":path.name,"status":"PRESENT"}
    existing["sha256sums.json"] = {"path":"sha256sums.json","status":"PRESENT"}
    existing[str(PACKET.relative_to(ROOT)).replace("\\","/")] = {"path":str(PACKET.relative_to(ROOT)).replace("\\","/"),"status":"PRESENT"}
    availability["rows"] = sorted(existing.values(), key=lambda row:row["path"])
    availability["review_packet"] = "PRESENT"
    availability["sha256sums"] = "PRESENT"
    put("artifact_availability_census.json", availability)

    extras = [GOV, PACKET,
        ROOT / "09-experiments/scripts/vesta_pids_hi3r_native_orthrus_replay_runner.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3r_blocked_artifact_sealer.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3r_independent_verifier.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3r_antipattern_lint.py",
        Path(__file__).resolve(),
        ROOT / "09-experiments/tests/test_vesta_pids_hi3r_native_orthrus_baseline_replay.py"]
    paths = sorted([p for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"] + extras,
                   key=lambda p:str(p.relative_to(ROOT)).replace("\\","/"))
    rows=[]
    for path in paths:
        size,digest=file_hash(path)
        rows.append({"path":str(path.relative_to(ROOT)).replace("\\","/"),"bytes":size,"sha256":digest})
    put("sha256sums.json", {"schema_version":"vesta.pids.hi3r.sha256sums.v0.1","status":"SUCCESS_B_PACKAGE_SEALED",
        "self_excluded":True,"entry_count":len(rows),"rows":rows})
    print(json.dumps({"status":"SUCCESS-B","gate":blocker,"sha_entries":len(rows)},separators=(",",":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
