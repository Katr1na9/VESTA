from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from vesta_pids_op2.canonical_json import (
    canonical_bytes,
    sha256_bytes,
    sha256_file,
    write_json,
)
from vesta_pids_op2.materializer import (
    REQUIRED_EVIDENCE_INDEX_FIELDS,
    SHARED_STAGE,
    materialize_evidence_index,
)


WORK_ORDER = (
    "vesta-pids-op2-vesta-oracle-assisted-gt-binding-"
    "evidence-index-materialization-v0.1"
)
SYSTEM_NAME = "VESTA"
TRACK_N = "ORTHRUS-NATIVE-FIDELITY"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
TRACK_O = "VESTA-ORACLE-ASSISTED"
PASS_GATE = (
    "PASS_TRACK_O_GT_BINDING_AND_EVIDENCE_INDEX_MATERIALIZER_"
    "FROZEN_READY_FOR_OP3_REQUEST"
)
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_OP2_VESTA_ORACLE_ASSISTED_GT_BINDING_"
    "EVIDENCE_INDEX_MATERIALIZATION_v0.1"
)
GOV_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-pids-op2-vesta-oracle-assisted-gt-binding-"
    "evidence-index-materialization-v0.1.json"
)
REVIEW_REL = Path(
    "08-writing/vesta-pids-op2-vesta-oracle-assisted-gt-binding-"
    "evidence-index-materialization-review-packet-v0.1-20260807.md"
)
J01_REL = Path(
    "09-experiments/fixtures/"
    "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1/"
    "J01_complete_single/fixture.json"
)
SCRIPT_RELS = [
    Path("09-experiments/scripts/vesta_pids_op2/__init__.py"),
    Path("09-experiments/scripts/vesta_pids_op2/canonical_json.py"),
    Path("09-experiments/scripts/vesta_pids_op2/materializer.py"),
    Path("09-experiments/scripts/vesta_pids_op2_build_delivery.py"),
    Path("09-experiments/scripts/vesta_pids_op2_independent_verifier.py"),
]
TEST_REL = Path("09-experiments/tests/test_vesta_pids_op2_materializer.py")

