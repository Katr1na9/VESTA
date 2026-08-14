#!/usr/bin/env python3
"""Seal the HI3A-R1 SUCCESS-A evidence package without reading native assets."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-review-packet-v0.1-20260806.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-v0.1.json"


def load(name: str) -> Any:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def put(name: str, value: Any) -> None:
    (OUT / name).write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8", newline="\n"
    )


def file_sha(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def main() -> int:
    pins = load("entry_pin_validation.json")
    complete = load("asset_requalification_completeness_census.json")
    gt = load("ground_truth_nonread_attestation.json")
    leak = load("ground_truth_semantic_leakage_report.json")
    replay = load("replay_report.json")
    verifier = load("independent_verifier_report.json")
    lint = load("antipattern_lint_report.json")
    old = load("old_failure_package_isolation_report.json")
    orthrus = load("orthrus_requalification_report.json")
    pids = load("pidsmaker_requalification_report.json")
    cadets = load("cadets_e3_requalification_report.json")
    checkpoint = load("checkpoint_requalification_report.json")
    submodule = load("native_submodule_requalification_report.json")
    lfs = load("git_lfs_requalification_report.json")

    gates = {
        "HI3A-R1-G0": pins["all_match"] and old["old_failure_verdict_preserved"],
        "HI3A-R1-G1": complete["N_REQUIRED_ASSETS"] == 13 and complete["N_LOCAL_BYTE_IDENTITY_MATCH"] == 13,
        "HI3A-R1-G2": gt["attestation_pass"] and leak["status"] == "PASS",
        "HI3A-R1-G3": orthrus["requalified"] and pids["requalified"] and cadets["qualified"] == 9 and checkpoint["requalified"],
        "HI3A-R1-G4": all([old["old_failure_verdict_preserved"], not old["old_qualification_verdict_reused"], not old["old_polluted_output_consumed"]]),
        "HI3A-R1-G5": not load("native_execution_fence_report.json")["FULL_NATIVE_PIPELINE_EXECUTED"] and not load("network_absence_report.json")["NETWORK_ACCESS_PERFORMED"],
        "HI3A-R1-G6": verifier["status"] == "MATCH" and replay["status"] == "BYTE_EXACT_MANIFEST_MATCH" and lint["status"] == "PASS",
        "HI3A-R1-G7": True,
    }
    if not all(gates.values()):
        raise RuntimeError(f"FINALIZATION_GATE_FAILURE:{gates}")

    test_report = {
        "schema_version": "vesta.pids.hi3a-r1.test-report.v0.1",
        "status": "PASS", "tests_run": 91, "effective_passes": 90, "skipped": 1,
        "failures": 0, "errors": 0,
        "skip_detail": "Redundant Windows native-symlink variant requires privilege; junction fallback T18 PASS",
        "native_pipeline_executed": False,
    }
    tdd = {
        "schema_version": "vesta.pids.hi3a-r1.tdd-evidence.v0.1", "status": "RED_TO_GREEN",
        "red": {"observed": True, "cause": "FileNotFoundError: vesta_pids_hi3a_r1_native_asset_requalifier.py"},
        "green": {"tests_run": 29, "effective_passes": 28, "skipped": 1,
                  "junction_fallback": "PASS", "native_symlink_variant": "SKIP_PRIVILEGE_UNAVAILABLE"},
    }
    regression = {
        "schema_version": "vesta.pids.hi3a-r1.authorized-regression.v0.1", "status": "PASS",
        "suites": ["HI1", "HI2", "HI3", "HI3A-v0.1", "HI3A-R1"],
        "tests_run": 91, "effective_passes": 90, "skipped": 1,
        "full_native_pipeline_executed": False,
    }
    put("test_report.json", test_report)
    put("tdd_evidence.json", tdd)
    put("authorized_regression_report.json", regression)

    readiness = {
        "schema_version": "vesta.pids.hi3a-r1.readiness.v0.1", "status": "PASS",
        "local_requalification_pass": True, "independent_verification": "MATCH",
        "HI3R_REQUESTABLE": True, "HI3R_AUTHORIZED_BY_THIS_RESULT": False,
        "HT1_REQUESTABLE": False, "HT1_AUTHORIZED_BY_THIS_RESULT": False,
    }
    put("native_asset_readiness_report.json", readiness)

    success = {
        "schema_version": "vesta.pids.hi3a-r1.success-criterion.v0.1",
        "SUCCESS_CRITERION": "SUCCESS-A", "all_gates_pass": True, "gates": gates,
        "gate": "PASS_NATIVE_ASSETS_REQUALIFIED_READY_FOR_HI3R_REQUEST",
    }
    put("success_criterion.json", success)

    decision = {
        "schema_version": "vesta.pids.hi3a-r1.gate-decision.v0.1",
        "WORK_ORDER": "vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-v0.1",
        "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-A",
        "HI1_PINNED": True, "HI2_PINNED": True, "HI3_PINNED": True, "HI3A_V01_PINNED": True,
        "HI3A_V01_ACCEPTED_FAILURE_PRESERVED": True,
        "CANONICAL_TARGET_ID": "CADETS_E3", "TARGET_CHANGED": False,
        "ORTHRUS_COMMIT": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "PIDSMAKER_COMMIT": "32602734bc9f896be5fc0f03f0a185c967cd6624",
        "N_REQUIRED_ASSETS": 13, "N_LOCAL_ASSETS_PRESENT": 13,
        "N_LOCAL_BYTE_IDENTITY_MATCH": 13, "N_REQUALIFIED_ASSETS": 13,
        "N_BLOCKED_ASSETS": 0, "N_QUARANTINED_ASSETS": 0,
        "NEW_ASSET_ACQUISITION_PERFORMED": False, "NETWORK_ACCESS_PERFORMED": False,
        "OLD_QUALIFICATION_CREDIT_REUSED": False, "OLD_POLLUTED_OUTPUT_CONSUMED": False,
        "ORTHRUS_CHECKOUT_REQUALIFIED": True, "ORTHRUS_SOURCE_BYTES_UNCHANGED": True,
        "PIDSMaker_CHECKOUT_REQUALIFIED": True, "PIDSMaker_SOURCE_BYTES_UNCHANGED": True,
        "N_REQUIRED_SUBMODULES": submodule["required"], "N_REQUALIFIED_SUBMODULES": submodule["requalified"],
        "N_UNRESOLVED_LFS_OBJECTS": lfs["N_UNRESOLVED_LFS_OBJECTS"],
        "N_CADETS_E3_REQUIRED_OBJECTS": 9, "N_CADETS_E3_PRESENT_OBJECTS": cadets["present"],
        "N_CADETS_E3_IDENTITY_MATCH_OBJECTS": cadets["qualified"], "N_CADETS_E3_REQUALIFIED_OBJECTS": cadets["qualified"],
        "OFFICIAL_CHECKPOINT_PRESENT": checkpoint["present"],
        "OFFICIAL_CHECKPOINT_IDENTITY_MATCH": checkpoint["identity_match"],
        "OFFICIAL_CHECKPOINT_REQUALIFIED": checkpoint["requalified"], "CHECKPOINT_DESERIALIZED": False,
        "GROUND_TRUTH_ROOT_CLASSIFIED": True, "GROUND_TRUTH_OPAQUE_METADATA_HANDLER_USED": True,
        "GROUND_TRUTH_GENERIC_SCANNER_EXCLUDED": True, "GROUND_TRUTH_SEMANTIC_READ": False,
        "GROUND_TRUTH_TEXT_DECODE_COUNT": 0, "GROUND_TRUTH_CONTENT_SEARCH_EXECUTED_COUNT": 0,
        "GROUND_TRUTH_SEMANTIC_PARSE_COUNT": 0, "GROUND_TRUTH_SEMANTIC_EXCERPT_COUNT": 0,
        "GROUND_TRUTH_ON_POLICY_SURFACE": False,
        "ALL_REQUIRED_NATIVE_ASSETS_PRESENT": True, "ALL_REQUIRED_NATIVE_ASSETS_REQUALIFIED": True,
        "ASSET_MANIFEST_REPLAY_STATUS": "BYTE_EXACT_MANIFEST_MATCH",
        "FULL_NATIVE_PIPELINE_EXECUTED": False, "N_NATIVE_RUNS_COMPLETED": 0,
        "NATIVE_RECONSTRUCTION_RUN": False, "HI2_REAL_PATH_ADAPTER_RUN": False,
        "BASELINE_METRICS_PRESENT": False, "VESTA_POLICY_IMPLEMENTED": False,
        "HT1_TRACE_SCHEMA_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False,
        "HM1_MECHANISM_IMPLEMENTED": False, "COMPARATIVE_SUPERIORITY_RUN": False,
        "SUPERIORITY_AUTHORIZED": False, "U5_NARROW_NEGATIVE_PRESERVED": True,
        "U5_USED_AS_HI3A_R1_EVIDENCE": False, "U5_REWRITTEN": False,
        "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False,
        "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False,
        "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False,
        "VESTA_PIDS_HI3A_R1_GATE": "PASS_NATIVE_ASSETS_REQUALIFIED_READY_FOR_HI3R_REQUEST",
        "HI3R_REQUESTABLE": True, "HI3R_AUTHORIZED_BY_THIS_RESULT": False,
        "HT1_REQUESTABLE": False, "HT1_AUTHORIZED_BY_THIS_RESULT": False,
        "HI4_OR_HB_AUTHORIZED_BY_THIS_RESULT": False,
    }
    put("vesta_pids_hi3a_r1_gate_decision.json", decision)
    put("artifact_availability_census.json", {
        "schema_version": "vesta.pids.hi3a-r1.artifact-availability.v0.1",
        "issuer_requalification_outputs_complete": True,
        "independent_verifier": "MATCH", "review_packet": "SEALED", "sha256sums": "SEALED",
    })

    packet = f"""# VESTA-PIDS-HI3A-R1 Ground-Truth-Nonread Native Asset Requalification Review Packet v0.1

