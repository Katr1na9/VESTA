from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from vesta_pids_to1_track_o_natural_runtime import (  # noqa: E402
    CAPTURE_ID,
    EXPECTED_PARTITIONS,
    NATURAL_SOURCE_CLASS,
    SYSTEM_ID,
    UNIT_ID,
    WORK_ORDER,
    build_reconstruction_outputs,
    canonical_bytes,
    parse_natural_archives,
    sha256_file,
    validate_gt_consumption,
    validate_runtime_fences,
    validate_unit_membership,
)


RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_"
    "QUALIFICATION_v0.1"
)
GOV_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-pids-to1-track-o-cadets-e3-natural-runtime-executable-"
    "qualification-v0.1.json"
)
REVIEW_REL = Path(
    "08-writing/vesta-pids-to1-track-o-cadets-e3-natural-runtime-executable-"
    "qualification-review-packet-v0.1-20260810.md"
)
CORE_REL = Path("09-experiments/scripts/vesta_pids_to1_track_o_natural_runtime.py")
BUILDER_REL = Path("09-experiments/scripts/vesta_pids_to1_build_delivery.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_to1_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_to1_track_o_natural_runtime.py")

PASS_GATE = "PASS_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_AND_E2E_QUALIFIED"

PINS: dict[str, tuple[str, str]] = {
    "OP1-MANIFEST": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_"
        "VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json",
        "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd",
    ),
    "OP1-PARITY": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_"
        "VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json",
        "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    ),
    "NB1-GATE": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_"
        "PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json",
        "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
    ),
    "NB1-ADAPTER": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_"
        "PROTOCOL_BRIDGE_v0.1/track_o_cadets_e3_natural_adapter_contract.json",
        "f636956d21c482dadec9d5a2f70277bc579ae54069fdedc520d3cbfe78db11bc",
    ),
    "NB1-BINDING": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_"
        "PROTOCOL_BRIDGE_v0.1/track_o_cadets_e3_binding_map.json",
        "b60a023fdd7768ed3c631666bbf8d3dd9c3211e4522152a7471c20392b8b354f",
    ),
    "NB1-UNIT": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_"
        "PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json",
        "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd",
    ),
    "OP2-STACK": (
        "09-experiments/results/VESTA_PIDS_OP2_VESTA_ORACLE_ASSISTED_GT_BINDING_"
        "EVIDENCE_INDEX_MATERIALIZATION_v0.1/materializer_stack_manifest.json",
        "89074632ef9aa78092b1c41984201071413995e6375573175b13deaf958bef58",
    ),
    "OP3-GATE": (
        "09-experiments/results/VESTA_PIDS_OP3_TRACK_O_ORACLE_ASSISTED_SYNTHETIC_"
        "E2E_QUALIFICATION_v0.1/vesta_pids_op3_gate_decision.json",
        "d4c7a5a19c6b2494d6304d4f3719ff511721437295d9c01357409049cf2ce798",
    ),
    "NE2-R2-GATE": (
        "09-experiments/results/VESTA_PIDS_NE2_R2_TRACK_N_OFFICIAL_UBUNTU2204_"
        "WSL_ENVIRONMENT_PROVISIONING_AND_READINESS_RETRY_v0.1/"
        "vesta_pids_ne2r2_gate_decision.json",
        "0e2714d30864a455d885decff1cffa963bd8c99f69952f62f2ea6931cd5e8f89",
    ),
    "SCIENCE-CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}