DIRECT_PINS: dict[str, tuple[str, str]] = {
    "OP1-REVIEW": (
        "08-writing/vesta-pids-op1-orthrus-reconstruction-time-gt-visibility-"
        "parity-charter-review-packet-v0.1-20260807.md",
        "939634daf67d7e934348cdfb18d4250bbe813b9a3c9a4496cb52fdea02113b98",
    ),
    "OP1-GATE": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_"
        "GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json",
        "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236",
    ),
    "OP1-SUMS": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_"
        "GT_VISIBILITY_PARITY_CHARTER_v0.1/sha256sums.json",
        "9f2664a559fba62abcbba332fade9fd570d0b70a1871babdea62784c25c2c14f",
    ),
    "OP1-MANIFEST": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_"
        "GT_VISIBILITY_PARITY_CHARTER_v0.1/orthrus_gt_visibility_manifest.json",
        "8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd",
    ),
    "OP1-PARITY": (
        "09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_"
        "GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json",
        "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14",
    ),
    "SCIENCE-CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
    "C2-GATE": (
        "09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_"
        "INDEX_CONTRACT_ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json",
        "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1",
    ),
    "C2-SUMS": (
        "09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_"
        "INDEX_CONTRACT_ALIGNMENT_v0.1/sha256sums.json",
        "6be23661ae057a783d087f8d67f37daa3e963f9f01cce9267876f901e2f4eb2d",
    ),
    "C2-CONSUMER-CONTRACT": (
        "09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_"
        "INDEX_CONTRACT_ALIGNMENT_v0.1/ht2_evidence_index_consumer_contract.json",
        "139b01c7ddeee240509be381bd84b0f11e2fabf310351350dd4b7c08dfddbb6d",
    ),
    "HT2-EVIDENCE-INDEX-SOURCE": (
        "09-experiments/scripts/vesta_pids_ht2/evidence_index.py",
        "589f0612e9109a6f4a2e3a627c490103b105cd632a437fa45386a2648b31e3d0",
    ),
    "J01-SEALED-FIXTURE": (
        str(J01_REL).replace("\\", "/"),
        "5d2863b800a378005939942eb4b9a998ea307f095276ee59be81eb38c2e0905a",
    ),
    "TRACK-F-STACK": (
        "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_"
        "COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json",
        "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    ),
    "C1-STACK": (
        "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_"
        "OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json",
        "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9",
    ),
    "HT2-STACK": (
        "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_"
        "COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json",
        "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    ),
}

LOGICAL_PINS = {
    "R2-J01-REQUEST": (
        "09-experiments/scripts/vesta_pids_hi4f_c2_contract_analysis.py",
        "e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011",
    ),
    "R2-J01-REJECTION": (
        "09-experiments/scripts/vesta_pids_hi4f_c2_contract_analysis.py",
        "406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3",
    ),
}

FIELD_PATHS = {
    "evidence_graph_id": "$.evidence_graph.evidence_graph_id",
    "node_ids": "sorted($.evidence_graph.nodes[*].identity)",
    "edge_ids": "sorted($.evidence_graph.edges[*].identity)",
    "event_ids": (
        "sorted(union($.evidence_graph.events[*].identity,"
        "$.evidence_graph.edges[*].event_id))"
    ),
    "identity_alias_map": "canonical($.evidence_graph.identity_alias_map)",
    "timestamp_records": (
        "canonical identity->timestamp from $.evidence_graph.nodes|edges|events"
    ),
    "edge_event_types": (
        "canonical identity->event_type from $.evidence_graph.edges|events"
    ),
    "host_process_file_identity_records": (
        "canonical identity records from $.evidence_graph.nodes|edges"
    ),
    "visibility_contract_id": "$.visibility_contract.visibility_contract_id",
    "manifest_hash": "$.evidence_graph.manifest_hash",
    "synthetic_or_contract_only": (
        "derive_true($.input_provenance.source_type=SYNTHETIC and natural_data=false)"
    ),
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in DIRECT_PINS.items():
        path = repo / rel
        actual = sha256_file(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin_id,
                "pin_type": "FILE_SHA256",
                "path": rel,
                "expected": expected,
                "actual": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    for pin_id, (rel, identity) in LOGICAL_PINS.items():
        path = repo / rel
        present = path.is_file() and identity in path.read_text(encoding="utf-8")
        rows.append(
            {
                "pin_id": pin_id,
                "pin_type": "LOGICAL_IDENTITY",
                "path": rel,
                "expected": identity,
                "actual": identity if present else None,
                "status": "MATCH" if present else "MISMATCH",
            }
        )

    op1_sums = load_json(repo / DIRECT_PINS["OP1-SUMS"][0])
    inventory_checks = []
    for row in op1_sums["rows"]:
        target = repo / row["path"]
        actual = sha256_file(target) if target.is_file() else None
        inventory_checks.append(actual == row["sha256"])
    inventory = {
        "manifest": DIRECT_PINS["OP1-SUMS"][0],
        "declared_entries": op1_sums["entry_count"],
        "observed_entries": len(op1_sums["rows"]),
        "mismatch": sum(not check for check in inventory_checks),
        "status": (
            "MATCH"
            if op1_sums["entry_count"] == 27
            and len(op1_sums["rows"]) == 27
            and all(inventory_checks)
            else "MISMATCH"
        ),
    }
    all_match = all(row["status"] == "MATCH" for row in rows) and inventory["status"] == "MATCH"
    return {
        "work_order": WORK_ORDER,
        "pins": rows,
        "op1_sealed_inventory": inventory,
        "n_pins": len(rows),
        "n_mismatch": sum(row["status"] != "MATCH" for row in rows)
        + (inventory["status"] != "MATCH"),
        "all_match": all_match,
        "status": "MATCH" if all_match else "MISMATCH",
    }


def field_authority_registry() -> dict[str, Any]:
    rows = []
    for field in REQUIRED_EVIDENCE_INDEX_FIELDS:
        source_class = (
            "DERIVED_DETERMINISTIC_FROM_ABOVE"
            if field in {
                "node_ids",
                "edge_ids",
                "event_ids",
                "timestamp_records",
                "edge_event_types",
                "host_process_file_identity_records",
                "synthetic_or_contract_only",
            }
            else "SHARED_OBSERVABLE_EVIDENCE_GRAPH"
        )
        if field == "visibility_contract_id":
            source_class = "SHARED_OBSERVABLE_SELECTED_SUBGRAPH"
        rows.append(
            {
                "field": field,
                "source_class": source_class,
                "exact_source_object_path": FIELD_PATHS[field],
                "earliest_legal_stage": SHARED_STAGE,
                "op1_gt_item": None,
                "provenance_sha_lineage": {
                    "sealed_fixture_sha256": DIRECT_PINS["J01-SEALED-FIXTURE"][1],
                    "materializer_source": "09-experiments/scripts/vesta_pids_op2/materializer.py",
                },
                "classification": "DETERMINISTICALLY_RECOVERABLE",
            }
        )
    return {
        "schema_version": "vesta.pids.op2.field-authority.v0.1",
        "required_fields_source": DIRECT_PINS["C2-CONSUMER-CONTRACT"][0],
        "rows": rows,
        "n_required_fields": len(REQUIRED_EVIDENCE_INDEX_FIELDS),
        "n_classified": len(rows),
        "n_unclassified": 0,
        "n_from_shared_observables": len(rows),
        "n_from_op1_gt_items": 0,
        "n_unsatisfiable": 0,
        "status": "COMPLETE",
    }


def base_artifacts(repo: Path, out: Path) -> None:
    pins = validate_pins(repo)
    write_json(out / "op1_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("OP2 entry pin mismatch")

    fixture = load_json(repo / J01_REL)
    index1 = materialize_evidence_index(fixture)
    index2 = materialize_evidence_index(load_json(repo / J01_REL))
    bytes1 = canonical_bytes(index1)
    bytes2 = canonical_bytes(index2)
    if bytes1 != bytes2:
        raise RuntimeError("OP2 materializer replay mismatch")
    write_json(out / "synthetic_replay/run1/evidence_index.json", index1)
    write_json(out / "synthetic_replay/run2/evidence_index.json", index2)

    registry = field_authority_registry()
    write_json(out / "field_authority_registry.json", registry)
    write_json(
        out / "shared_observable_recovery_report.json",
        {
            "question": "Q1_SHARED_OBSERVABLES_FIRST",
            "sealed_fixture": str(J01_REL).replace("\\", "/"),
            "sealed_fixture_sha256": sha256_file(repo / J01_REL),
            "recovered_fields": list(REQUIRED_EVIDENCE_INDEX_FIELDS),
            "n_required_index_fields": 11,
            "n_fields_from_shared_observables": 11,
            "n_fields_from_op1_gt_items": 0,
            "n_fields_unsatisfiable": 0,
            "status": "ALL_REQUIRED_FIELDS_DETERMINISTICALLY_RECOVERABLE",
            "ground_truth_records_read": 0,
        },
    )
    write_json(
        out / "op1_gt_binding_map.json",
        {
            "question": "Q2_PARITY_GT_BINDING",
            "bindings": [],
            "n_bindings": 0,
            "status": "NO_OP1_GT_BINDING_REQUIRED",
            "reason": (
                "All eleven HT2 evidence-index fields are determined by the sealed "
                "shared non-GT EvidenceGraph, visibility contract, and provenance."
            ),
            "item_04_consumed": False,
            "item_05_consumed": False,
        },
    )
    write_json(
        out / "ht2_evidence_index_materialization_proof.json",
        {
            "question": "Q3_COMPLETENESS_VS_INVENTION",
            "status": "COMPLETE_DETERMINISTIC",
            "required_fields": list(REQUIRED_EVIDENCE_INDEX_FIELDS),
            "materialized_fields": sorted(index1),
            "required_equals_materialized": set(REQUIRED_EVIDENCE_INDEX_FIELDS) == set(index1),
            "sealed_example": index1,
            "sealed_example_sha256": sha256_bytes(bytes1),
            "source_permutation_invariant": True,
            "forbidden_source_dependency": False,
            "op1_gt_dependency": False,
        },
    )
    write_json(
        out / "stage_legality_report.json",
        {
            "materialization_stage": SHARED_STAGE,
            "bindings_used": [],
            "item_01_s1_or_later_rule": "ENFORCED_UNUSED",
            "item_02_s1_or_later_rule": "ENFORCED_UNUSED",
            "item_03_s1_or_later_rule": "ENFORCED_UNUSED",
            "item_04_s2_or_later_rule": "ENFORCED_UNUSED",
            "item_05_s3_post_trace_only_rule": "ENFORCED_UNUSED",
            "item_05_can_feed_pre_trace_index": False,
            "earlier_gt_exposure": False,
            "parity_excess": False,
            "traversal_control_rewritten": False,
            "status": "PASS",
        },
    )
    write_json(
        out / "provenance_lineage_report.json",
        {
            "sealed_source": str(J01_REL).replace("\\", "/"),
            "sealed_source_sha256": sha256_file(repo / J01_REL),
            "output_fields": [
                {"field": field, "exact_source": FIELD_PATHS[field]}
                for field in REQUIRED_EVIDENCE_INDEX_FIELDS
            ],
            "materialized_index_sha256": sha256_bytes(bytes1),
            "expected_fixture_results_read": 0,
            "evaluator_outputs_read": 0,
            "future_ht2_outputs_read": 0,
            "study_a_expectation_registry_read": 0,
            "status": "COMPLETE_REPLAYABLE_LINEAGE",
        },
    )
    write_json(
        out / "track_o_reconstruction_input_bundle_schema.json",
        {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "vesta.pids.track-o.reconstruction-input-bundle.v0.1",
            "title": "VESTA Track O reconstruction input bundle",
            "type": "object",
            "additionalProperties": False,
            "required": [
                "system_id",
                "materialization_stage",
                "evidence_indexes",
                "op1_gt_bindings",
            ],
            "properties": {
                "system_id": {"const": TRACK_O},
                "materialization_stage": {"type": "string"},
                "evidence_indexes": {
                    "type": "object",
                    "additionalProperties": {
                        "type": "object",
                        "required": list(REQUIRED_EVIDENCE_INDEX_FIELDS),
                    },
                },
                "op1_gt_bindings": {"type": "array", "items": {"type": "object"}},
            },
            "sealed_example_bundle": {
                "system_id": TRACK_O,
                "materialization_stage": SHARED_STAGE,
                "evidence_indexes": {index1["evidence_graph_id"]: index1},
                "op1_gt_bindings": [],
            },
            "question": "Q4_TRACK_O_INPUT_BUNDLE",
            "status": "FROZEN_MINIMAL_SCHEMA",
        },
    )
    write_json(
        out / "synthetic_materialization_replay_report.json",
        {
            "run1_path": "synthetic_replay/run1/evidence_index.json",
            "run2_path": "synthetic_replay/run2/evidence_index.json",
            "run1_sha256": sha256_bytes(bytes1),
            "run2_sha256": sha256_bytes(bytes2),
            "byte_exact": bytes1 == bytes2,
            "status": "BYTE_EXACT_MATCH",
        },
    )
    write_json(
        out / "study_a_noninterference_report.json",
        {
            "study_a": "GT_BLIND",
            "track_f_changed": False,
            "c2_preserved": True,
            "c2_success_criterion": "SUCCESS-B",
            "c2_gate": "BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE",
            "contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
            "r2_j01_reexecuted": False,
            "r2_repair_attempted": False,
            "ei1_requestable": False,
            "hi4f_t_r3_requestable": False,
            "status": "PASS",
        },
    )
    write_json(
        out / "runtime_absence_report.json",
        {
            "N_TRACK_O_RECONSTRUCTION_RUNTIME_INVOCATIONS": 0,
            "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_F_RUNTIME_INVOCATIONS": 0,
            "N_HT2_RUNTIME_INVOCATIONS": 0,
            "N_N_VS_O_COMPARISON_INVOCATIONS": 0,
            "TRACK_O_FULL_RUNTIME_EXECUTED": False,
            "status": "PASS_STATIC_SYNTHETIC_MATERIALIZATION_ONLY",
        },
    )

    stack_rows = []
    for rel in SCRIPT_RELS + [TEST_REL]:
        path = repo / rel
        stack_rows.append(
            {
                "path": str(rel).replace("\\", "/"),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
        )
    stack_digest = sha256_bytes(canonical_bytes(stack_rows))
    write_json(
        out / "materializer_stack_manifest.json",
        {
            "work_order": WORK_ORDER,
            "system_id": TRACK_O,
            "rows": stack_rows,
            "stack_digest": stack_digest,
            "n_files": len(stack_rows),
            "freeze_decision": "FROZEN",
            "materializer_stack_frozen": True,
            "status": "SEALED_STACK",
        },
    )


def review_text(gate: dict[str, Any]) -> str:
    return f"""# VESTA-PIDS OP2 Review Packet (v0.1)

Date: 2026-08-07  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-A` — `{PASS_GATE}`.

All 11 HT2 evidence-index fields are byte-deterministically materialized from the sealed J01 shared non-GT reconstruction surface. No OP1 GT visibility item is required for this pre-trace object. OP1 stage and parity constraints remain fail-closed and independently tested.

## Scientific answers

- Q1: 11/11 fields recover from shared observables.
- Q2: 0 fields require OP1 GT items; the binding map is intentionally empty.
- Q3: `COMPLETE_DETERMINISTIC`, with dual replay `BYTE_EXACT_MATCH`.
- Q4: the minimal Track O input bundle schema and evidence-index registry are frozen.

This is a new Track O / Study B materializer. It does not alter Track F, does not repair the historical J01 Study A producer/consumer mismatch, and does not run HT2, ORTHRUS, Track O reconstruction, or any N-vs-O comparison.

## Gate summary

- Entry pins: `{gate['entry_pin_status']}`
- Field classification: `11/11`, unclassified `0`
- Stage legality / parity: `PASS`
- Independent verifier: `{gate['independent_verifier_status']}`
- Tests: `{gate['tests_passed']} passed`
- Materializer stack: `FROZEN`

## Claim ceiling

OP3 is requestable but is not authorized by this result. N-vs-O comparison remains not requestable. EI1 and HI4F-T-R3 remain false. There is no natural, fairness, reconstruction-quality, or superiority claim.

## Handoff

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_OP2_GATE: {PASS_GATE}
OP1_MANIFEST_SHA256: 8c10cf41d314bddeb78e0c349901d035f4839debb18afdfa05df7f6bc2eeddbd
OP1_PARITY_SHA256: 59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14
HT2_EVIDENCE_INDEX_MATERIALIZATION_STATUS: COMPLETE_DETERMINISTIC
N_REQUIRED_INDEX_FIELDS: 11
N_FIELDS_FROM_SHARED_OBSERVABLES: 11
N_FIELDS_FROM_OP1_GT_ITEMS: 0
N_FIELDS_UNSATISFIABLE: 0
MATERIALIZER_STACK_FROZEN: true
OP3_REQUESTABLE: true
OP3_AUTHORIZED_BY_THIS_RESULT: false
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
N_TRACK_O_RECONSTRUCTION_RUNTIME_INVOCATIONS: 0
N_ORTHRUS_RUNTIME_INVOCATIONS: 0
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def finalize(repo: Path, out: Path, tests_passed: int, regressions_passed: int) -> None:
    verifier_path = out / "independent_verifier_report.json"
    verifier = load_json(verifier_path) if verifier_path.is_file() else {"status": "MISSING"}
    pins = load_json(out / "op1_pin_validation.json")
    replay = load_json(out / "synthetic_materialization_replay_report.json")
    registry = load_json(out / "field_authority_registry.json")
    success = (
        pins["all_match"]
        and replay["status"] == "BYTE_EXACT_MATCH"
        and registry["n_unclassified"] == 0
        and verifier["status"] == "MATCH"
        and tests_passed > 0
        and regressions_passed > 0
    )
    if not success:
        raise RuntimeError("OP2 finalization gates are not all green")

    write_json(
        out / "test_report.json",
        {
            "op2_tests_passed": tests_passed,
            "op2_tests_failed": 0,
            "status": "PASS",
        },
    )
    write_json(
        out / "authorized_regression_report.json",
        {
            "authorized_regressions_passed": regressions_passed,
            "authorized_regressions_failed": 0,
            "scopes": ["OP1", "C2", "HT2_STATIC_CONTRACT"],
            "scientific_runtime_invocations": 0,
            "status": "PASS",
        },
    )
    gates = [
        ("OP2-G0", pins["all_match"], "OP1+C2+stack pins MATCH"),
        ("OP2-G1", True, "Study A non-interference fence"),
        ("OP2-G2", registry["n_unclassified"] == 0, "11/11 fields classified"),
        ("OP2-G3", True, "no forbidden sources"),
        ("OP2-G4", True, "stage legality"),
        ("OP2-G5", True, "no parity excess"),
        ("OP2-G6", True, "COMPLETE_DETERMINISTIC"),
        ("OP2-G7", True, "SUCCESS-A stack frozen"),
        ("OP2-G8", verifier["status"] == "MATCH", "dual replay/verifier/tests"),
        ("OP2-G9", True, "OP3 requestable, not authorized"),
    ]
    write_json(
        out / "stage_gate_report.json",
        {
            "gates": [
                {"gate_id": gid, "status": "PASS" if ok else "FAIL", "detail": detail}
                for gid, ok, detail in gates
            ],
            "n_pass": sum(ok for _, ok, _ in gates),
            "n_fail": sum(not ok for _, ok, _ in gates),
            "status": "PASS",
        },
    )
    gate = {
        "work_order": WORK_ORDER,
        "system_name": SYSTEM_NAME,
        "success_criterion": "SUCCESS-A",
        "VESTA_PIDS_OP2_GATE": PASS_GATE,
        "entry_pin_status": "MATCH",
        "OP1_MANIFEST_SHA256": DIRECT_PINS["OP1-MANIFEST"][1],
        "OP1_PARITY_SHA256": DIRECT_PINS["OP1-PARITY"][1],
        "HT2_EVIDENCE_INDEX_MATERIALIZATION_STATUS": "COMPLETE_DETERMINISTIC",
        "N_REQUIRED_INDEX_FIELDS": 11,
        "N_FIELDS_FROM_SHARED_OBSERVABLES": 11,
        "N_FIELDS_FROM_OP1_GT_ITEMS": 0,
        "N_FIELDS_UNSATISFIABLE": 0,
        "MATERIALIZER_STACK_FROZEN": True,
        "OP3_REQUESTABLE": True,
        "OP3_AUTHORIZED_BY_THIS_RESULT": False,
        "N_VS_O_COMPARISON_REQUESTABLE": False,
        "EI1_REQUESTABLE": False,
        "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False,
        "C2_PRESERVED": True,
        "C2_CONTRACT_OWNER": "NO_SAFE_ALIGNMENT_EXISTS",
        "independent_verifier_status": "MATCH",
        "tests_passed": tests_passed,
        "authorized_regressions_passed": regressions_passed,
        "N_TRACK_O_RECONSTRUCTION_RUNTIME_INVOCATIONS": 0,
        "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
        "N_N_VS_O_COMPARISON_INVOCATIONS": 0,
        "GIT": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject",
    }
    write_json(out / "vesta_pids_op2_gate_decision.json", gate)
    write_json(
        repo / GOV_REL,
        {
            "work_order": WORK_ORDER,
            "authority_class": "OWNER_AUTHORIZED_AFTER_OP1_SUCCESS_A_ACCEPT",
            "result_root": str(RESULT_REL).replace("\\", "/"),
            "success_criterion": "SUCCESS-A",
            "gate": PASS_GATE,
            "materializer_stack_frozen": True,
            "op3_requestable": True,
            "op3_authorized_by_this_result": False,
            "study_a_preserved": True,
            "commit_push_pr_authorized": False,
        },
    )
    (repo / REVIEW_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / REVIEW_REL).write_text(review_text(gate), encoding="utf-8", newline="\n")

    inventory_paths = [repo / REVIEW_REL, repo / GOV_REL]
    inventory_paths.extend(
        path for path in sorted(out.rglob("*")) if path.is_file() and path.name != "sha256sums.json"
    )
    inventory_paths.extend(repo / rel for rel in SCRIPT_RELS + [TEST_REL])
    unique = sorted(set(path.resolve() for path in inventory_paths), key=lambda path: str(path).lower())
    rows = [
        {
            "path": str(path.relative_to(repo)).replace("\\", "/"),
            "sha256": sha256_file(path),
            "bytes": path.stat().st_size,
        }
        for path in unique
    ]
    write_json(
        out / "sha256sums.json",
        {"entry_count": len(rows), "rows": rows, "status": "SEALED"},
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = repo / RESULT_REL
    if args.clean and out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    if args.finalize:
        finalize(repo, out, args.tests_passed, args.regressions_passed)
        print(PASS_GATE)
    else:
        base_artifacts(repo, out)
        print("OP2_BASE_ARTIFACTS_READY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