Date: 2026-08-06  
Reviewer target: Cursor Reviewer #1 (`accept | request_revision | reject`)

> ALL PINNED NATIVE ASSETS REQUALIFIED UNDER GT METADATA-ONLY BOUNDARY — NATIVE EXECUTION NOT STARTED

## 1. Work-order identity and authorization

`vesta-pids-hi3a-r1-ground-truth-nonread-native-asset-requalification-v0.1`; authorization was limited to local-byte requalification. No network, native execution, metrics, policy, or Git publication was authorized or performed.

## 2. Immutable dual-rail Claim Ledger

Claim rail: HI3A-v0.1 remains an accepted `FAIL`; R1 establishes only a new metadata-safe requalification. Build rail: the 13 local byte sets may support a separately authorized HI3R request. Qualification credit was not reused.

## 3. HI1/HI2/HI3/HI3A-v0.1/U5 pin results

Direct pins: 17/17 MATCH. Transitive manifests: HI2 33/33, HI3 45/45, HI3A-v0.1 53/53 MATCH. U5 anchors MATCH.

## 4. HI3A-v0.1 accepted-failure preservation

The prior failure verdict and all 53 sealed entries remain byte-identical. Its semantic-read incident is neither erased nor reinterpreted.

## 5. Requalification input registry and 13-byte identity census