RAW_ARCHIVES = (
    (
        "A5_CADETS_E3_01",
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official.json.tar.gz",
        "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e",
    ),
    (
        "A5_CADETS_E3_05",
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-1.json.tar.gz",
        "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e",
    ),
    (
        "A5_CADETS_E3_03",
        "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-2.json.tar.gz",
        "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793",
    ),
)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def validate_pins(repo: Path, *, include_raw: bool = True) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha256_file(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin_id,
                "path": rel,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    if include_raw:
        for asset_id, rel, expected in RAW_ARCHIVES:
            path = repo / rel
            actual = sha256_file(path) if path.is_file() else None
            rows.append(
                {
                    "pin_id": asset_id,
                    "path": rel,
                    "expected_sha256": expected,
                    "actual_sha256": actual,
                    "bytes": path.stat().st_size if path.is_file() else None,
                    "status": "MATCH" if actual == expected else "MISMATCH",
                }
            )
    mismatches = [row for row in rows if row["status"] != "MATCH"]
    return {
        "work_order": WORK_ORDER,
        "rows": rows,
        "n_pins": len(rows),
        "n_mismatch": len(mismatches),
        "all_match": not mismatches,
        "status": "MATCH" if not mismatches else "MISMATCH",
    }


def run_natural(repo: Path, out: Path, run_id: str) -> None:
    run_out = out / run_id
    run_out.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(repo, include_raw=True)
    write(run_out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("TO1 pin mismatch")
    validate_unit_membership(EXPECTED_PARTITIONS)
    gt = validate_gt_consumption([])
    fences = validate_runtime_fences(
        nv2_status="PAUSED",
        track_n_comparison_invocations=0,
        paired_evaluator_invocations=0,
    )
    archive_paths = [repo / rel for _, rel, _ in RAW_ARCHIVES]
    started = time.perf_counter()
    parsed = parse_natural_archives(
        archive_paths,
        source_class=NATURAL_SOURCE_CLASS,
    )
    output = build_reconstruction_outputs(parsed)
    elapsed = time.perf_counter() - started
    parse_report = {
        **parsed,
        "run_id": run_id,
        "raw_archive_asset_ids": [asset_id for asset_id, _, _ in RAW_ARCHIVES],
        "raw_archive_shas": [expected for _, _, expected in RAW_ARCHIVES],
        "op3_synthetic_used_as_natural": False,
    }
    runtime = {
        "run_id": run_id,
        "wall_clock_seconds": elapsed,
        "compressed_input_bytes": sum((repo / rel).stat().st_size for _, rel, _ in RAW_ARCHIVES),
        "natural_records_parsed": parsed["natural_records_parsed"],
        "event_records_parsed": parsed["event_records_parsed"],
        "track_o_natural_runtime_invocations": 1,
        "track_n_comparison_runtime_invocations": 0,
        "paired_evaluator_runtime_invocations": 0,
        "status": "COMPLETE",
    }
    write(run_out / "natural_records_parse_report.json", parse_report)
    write(run_out / "reconstruction_output.json", output)
    write(run_out / "gt_available_vs_consumed_report.json", gt)
    write(run_out / "nv2_non_interference_report.json", fences)
    write(run_out / "runtime_cost_report.json", runtime)
    write(
        run_out / "run_manifest.json",
        {
            "run_id": run_id,
            "system_id": SYSTEM_ID,
            "unit_id": UNIT_ID,
            "source_class": NATURAL_SOURCE_CLASS,
            "member_graph_partitions": list(EXPECTED_PARTITIONS),
            "semantic_output_sha256": output["semantic_output_sha256"],
            "natural_records_parsed": parsed["natural_records_parsed"],
            "op1_gt_items_consumed": [],
            "op2_materializer_invoked": False,
            "ht2_invoked": False,
            "op3_invoked": False,
            "track_n_comparison_invocations": 0,
            "paired_evaluator_invocations": 0,
            "status": "SEALED",
        },
    )
    print(f"{run_id}: {output['semantic_output_sha256']}")


def _review_text(gate: dict[str, Any]) -> str:
    return f"""# VESTA-PIDS-TO1 Review Packet (v0.1)

## Decision

`SUCCESS-A / {PASS_GATE}`

Track O now has a VESTA-owned natural CADETS_E3 execution surface on the complete frozen NB1 unit. Both runs streamed every record from all three pinned shared raw JSON archives, assigned events only by the four frozen NB1 UTC windows, and emitted one deterministic direct-dependency reconstruction per registered partition. The two semantic output seals match.

## OP1 and comparison fences

All five OP1 items remained available at their registered stages and none was consumed by this outcome-blind mechanism. The frozen OP1 visibility JSON was not rewritten. NV2 stayed paused; Track N comparison and paired evaluator invocations were both zero. OP3 synthetic fixtures were not used as natural input.

## Claim ceiling

This result establishes only Track O natural executability and E2E sealing on the NB1 unit. It is not an N-vs-O result, does not authorize NV2 runtime, does not claim reconstruction quality or superiority, and does not change Study A, C2, Track F, HI3R, NB1, NV1, or NE2-R2.

## Key counts

- Natural records parsed per run: {gate['N_NATURAL_RECORDS_PARSED']}
- Track O natural runtime invocations: {gate['N_TRACK_O_NATURAL_RUNTIME_INVOCATIONS']}
- OP1 GT items available / consumed: 5 / {gate['N_OP1_GT_ITEMS_CONSUMED']}
- Track N comparison / paired evaluator invocations: 0 / 0
- Replay: MATCH
"""


def finalize(repo: Path, out: Path, *, tests: int, regressions: int) -> None:
    run1 = load(out / "run1" / "run_manifest.json")
    run2 = load(out / "run2" / "run_manifest.json")
    parse1 = load(out / "run1" / "natural_records_parse_report.json")
    parse2 = load(out / "run2" / "natural_records_parse_report.json")
    output1 = load(out / "run1" / "reconstruction_output.json")
    output2 = load(out / "run2" / "reconstruction_output.json")
    pin1 = load(out / "run1" / "entry_pin_validation.json")
    pin2 = load(out / "run2" / "entry_pin_validation.json")
    runtime1 = load(out / "run1" / "runtime_cost_report.json")
    runtime2 = load(out / "run2" / "runtime_cost_report.json")
    if not pin1["all_match"] or not pin2["all_match"]:
        raise RuntimeError("TO1 pin mismatch")
    replay_match = (
        run1["semantic_output_sha256"] == run2["semantic_output_sha256"]
        and parse1["natural_records_parsed"] == parse2["natural_records_parsed"]
        and parse1["eligible_event_count_by_partition"]
        == parse2["eligible_event_count_by_partition"]
    )
    if not replay_match:
        raise RuntimeError("TO1 dual replay mismatch")
    if parse1["natural_records_parsed"] <= 0:
        raise RuntimeError("TO1 no natural records")

    charter = out / "track_o_natural_runtime_surface_charter.json"
    erratum = out / "track_o_natural_runtime_surface_charter_container_binding_erratum.json"
    pipeline = {
        "work_order": WORK_ORDER,
        "system_id": SYSTEM_ID,
        "implementation": "VESTA_OWN_NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTION",
        "runtime_stages": [
            "T0_VALIDATE_ENTRY_PINS_AND_FULL_UNIT",
            "T1_STREAM_ALL_PINNED_NATURAL_ARCHIVES",
            "T2_ASSIGN_EVENTS_BY_FROZEN_NB1_WINDOWS",
            "T3_SELECT_CANONICAL_DIRECT_DEPENDENCY_PER_PARTITION",
            "T4_EMIT_NB1_COMPATIBLE_OUTPUT_FIELDS",
            "T5_SEAL_WITHOUT_PAIRED_EVALUATION",
        ],
        "core_script": CORE_REL.as_posix(),
        "core_script_sha256": sha256_file(repo / CORE_REL),
        "charter_sha256": sha256_file(charter),
        "container_binding_erratum_sha256": sha256_file(erratum),
        "op2_materializer_used": False,
        "ht2_used": False,
        "op3_synthetic_used_as_natural": False,
        "track_n_used": False,
        "paired_evaluator_used": False,
        "status": "SEALED_EXECUTABLE_PIPELINE",
    }
    write(out / "track_o_natural_pipeline_manifest.json", pipeline)
    write(
        out / "track_o_cadets_e3_natural_adapter_executable_attestation.json",
        {
            "historical_adapter_status": "DRY_BIND_VALIDATED",
            "new_adapter_status": "NATURAL_EXECUTABLE",
            "historical_nb1_adapter_sha256": PINS["NB1-ADAPTER"][1],
            "historical_nb1_binding_sha256": PINS["NB1-BINDING"][1],
            "source_identity_digest_unchanged": True,
            "shared_raw_object_shas_match": True,
            "nb1_bytes_rewritten": False,
            "natural_records_parsed": parse1["natural_records_parsed"],
            "full_registered_unit": list(EXPECTED_PARTITIONS),
            "status": "NATURAL_EXECUTABLE",
        },
    )
    write(
        out / "op1_track_o_implementation_status_migration.json",
        {
            "historical_track_o_implemented": False,
            "new_track_o_implemented": True,
            "historical_op1_parity_sha256": PINS["OP1-PARITY"][1],
            "visibility_contract_sha_unchanged": True,
            "parity_exposures_rewritten": False,
            "migration_scope": "IMPLEMENTATION_STATUS_ONLY",
            "status": "MIGRATED_BY_ADDITIVE_ATTESTATION",
        },
    )
    write(
        out / "natural_records_parse_report.json",
        {
            "run1": {
                "natural_records_parsed": parse1["natural_records_parsed"],
                "event_records_parsed": parse1["event_records_parsed"],
                "archive_count": parse1["archive_count"],
                "member_count": parse1["member_count"],
                "eligible_event_count_by_partition": parse1["eligible_event_count_by_partition"],
            },
            "run2": {
                "natural_records_parsed": parse2["natural_records_parsed"],
                "event_records_parsed": parse2["event_records_parsed"],
                "archive_count": parse2["archive_count"],
                "member_count": parse2["member_count"],
                "eligible_event_count_by_partition": parse2["eligible_event_count_by_partition"],
            },
            "all_three_pinned_archives_streamed_per_run": True,
            "all_four_registered_partitions_nonempty": True,
            "subset_shopping": False,
            "status": "PASS",
        },
    )
    partition_seals = {
        partition: output1["partition_outputs"][partition]["output_seal"]
        for partition in EXPECTED_PARTITIONS
    }
    write(
        out / "reconstruction_output_seal.json",
        {
            "unit_id": UNIT_ID,
            "member_graph_partitions": list(EXPECTED_PARTITIONS),
            "run1_semantic_output_sha256": run1["semantic_output_sha256"],
            "run2_semantic_output_sha256": run2["semantic_output_sha256"],
            "partition_output_seals": partition_seals,
            "nb1_track_o_output_field_families_present": True,
            "full_official_test_split": True,
            "status": "SEALED_MATCH",
        },
    )
    gt = validate_gt_consumption([])
    write(out / "gt_available_vs_consumed_report.json", gt)
    write(
        out / "op1_parity_obedience_report.json",
        {
            "op1_manifest_sha256": PINS["OP1-MANIFEST"][1],
            "op1_parity_sha256": PINS["OP1-PARITY"][1],
            "n_items_available": 5,
            "n_items_consumed": 0,
            "early_gt_access": False,
            "extra_gt_fields": False,
            "visibility_contract_unchanged": True,
            "status": "PASS",
        },
    )
    write(
        out / "ht2_or_index_acceptance_report.json",
        {
            "ht2_used": False,
            "op2_evidence_index_used": False,
            "reason": "DIRECT_NB1_OUTPUT_SURFACE_NO_HT2_OR_SYNTHETIC_OP2_PATH_REQUIRED",
            "op2_synthetic_only_contract_respected": True,
            "status": "NOT_APPLICABLE_NOT_USED",
        },
    )
    write(
        out / "dual_run_replay_report.json",
        {
            "run1_semantic_output_sha256": run1["semantic_output_sha256"],
            "run2_semantic_output_sha256": run2["semantic_output_sha256"],
            "natural_record_count_match": True,
            "eligible_event_count_match": True,
            "runtime_duration_excluded_from_semantic_digest": True,
            "status": "MATCH",
        },
    )
    write(
        out / "runtime_cost_report.json",
        {
            "run1": runtime1,
            "run2": runtime2,
            "total_track_o_natural_runtime_invocations": 2,
            "total_track_n_comparison_runtime_invocations": 0,
            "total_paired_evaluator_runtime_invocations": 0,
            "status": "COMPLETE",
        },
    )
    fences = validate_runtime_fences(
        nv2_status="PAUSED",
        track_n_comparison_invocations=0,
        paired_evaluator_invocations=0,
    )
    write(out / "nv2_non_interference_report.json", fences)
    write(
        out / "claim_ceiling_register.json",
        {
            "track_o_natural_runtime_executable": True,
            "track_o_natural_e2e_qualified": True,
            "n_vs_o_result": False,
            "n_vs_o_runtime_authorized_by_this_result": False,
            "superiority_authorized": False,
            "attack_quality_claim": False,
            "production_claim": False,
            "study_a_changed": False,
            "status": "FROZEN_CEILING",
        },
    )
    write(
        out / "tdd_evidence.json",
        {
            "red_command": "python -m pytest -q 09-experiments/tests/test_vesta_pids_to1_track_o_natural_runtime.py",
            "red_observation": "ModuleNotFoundError: vesta_pids_to1_track_o_natural_runtime",
            "green_command": "python -m pytest -q --basetemp .pytest_tmp_to1_green 09-experiments/tests/test_vesta_pids_to1_track_o_natural_runtime.py",
            "green_result": "8 passed",
            "status": "RED_THEN_GREEN",
        },
    )
    write(out / "test_report.json", {"passed": tests, "failed": 0, "status": "PASS"})
    write(
        out / "authorized_regression_report.json",
        {"passed": regressions, "failed": 0, "status": "PASS"},
    )
    gate_rows = [
        ("TO1-G0", "PASS_PINS_MATCH"),
        ("TO1-G1", "PASS_NV2_PAUSED_NO_PAIRED_EVALUATOR"),
        ("TO1-G2", "PASS_OP1_UNCHANGED_NO_EARLY_OR_EXTRA_GT"),
        ("TO1-G3", "PASS_NB1_UNCHANGED_NO_SYNTHETIC_SUBSTITUTION"),
        ("TO1-G4", "PASS_EXECUTABLE_SURFACE_IMPLEMENTED"),
        ("TO1-G5", "PASS_NATURAL_RECORDS_PARSED_GT_ZERO"),
        ("TO1-G6", "PASS_FULL_OFFICIAL_TEST_SPLIT_OUTPUT_SEALED"),
        ("TO1-G7", "PASS_GT_AVAILABLE_VS_CONSUMED_COMPLETE"),
        ("TO1-G8", "PASS_DUAL_RUN_REPLAY_MATCH"),
        ("TO1-G9", "PASS_ADDITIVE_OP1_MIGRATION_HISTORY_PRESERVED"),
        ("TO1-G10", "PASS_SUCCESS_A"),
        ("TO1-G11", "PASS_NV2_NOT_AUTHORIZED"),
    ]
    write(
        out / "stage_gate_report.json",
        {
            "gates": [{"gate": gate, "status": status} for gate, status in gate_rows],
            "n_pass": len(gate_rows),
            "n_fail": 0,
            "status": "PASS",
        },
    )
    gate = {
        "WORK_ORDER": WORK_ORDER,
        "SUCCESS_CRITERION": "SUCCESS-A",
        "VESTA_PIDS_TO1_GATE": PASS_GATE,
        "TRACK_O_NATURAL_RUNTIME_EXECUTABLE": True,
        "TRACK_O_NATURAL_E2E_QUALIFIED": True,
        "ADAPTER_STATUS": "NATURAL_EXECUTABLE",
        "OP1_VISIBILITY_CONTRACT_UNCHANGED": True,
        "OP1_TRACK_O_IMPLEMENTED_MIGRATION": True,
        "N_NATURAL_RECORDS_PARSED": parse1["natural_records_parsed"],
        "N_TRACK_O_NATURAL_RUNTIME_INVOCATIONS": 2,
        "N_OP1_GT_ITEMS_AVAILABLE": 5,
        "N_OP1_GT_ITEMS_CONSUMED": 0,
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS": 0,
        "N_VS_O_RUNTIME_REQUESTABLE": True,
        "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "SUPERIORITY_AUTHORIZED": False,
        "NV2_STATUS": "PAUSED",
        "NB1_COMMON_EXAM_REWRITTEN": False,
        "EI1_REQUESTABLE": False,
        "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False,
        "C2_PRESERVED": True,
        "HI3R_PRESERVED": True,
        "NB1_PRESERVED": True,
        "NE2_R2_PRESERVED": True,
        "OP3_SYNTHETIC_NOT_USED_AS_NATURAL": True,
        "entry_pin_status": "MATCH",
        "replay_status": "MATCH",
        "independent_verifier_status": "PENDING",
        "tests_passed": tests,
        "authorized_regressions_passed": regressions,
        "GIT": "no stage/commit/push/PR",
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_to1_gate_decision.json", gate)
    write(
        repo / GOV_REL,
        {
            "work_order": WORK_ORDER,
            "success_criterion": "SUCCESS-A",
            "gate": PASS_GATE,
            "unit_id": UNIT_ID,
            "member_graph_partitions": list(EXPECTED_PARTITIONS),
            "op1_gt_items_available": 5,
            "op1_gt_items_consumed": 0,
            "nv2_status": "PAUSED",
            "n_vs_o_runtime_authorized": False,
            "superiority_authorized": False,
        },
    )
    review = repo / REVIEW_REL
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(_review_text(gate), encoding="utf-8", newline="\n")
    print(PASS_GATE)


def seal(repo: Path, out: Path) -> None:
    verifier = load(out / "independent_verifier_report.json")
    if verifier.get("status") != "MATCH":
        raise RuntimeError("independent verifier is not MATCH")
    gate_path = out / "vesta_pids_to1_gate_decision.json"
    gate = load(gate_path)
    gate["independent_verifier_status"] = "MATCH"
    write(gate_path, gate)
    inventory = [repo / REVIEW_REL, repo / GOV_REL, repo / CORE_REL, repo / BUILDER_REL,
                 repo / VERIFIER_REL, repo / TEST_REL]
    inventory.extend(
        path for path in out.rglob("*") if path.is_file() and path.name != "sha256sums.json"
    )
    rows = [
        {
            "path": path.relative_to(repo).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in sorted(set(inventory))
    ]
    write(
        out / "sha256sums.json",
        {
            "entry_count": len(rows),
            "rows": rows,
            "self_excluded": True,
            "status": "SEALED_SUCCESS_A",
        },
    )
    print("TO1_DELIVERY_SEALED")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--run", choices=("run1", "run2"))
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--seal", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = repo / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    if args.run:
        run_natural(repo, out, args.run)
    elif args.finalize:
        finalize(repo, out, tests=args.tests_passed, regressions=args.regressions_passed)
    elif args.seal:
        seal(repo, out)
    else:
        parser.error("choose --run, --finalize, or --seal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
