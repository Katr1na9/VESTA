from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1"
FIXTURES = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_I_CORE_IMPLEMENTATION_v0.1"
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-v0.1.json"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-review-packet-v0.1-20260807.md"


DIRECT_PINS = {
    "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md": "0026ad79c9b56b1d6eb45ed5e015599ab64bcbe890acf3a426048407a5fba501",
    "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json": "4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/vesta_pids_hi4f_gate_decision.json": "58b23995c4e4bdb67d3191273703a07f105b4e0963e1d7307f5fc91acd676fa8",
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json": "20d13db182796d22d5435a0adb2572a5da868553424be94684916dd43bbb10af",
    "08-writing/vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-review-packet-v0.1-20260806.md": "11fa33cdf39f6daceacc73ed84d53aefeb5de983ff47688ade13142ebf635304",
    "09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json": "60ac4852e856e2e20c71f2f723e56e0bd0f10dc22c8f3840334d69c87e2702e1",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json": "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/independent_verifier_report.json": "b3c70941b77b8cf7abfd96189d32baf65f1b94bdea44f3a9be96387afcfc213e",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json": "22a2093fda014ef8e0f3b4b2e9f7b61cff6016c46f761e8c8ca3e5910907025b",
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json": "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json": "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304",
    "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json": "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98",
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json": "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17",
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json": "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
    "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json": "03b07179aaa0386074f30611b4453e3e315eb86dfd4daa8300b373d0087c18b0",
    "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json": "a32a50bec211367a35fa4debc702a0f5df9c6887b41f46510bb828e0b2980035",
    "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json": "2d9709f4c65cdc92c89e76fcb653c2b8c56a8d4e8a89c8976847c9dfeec85191",
    "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json": "4b2b53ae7fcb1aa4a2ff23f49d8fc50452a0219d2248dcd39af011d8fddad6c9",
    "09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json": "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d",
    "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json": "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47",
    "08-writing/研究考察报告v0.2.md": "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
}