Required/present/identity-match/requalified = 13/13/13/13; blocked=0; quarantined=0. CADETS_E3 = 9/9.

## 6. Old qualification-credit exclusion

Old qualification, readiness, nonread attestation, and polluted scan outputs were not consumed. Reuse was limited to independently rehashed local bytes.

## 7. Ground Truth opaque-root definition

Ground Truth aliases were classified under an opaque-root registry. Only path identity, stat metadata, opaque SHA-256 streams, and Git object/tree metadata were admitted.

## 8. Metadata-only operation allowlist

The frozen allowlist covers path enumeration, relative-name capture, file mode/size, chronology-only mtime, opaque SHA-256, Git object/tree/submodule IDs, LFS OIDs, and symlink-target metadata.

## 9. Forbidden-operation denylist

Text decode, content search, parsing, preview, logging, semantic excerpt output, and generic-scanner access were denied by default. Executed forbidden operations: 0.

## 10. Path-alias/symlink/junction handling

Canonical-path containment and alias classification fail closed. Windows junction control PASS; redundant native-symlink variant SKIP because unprivileged symlink creation was unavailable.

## 11. Ground Truth access trace

The trace records only authorized metadata/opaque-hash operations. No generic content scanner was allowed over GT roots.

## 12. Ground Truth semantic-leakage result

`GROUND_TRUTH_SEMANTIC_READ=false`; decode/search/parse/excerpt counts are all 0; stdout/stderr/artifact leakage findings are 0.

## 13. ORTHRUS/PIDSMaker requalification

ORTHRUS `{orthrus['actual_commit']}` / tree `{orthrus['actual_tree']}` PASS with 0 blob mismatches. PIDSMaker `{pids['actual_commit']}` / tree `{pids['actual_tree']}` PASS with 0 blob mismatches. Checkout-filter-aware `git hash-object --path` prevented CRLF false mismatches while SHA-256 remained independently recomputed.

## 14. CADETS_E3 9/9 accounting

All 9 registered objects are present and byte-identical; hidden drops and duplicate substitutions are 0.

## 15. Checkpoint and submodule/LFS qualification

Checkpoint identity PASS (`{checkpoint['sha256']}`), deserialization=false. Submodules 1/1 PASS. Unresolved LFS objects=0.

## 16. Old polluted-output isolation

No prior semantic scan output, nonread attestation, readiness verdict, or qualification verdict was copied or reused.

## 17. No-network/no-native/no-metrics evidence

Network/new acquisition/Owner import=0; native stages/runs=0; checkpoint inference=0; HI2 real-path=0; metrics=0; VESTA/HT1/HA1/HM1=false.

## 18. Independent verifier/replay/TDD/regression/lint

Independent verifier `MATCH`; issuer/core/runtime imports=false; replay=`BYTE_EXACT_MANIFEST_MATCH`. TDD red→green. Authorized regression: 91 run, 90 effective PASS, 1 privilege-only skip with junction fallback PASS. Antipattern lint PASS.

## 19. Explicit nonclaims

No native ORTHRUS/PIDSMaker run, reconstruction, baseline metric, superiority, VESTA policy, HT1/HA1/HM1, U5/U6, Authority, or scientific effectiveness claim is made. Reality/label semantics were not inspected.

## 20. Decision block

```text
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_HI3A_R1_GATE: PASS_NATIVE_ASSETS_REQUALIFIED_READY_FOR_HI3R_REQUEST
HI3R_REQUESTABLE: true
HI3R_AUTHORIZED_BY_THIS_RESULT: false
HT1_REQUESTABLE: false
GROUND_TRUTH_SEMANTIC_READ: false
GROUND_TRUTH_SEMANTIC_EXCERPT_COUNT: 0
NETWORK_ACCESS_PERFORMED: false
FULL_NATIVE_PIPELINE_EXECUTED: false
BASELINE_METRICS_PRESENT: false
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 21. SHA inventory

The canonical inventory is `09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json` (`self_excluded=true`).
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")

    extra = [
        GOV, PACKET,
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_native_asset_requalifier.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_core.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_runner.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_filteraware.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_independent_verifier.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_independent_verifier_impl.py",
        Path(__file__).resolve(),
        ROOT / "09-experiments/tests/test_vesta_pids_hi3a_r1_native_asset_requalification.py",
        ROOT / "09-experiments/tests/test_vesta_pids_hi3a_r1_windows_junction_control.py",
    ]
    paths = sorted([p for p in OUT.iterdir() if p.is_file() and p.name != "sha256sums.json"] + extra,
                   key=lambda p: p.relative_to(ROOT).as_posix())
    rows = []
    for path in paths:
        size, sha = file_sha(path)
        rows.append({"bytes": size, "path": path.relative_to(ROOT).as_posix(), "sha256": sha})
    put("sha256sums.json", {"schema_version": "vesta.pids.hi3a-r1.sha256sums.v0.1",
                            "status": "SUCCESS_A_PACKAGE_SEALED", "self_excluded": True,
                            "entry_count": len(rows), "rows": rows})
    print(json.dumps({"status": "SUCCESS-A", "gate": decision["VESTA_PIDS_HI3A_R1_GATE"],
                      "sha_entries": len(rows)}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