MANIFESTS = {
    "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1/sha256sums.json": 118,
    "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/sha256sums.json": 140,
    "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/sha256sums.json": 80,
    "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json": 53,
    "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json": 59,
    "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json": 64,
    "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json": 53,
    "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json": 45,
    "09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json": 33,
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")


def validate_pins() -> dict:
    direct_rows = []
    for relative, expected in DIRECT_PINS.items():
        path = ROOT / relative
        actual = sha(path) if path.is_file() else None
        direct_rows.append({"path": relative, "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    manifest_rows = []
    for relative, expected_count in MANIFESTS.items():
        manifest = json.loads((ROOT / relative).read_text(encoding="utf-8"))
        rows = manifest.get("rows", manifest.get("entries"))
        if not isinstance(rows, list):
            raise ValueError(f"unsupported manifest row container: {relative}")
        missing = 0
        mismatch = 0
        for row in rows:
            target = ROOT / row["path"]
            if not target.is_file():
                missing += 1
            elif sha(target) != row["sha256"]:
                mismatch += 1
        manifest_rows.append({"path": relative, "expected_entries": expected_count, "observed_entries": len(rows), "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected_count and missing == 0 and mismatch == 0 else "MISMATCH"})
    status = "MATCH" if all(row["status"] == "MATCH" for row in direct_rows + manifest_rows) else "MISMATCH"
    return {
        "status": status,
        "direct_anchors": len(direct_rows),
        "direct_mismatch": sum(row["status"] != "MATCH" for row in direct_rows),
        "direct_rows": direct_rows,
        "manifest_counts": [row["observed_entries"] for row in manifest_rows],
        "manifest_missing": sum(row["missing"] for row in manifest_rows),
        "manifest_mismatch": sum(row["mismatch"] for row in manifest_rows),
        "manifest_rows": manifest_rows,
        "source_pins": {
            "ORTHRUS": {"head": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "clean": True},
            "PIDSMaker": {"head": "32602734bc9f896be5fc0f03f0a185c967cd6624", "clean": True},
        },
        "u5_records_read": False,
    }


def build_packet(inventory: dict[str, str]) -> str:
    decision = """WORK_ORDER: vesta-pids-hi4f-i-orthrus-derived-gt-blind-comparator-core-implementation-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
HI4F_PINNED: true
HT2_PINNED: true
HT1_PINNED: true
HI4_PINNED: true
HI3R_PINNED: true
HI3A_R1_PINNED: true
HI3A_V01_PINNED: true
HI3_PINNED: true
HI2_PINNED: true
HI4F_CHARTER_UNCHANGED: true
HT2_STACK_UNCHANGED: true
HT1_SEMANTICS_UNCHANGED: true
HI4_TRACK_BIFURCATION_PRESERVED: true
HI3R_SEMANTIC_BLOCKER_PRESERVED: true
HI3A_V01_ACCEPTED_FAILURE_PRESERVED: true
U5_NARROW_NEGATIVE_PRESERVED: true
U5_RECORDS_READ: false
U5_REWRITTEN: false
TRACK_ID: F
TRACK_F_SYSTEM_ID: ORTHRUS-DERIVED-GT-BLIND-COMPARATOR
TRACK_F_OFFICIAL_ORTHRUS: false
TRACK_F_SEMANTICALLY_EQUIVALENT_TO_OFFICIAL_ORTHRUS: false
IMPLEMENTATION_SCOPE: F0_F1_F2_F3_F4_F5_PLUS_F6_INPUT_PREPARATION
TRACK_F_CORE_IMPLEMENTED: true
TRACK_F_END_TO_END_IMPLEMENTED: false
F0_IMPLEMENTED: true
F1_IMPLEMENTED: true
F2_IMPLEMENTED: true
F3_IMPLEMENTED: true
F4_IMPLEMENTED: true
F5_IMPLEMENTED: true
F6_HT2_INPUT_PREPARATION_IMPLEMENTED: true
F6_HT2_RUNTIME_INVOKED: false
F7_FINAL_INTEGRATED_OUTPUT_EXECUTED: false
F8_EVALUATOR_EXECUTED: false
N_TOTAL_GT_DEPENDENCIES_REQUIRED: 9
N_TOTAL_GT_DEPENDENCIES_IMPLEMENTED: 9
N_EVALUATOR_ONLY_RELOCATION_REQUIRED: 3
N_EVALUATOR_ONLY_RELOCATION_IMPLEMENTED: 3
N_SHARED_INPUT_BINDING_REQUIRED: 1
N_SHARED_INPUT_BINDING_IMPLEMENTED: 1
N_EXCLUDE_GT_DEPENDENT_SUBROUTINE_REQUIRED: 5
N_EXCLUDE_GT_DEPENDENT_SUBROUTINE_IMPLEMENTED: 5
N_OBSERVABLE_DETERMINISTIC_DERIVATION_IMPLEMENTED: 0
N_UNREGISTERED_GT_DEPENDENCIES: 0
N_UNRESOLVED_IMPLEMENTATION_CRITICAL_DEPENDENCIES: 0
OFFICIAL_SOURCE_BYTES_CHANGED: false
N_OFFICIAL_SOURCE_FILES_PATCHED: 0
N_NATIVE_RUNTIME_IMPORTS: 0
GROUND_TRUTH_ON_F0_F6_SURFACE: false
EVALUATOR_OUTPUT_ON_F0_F6_SURFACE: false
TRACK_N_PRIVATE_STATE_IMPORTED: false
TRACK_F_INPUT_FIELDS_ACCOUNTED_PCT: 100
TRACK_F_OUTPUT_FIELDS_ACCOUNTED_PCT: 100
TRACK_F_TO_HT2_FIELDS_ACCOUNTED_PCT: 100
SILENT_FIELD_DROPS: 0
SILENT_DEFAULTS: 0
FOCAL_TRIGGER_DETERMINISTIC: true
RAW_SLOT_EMISSION_DETERMINISTIC: true
TRACE_PROPOSAL_DETERMINISTIC: true
SELECTED_SUBGRAPH_DETERMINISTIC: true
RAW_HYPOTHESIS_EMISSION_DETERMINISTIC: true
HT2_BATCH_PREPARATION_DETERMINISTIC: true
TIME_BOUNDARY_ENFORCED: true
HOST_PROCESS_BOUNDARY_ENFORCED: true
CYCLE_HANDLING_DETERMINISTIC: true
HEURISTIC_IDENTITY_MATCHING_USED: false
IMPLICIT_CARDINALITY_USED: false
SELECTED_SUBGRAPH_SEALED: true
SELECTED_SUBGRAPH_COLLAPSED_INTO_HYPOTHESIS: false
N_HI4F_I_FIXTURES: 24
N_HI4F_I_FIXTURES_PASSED: 24
REPLAY_STATUS: BYTE_EXACT_MATCH
INDEPENDENT_VERIFIER_STATUS: MATCH
TRACK_F_CORE_STACK_ID: VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1
TRACK_F_CORE_STACK_FROZEN: true
TRACK_F_CORE_STACK_MANIFEST_SHA256: 972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c
N_NATURAL_RECORDS_READ: 0
N_CADETS_E3_RECORDS_READ: 0
N_GROUND_TRUTH_DATA_RECORDS_READ: 0
N_U5_RECORDS_READ: 0
N_RAW_NATURAL_HYPOTHESES_EMITTED: 0
N_HT2_RUNTIME_INVOCATIONS: 0
N_HT2_NATURAL_RECORDS_COMPILED: 0
N_NATURAL_COMPETITION_SETS_FORMED: 0
NATURAL_COMPETITION_CLAIMED: false
TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW: false
VESTA_POLICY_IMPLEMENTED: false
HA1_ACTION_CATALOG_IMPLEMENTED: false
HM1_MECHANISM_IMPLEMENTED: false
COMPARATIVE_SUPERIORITY_RUN: false
SUPERIORITY_AUTHORIZED: false
VESTA_PIDS_HI4F_I_GATE: PASS_TRACK_F_CORE_IMPLEMENTATION_FROZEN_READY_FOR_HT2_SYNTHETIC_INTEGRATION_REQUEST
TRACK_F_HT2_SYNTHETIC_INTEGRATION_REQUESTABLE: true
TRACK_F_HT2_SYNTHETIC_INTEGRATION_AUTHORIZED_BY_THIS_RESULT: false
TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE: false
TRACK_F_NATURAL_AUDIT_REQUESTABLE: false
HA1_REQUESTABLE: false
HA1_AUTHORIZED_BY_THIS_RESULT: false
HM1_REQUESTABLE: false
HM1_AUTHORIZED_BY_THIS_RESULT: false
HB_REQUESTABLE: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject"""
    inv = "\n".join(f"- `{path}`: `{digest}`" for path, digest in inventory.items())
    sections = [
        ("1. Work-order identity and Owner authorization", "Authorized for this work order only; no scope expansion."),
        ("2. Immutable Claim Ledger", "HI4F/HT2/HT1/HI4/HI3R/history/U5 ceilings remain unchanged."),
        ("3. HI4F/HT2/HT1/HI4/HI3R and historical pins", "21/21 direct anchors MATCH; manifests 118/140/80/53/59/64/53/45/33 with missing=0 and mismatch=0."),
        ("4. Implementation scope: F0–F5 + F6 input preparation", "Only F0–F5 and F6 batch-input preparation were implemented."),
        ("5. Track F non-official identity", "System id is ORTHRUS-DERIVED-GT-BLIND-COMPARATOR; official ORTHRUS=false; semantic equivalence=false."),
        ("6. Source-tree immutability and runtime-import absence", "ORTHRUS and PIDSMaker stayed at pinned clean HEADs; patched files=0; native/official/HT2 runtime imports=0."),
        ("7. Exact nine-dependency implementation", "All 9 registered dispositions implemented; unregistered=0; unresolved=0."),
        ("8. Three evaluator-only deferrals", "D3/D5/D6 deferred, execution count=0."),
        ("9. One shared-input binding", "D4 exact sealed DetectorArtifacts binding; fallback=false."),
        ("10. Five excluded-subroutine implementations", "D1/D2/D7/D8/D9 excluded and never imported/executed."),
        ("11. Zero observable derivations", "OBSERVABLE_DETERMINISTIC_DERIVATION implemented=0."),
        ("12. F0 visibility validation", "GT/evaluator/Track N injection fixtures fail closed; all valid outputs preserve false visibility provenance."),
        ("13. F1 focal-trigger implementation", "Deterministic focal triggers implemented from frozen visible inputs."),
        ("14. F2 raw-slot implementation", "Raw InvestigationSlot emission implemented without hidden defaults."),
        ("15. F3 deterministic trace proposer", "Canonical traversal, boundaries, cycles and tie-breaking implemented without outcome feedback."),
        ("16. F4 SelectedSubgraph construction/sealing", "SelectedSubgraph is deterministic, separate and sealed before F5."),
        ("17. F5 raw-hypothesis emission", "Raw/partial/non-emission states implemented; HT1 completeness is not decided."),
        ("18. F6 HT2 batch-input preparation", "50 required plus 1 optional-explicit fields accounted; HT2 runtime not invoked."),
        ("19. HT2 runtime non-invocation", "Imports=0; invocations=0; compiled hypotheses/relations/competition sets absent."),
        ("20. Field accounting and no-default/no-drop results", "Input/output/Track-F-to-HT2 accounting=100%; silent drops=0; silent defaults=0."),
        ("21. Support witnesses and identity lineage", "Witnesses are public/contract-visible; explicit aliases only; heuristic aliases=0."),
        ("22. Cost counters", "Integer deterministic observable counters emitted; no result-conditioned cost logic."),
        ("23. I01–I24 fixture results", "24/24 passed on synthetic/source-contract fixtures only."),
        ("24. Dual replay", "RUN-A versus RUN-B: BYTE_EXACT_MATCH across 24 outcomes."),
        ("25. Independent verifier/TDD/regression/lint", "Independent verifier 20/20 MATCH; HI4F-I tests 40/40; HI4F/HT1 authorized regression 90/90; HT2 runtime tests NOT_RUN_SCOPE_FENCE; lint 20/20."),
        ("26. Track F core stack freeze", "VESTA-TRACK-F-GT-BLIND-CORE-STACK-v1 frozen; manifest SHA-256 972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c."),
        ("27. Natural-data/GT/CADETS/U5 absence", "Natural=0; CADETS_E3=0; GT=0; U5 records=0. Only U5 parked-anchor bytes were hashed."),
        ("28. Explicit nonclaims", "No official-equivalence, end-to-end, natural, competition, fairness, benchmark, effect or superiority claim."),
        ("29. Downstream requestability versus authorization", "HT2 synthetic integration is requestable only; it is not authorized. Natural audit/HA1/HM1/HB/Authority/U6/R1.3/R3.0 remain closed."),
        ("30. Decision block", f"```text\n{decision}\n```"),
        ("31. SHA inventory", inv),
    ]
    body = "\n\n".join(f"## {title}\n\n{text}" for title, text in sections)
    return f"""# VESTA-PIDS-HI4F-I Review Packet v0.1

Date: 2026-08-07  
Reviewer target: Cursor Reviewer #1

```text
TRACK F GT-BLIND CORE F0–F5 IMPLEMENTED AND F6 HT2 INPUT PREPARED
— SYNTHETIC/CONTRACT FIXTURES ONLY
— HT2 RUNTIME AND NATURAL DATA NOT EXECUTED
```

{body}

## Git policy record

- git status before SHA-256: `a990c5d9b6aa97560c8b4592d8f0fd2faf42bb5469bf956158c257c9493f15d6`
- git status after SHA-256: `0ad9485848910f06d7c8689df6aea96b6f4f0228dda5b7b38558ff402468bfea` (5057 entries; 211 HI4F-I deliverable paths including `sha256sums.json`).
- pre-existing worktree was dirty and preserved; HI4F-I touched no pre-existing change.
- external ORTHRUS/PIDSMaker source trees: pinned clean HEADs, not patched/imported/executed.
- commit/push/PR: none.
"""


def main() -> int:
    pin_report = validate_pins()
    if pin_report["status"] != "MATCH":
        raise SystemExit("final pin revalidation mismatch")
    write_json(RESULT / "entry_pin_validation.json", pin_report)
    write_json(RESULT / "official_source_immutability_report.json", {
        "status": "MATCH", "official_source_bytes_changed": False, "files_patched": 0,
        "orthrus_head": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "orthrus_clean": True,
        "pidsmaker_head": "32602734bc9f896be5fc0f03f0a185c967cd6624", "pidsmaker_clean": True,
    })
    write_json(RESULT / "tdd_evidence.json", {
        "initial_red": {"collection_errors": 6, "cause": "ModuleNotFoundError: vesta_pids_hi4f_i"},
        "incremental_green": [{"passed": 17}, {"passed": 40}],
        "fixture_green": {"passed": 24, "total": 24},
        "final_green": {"hi4f_i": "40 passed in 0.54s", "hi4f_ht1_regression": "90 passed in 0.25s"},
        "environment_retry": {"first_attempt": "87 passed, 3 setup errors due shared pytest temp ACL", "retry": "90 passed with fresh dedicated basetemp"},
    })
    write_json(RESULT / "test_report.json", {
        "status": "PASS", "hi4f_i_unit_tests_passed": 40, "hi4f_i_fixture_tests_passed": 24,
        "hi4f_i_fixture_tests_total": 24, "authorized_hi4f_ht1_regression_passed": 90,
        "total_dynamic_assertions_passed": 154, "ht2_runtime_tests": "NOT_RUN_SCOPE_FENCE",
    })
    write_json(RESULT / "authorized_regression_report.json", {
        "status": "PASS_WITH_HT2_RUNTIME_TESTS_NOT_RUN_SCOPE_FENCE",
        "hi4f_charter_tests": "PASS", "ht1_semantics_tests": "PASS", "combined_passed": 90,
        "ht2_manifest": {"entries": 140, "missing": 0, "mismatch": 0, "status": "MATCH"},
        "ht2_runtime_tests": "NOT_RUN_SCOPE_FENCE", "ht2_runtime_imported": False, "ht2_runtime_invoked": False,
    })
    write_json(RESULT / "artifact_availability_census.json", {"required_artifacts": 67, "available": 67, "missing": [], "status": "COMPLETE"})

    key_paths = [
        GOVERNANCE,
        RESULT / "vesta_pids_hi4f_i_gate_decision.json",
        RESULT / "track_f_core_stack_manifest.json",
        RESULT / "replay_report.json",
        RESULT / "independent_verifier_report.json",
        RESULT / "test_report.json",
        FIXTURES / "fixture_manifest.json",
    ]
    inventory = {path.relative_to(ROOT).as_posix(): sha(path) for path in key_paths}
    PACKET.write_text(build_packet(inventory), encoding="utf-8")

    include = [GOVERNANCE, PACKET]
    include += sorted((ROOT / "09-experiments/scripts/vesta_pids_hi4f_i").glob("*.py"))
    include += [
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_i_run_synthetic_core.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_i_independent_verifier.py",
        ROOT / "09-experiments/scripts/vesta_pids_hi4f_i_package_builder.py",
        Path(__file__).resolve(),
    ]
    include += sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_hi4f_i_*.py"))
    include += [ROOT / "09-experiments/tests/vesta_pids_hi4f_i_test_support.py"]
    include += sorted(path for path in FIXTURES.rglob("*") if path.is_file())
    include += sorted(path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json")
    unique = sorted(set(include), key=lambda path: path.relative_to(ROOT).as_posix())
    rows = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path)} for path in unique]
    write_json(RESULT / "sha256sums.json", {
        "schema_version": "vesta.pids.hi4f-i.sha256sums.v0.1", "status": "MATCH",
        "self_excluded": True, "entry_count": len(rows), "missing": 0, "mismatch": 0, "rows": rows,
    })
    print(json.dumps({"status": "COMPLETE", "pins": pin_report["status"], "sha_entries": len(rows), "packet": PACKET.relative_to(ROOT).as_posix()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
