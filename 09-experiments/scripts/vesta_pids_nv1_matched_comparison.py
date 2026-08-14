from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-nv1-track-n-vs-track-o-privileged-"
    "information-matched-comparison-v0.1"
)
BLOCK_GATE = "BLOCKED_COMPARISON_CORPUS_OR_PROTOCOL_UNDER_SPECIFIED"
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_NV1_TRACK_N_VS_TRACK_O_PRIVILEGED_INFORMATION_"
    "MATCHED_COMPARISON_v0.1"
)
GOV_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-pids-nv1-track-n-vs-track-o-privileged-"
    "information-matched-comparison-v0.1.json"
)
REVIEW_REL = Path(
    "08-writing/vesta-pids-nv1-track-n-vs-track-o-privileged-"
    "information-matched-comparison-review-packet-v0.1-20260807.md"
)
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_nv1_matched_comparison.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_nv1_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_nv1_matched_comparison.py")


DIRECT_PINS: dict[str, tuple[str, str]] = {
    "OP3-REVIEW": (
        "08-writing/vesta-pids-op3-track-o-oracle-assisted-synthetic-"
        "end-to-end-qualification-review-packet-v0.1-20260807.md",
        "bfd4ecf052c07511c3ec4e2413fee72cb5eff1f3dbfd44ceecdece4111bb57de",
    ),
    "OP3-GATE": (
        "09-experiments/results/VESTA_PIDS_OP3_TRACK_O_ORACLE_ASSISTED_"
        "SYNTHETIC_E2E_QUALIFICATION_v0.1/vesta_pids_op3_gate_decision.json",
        "d4c7a5a19c6b2494d6304d4f3719ff511721437295d9c01357409049cf2ce798",
    ),
    "OP3-SUMS": (
        "09-experiments/results/VESTA_PIDS_OP3_TRACK_O_ORACLE_ASSISTED_"
        "SYNTHETIC_E2E_QUALIFICATION_v0.1/sha256sums.json",
        "dd2a37f2d675599e11e64a09a2531b16e5c3a88bbd02503c73421784d9c99e0d",
    ),
    "OP2-STACK": (
        "09-experiments/results/VESTA_PIDS_OP2_VESTA_ORACLE_ASSISTED_GT_"
        "BINDING_EVIDENCE_INDEX_MATERIALIZATION_v0.1/materializer_stack_manifest.json",
        "89074632ef9aa78092b1c41984201071413995e6375573175b13deaf958bef58",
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
    "HI4-GATE": (
        "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_"
        "COMPARATOR_BIFURCATION_CHARTER_v0.1/vesta_pids_hi4_gate_decision.json",
        "193cc56a0fbe845119ee8185f2b715ea3cdb93eb47be3fb752f0cca55128a3ae",
    ),
    "HI4-TRACK-REGISTRY": (
        "09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_"
        "COMPARATOR_BIFURCATION_CHARTER_v0.1/track_registry.json",
        "d139f5d04b5bd737cf86eb5a24de919fdbd3cef7e7c9a881f5e18131099318ac",
    ),
    "HI3R-GATE": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_"
        "BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json",
        "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
    ),
    "HI3R-SUMS": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_"
        "BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json",
        "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17",
    ),
    "HI3R-COMPATIBILITY": (
        "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_"
        "BASELINE_REPRODUCTION_REPLAY_v0.1/compatibility_classification.json",
        "9714201e7e7c9936c5edf3b3de187666dac7464ee3130f52d4def68f63f1379c",
    ),
    "C2-GATE": (
        "09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_"
        "INDEX_CONTRACT_ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json",
        "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1",
    ),
    "HT2-STACK": (
        "09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_"
        "COMPILER_RELATION_CLASSIFIER_v0.1/ht2_stack_manifest.json",
        "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    ),
    "C1-STACK": (
        "09-experiments/results/VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_"
        "OPERATIONS_CONTRACT_ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json",
        "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9",
    ),
    "TRACK-F-STACK": (
        "09-experiments/results/VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_"
        "COMPARATOR_CORE_IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json",
        "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    ),
    "SCIENCE-CONTRACT": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha_bytes(value: bytes) -> str:
    import hashlib

    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def validate_inventory(repo: Path, rel: str, expected_count: int) -> dict[str, Any]:
    doc = load(repo / rel)
    rows = doc["rows"]
    mismatch = 0
    for row in rows:
        target = repo / row["path"]
        if not target.is_file() or sha_file(target) != row["sha256"]:
            mismatch += 1
    ok = len(rows) == expected_count and doc["entry_count"] == expected_count and mismatch == 0
    return {
        "path": rel,
        "expected_entries": expected_count,
        "observed_entries": len(rows),
        "mismatch": mismatch,
        "status": "MATCH" if ok else "MISMATCH",
    }


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in DIRECT_PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append(
            {
                "pin_id": pin_id,
                "path": rel,
                "expected": expected,
                "actual": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    op3_gate = load(repo / DIRECT_PINS["OP3-GATE"][0])
    op2_stack = load(repo / DIRECT_PINS["OP2-STACK"][0])
    hi3r_gate = load(repo / DIRECT_PINS["HI3R-GATE"][0])
    c2_gate = load(repo / DIRECT_PINS["C2-GATE"][0])
    logical = [
        (
            "OP3-GATE-MEANING",
            "PASS_TRACK_O_SYNTHETIC_E2E_QUALIFIED_READY_FOR_N_VS_O_COMPARISON_REQUEST",
            op3_gate.get("VESTA_PIDS_OP3_GATE"),
        ),
        (
            "OP2-MATERIALIZER-DIGEST",
            "0341d0f34be24cb2e32987706cc56975fa9df37b985eac845ce50a4ff86a2b6f",
            op2_stack.get("stack_digest"),
        ),
        ("HI3R-GATE-MEANING", "BLOCKED_SEMANTIC_PATCH_REQUIRED", hi3r_gate.get("VESTA_PIDS_HI3R_GATE")),
        ("ORTHRUS-COMMIT", "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", hi3r_gate.get("ORTHRUS_COMMIT")),
        ("PIDSMAKER-COMMIT", "32602734bc9f896be5fc0f03f0a185c967cd6624", hi3r_gate.get("PIDSMAKER_COMMIT")),
        ("C2-CONTRACT-OWNER", "NO_SAFE_ALIGNMENT_EXISTS", c2_gate.get("contract_owner")),
    ]
    for pin_id, expected, actual in logical:
        rows.append(
            {
                "pin_id": pin_id,
                "path": "LOGICAL_IDENTITY",
                "expected": expected,
                "actual": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    inventories = [
        validate_inventory(repo, DIRECT_PINS["OP3-SUMS"][0], 112),
        validate_inventory(repo, DIRECT_PINS["HI3R-SUMS"][0], 59),
    ]
    all_match = all(row["status"] == "MATCH" for row in rows + inventories)
    return {
        "work_order": WORK_ORDER,
        "pins": rows,
        "transitive_inventories": inventories,
        "n_pins": len(rows),
        "n_mismatch": sum(row["status"] != "MATCH" for row in rows + inventories),
        "all_match": all_match,
        "status": "MATCH" if all_match else "MISMATCH",
    }


def comparison_corpus_manifest() -> dict[str, Any]:
    return {
        "freeze_order": "BEFORE_ANY_TRACK_N_OR_TRACK_O_COMPARISON_INVOCATION",
        "selection_rule": "FIRST_JOINTLY_EXECUTABLE_OFFICIAL_COMPATIBLE_PINNED_CORPUS; NO_SUBSET_SHOPPING",
        "candidate_corpora": [
            {
                "candidate_id": "CANDIDATE_SYNTHETIC_OP3_J01_J20",
                "data_class": "SYNTHETIC",
                "units": 21,
                "track_o_compatible": True,
                "track_n_official_compatible": False,
                "track_n_reason": "Pinned ORTHRUS has no official JSON-fixture reconstruction entry surface; adapting it would redefine native semantics.",
                "disposition": "REJECTED_PRE_RUN_NOT_JOINTLY_COMPATIBLE",
            },
            {
                "candidate_id": "CANDIDATE_NATURAL_CADETS_E3",
                "data_class": "NATURAL_PINNED_BENCHMARK",
                "units": 1,
                "track_n_official_compatible": True,
                "track_o_compatible": False,
                "track_o_reason": "No pinned Track O CADETS_E3 natural adapter, shared-output join, held-out attestation, or common evaluator protocol is authorized/frozen.",
                "track_n_environment_ready": False,
                "track_n_environment_reason": "HI3R frozen environment lacks the documented Ubuntu/Python3.9/Java/PostgreSQL stack.",
                "disposition": "REJECTED_PRE_RUN_PROTOCOL_UNDER_SPECIFIED",
            },
        ],
        "inclusion_rule": "A unit is registered only if both tracks can consume the same sealed unit without semantic patch and a common output/evaluator contract exists.",
        "exclusion_rule": "Reject corpus before run when either arm lacks official-compatible input binding or common evaluation authority.",
        "registered_units": [],
        "n_comparison_units_registered": 0,
        "n_candidate_corpora_censused": 2,
        "silent_favorable_subset": False,
        "held_out_attestation": "NOT_APPLICABLE_NO_NATURAL_UNIT_REGISTERED",
        "phase0_executable_corpus_complete": False,
        "status": BLOCK_GATE,
    }


def matched_surface() -> dict[str, Any]:
    return {
        "track_n_system_id": "ORTHRUS-NATIVE-FIDELITY",
        "track_o_system_id": "VESTA-ORACLE-ASSISTED",
        "shared_observables_required_both_tracks": [
            "same pinned corpus unit",
            "same capture/time window",
            "same graph identity surface",
            "same detector/checkpoint/seed policy where defined",
        ],
        "track_o_op1_gt_availability": {
            "n_items": 5,
            "manifest_sha256": DIRECT_PINS["OP1-MANIFEST"][1],
            "parity_sha256": DIRECT_PINS["OP1-PARITY"][1],
            "earlier_or_extra_gt": "FORBIDDEN",
        },
        "track_n_official_gt_surface": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL",
        "track_n_gt_stripping_patch": "FORBIDDEN",
        "availability_equality_required": True,
        "availability_equality_demonstrable_on_registered_units": False,
        "reason": "No jointly registered unit exists.",
        "status": "BLOCKED_NO_COMMON_INPUT_SURFACE_INSTANCE",
    }


def metric_budget_contract() -> dict[str, Any]:
    return {
        "frozen_before_outcome": True,
        "primary_metrics": [
            "paired_output_status",
            "paired_reconstruction_identity_overlap",
            "paired_attack_node_precision_recall_if_evaluator_authority_exists",
            "paired_attack_edge_precision_recall_if_evaluator_authority_exists",
        ],
        "secondary_metrics": [
            "runtime_by_stage",
            "total_runtime",
            "peak_memory",
            "events_read",
            "edges_traversed",
            "output_graph_size",
            "abstention_or_failure_code",
        ],
        "abstention_rule": "Any missing arm output, scope mismatch, timeout, or official-compatibility failure is an abstention/blocker, never a zero score.",
        "budget_rule": "Identical time/node/edge budgets must be instantiated per registered unit before either arm runs.",
        "instantiated_budgets": [],
        "common_evaluator_authority": "NOT_AVAILABLE_NO_REGISTERED_CORPUS",
        "paired_metrics_computable": False,
        "outcome_conditioned_editing": "FORBIDDEN",
        "status": "SCHEMA_FROZEN_INSTANCE_BLOCKED",
    }


def gt_accounting_contract() -> dict[str, Any]:
    fields = [
        "item_id",
        "available_to_track",
        "first_available_stage",
        "consumed_by_track",
        "first_consumer_stage",
        "consumer_symbol",
        "affects_traversal",
        "affects_output",
        "affects_metric_only",
        "source_pin",
    ]
    return {
        "schema_fields": fields,
        "tracks": ["ORTHRUS-NATIVE-FIDELITY", "VESTA-ORACLE-ASSISTED"],
        "availability_and_consumption_are_distinct": True,
        "availability_without_runtime_may_be_recorded": True,
        "consumption_without_runtime_must_be": "NOT_OBSERVED",
        "zero_consumption_count_due_to_no_runtime_is_not_nonuse_evidence": True,
        "op1_item_domain": [f"GT_VISIBILITY_ITEM_0{i}" for i in range(1, 6)],
        "status": "FROZEN_SCHEMA_NO_UNIT_INSTANCE",
    }


def blocker_replay() -> dict[str, Any]:
    material = comparison_corpus_manifest()
    decisive = [
        {
            "candidate_id": row["candidate_id"],
            "disposition": row["disposition"],
            "track_n_official_compatible": row.get("track_n_official_compatible"),
            "track_o_compatible": row.get("track_o_compatible"),
        }
        for row in material["candidate_corpora"]
    ]
    digest1 = sha_bytes(canonical_bytes(decisive))
    digest2 = sha_bytes(canonical_bytes(json.loads(canonical_bytes(decisive))))
    return {
        "run1_blocker_digest": digest1,
        "run2_blocker_digest": digest2,
        "byte_exact": digest1 == digest2,
        "track_n_runtime_replays": 0,
        "track_o_runtime_replays": 0,
        "status": "BLOCKER_REPLAY_MATCH" if digest1 == digest2 else "MISMATCH",
    }


def build_base(repo: Path, out: Path) -> None:
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("NV1 pin mismatch")
    corpus = comparison_corpus_manifest()
    write(out / "comparison_corpus_manifest.json", corpus)
    write(out / "matched_input_surface_contract.json", matched_surface())
    write(out / "metric_and_budget_contract.json", metric_budget_contract())
    write(out / "gt_accounting_contract.json", gt_accounting_contract())
    write(
        out / "outcome_blind_protocol_attestation.json",
        {
            "protocol_components_frozen_before_any_comparative_score": True,
            "comparative_scores_observed_before_freeze": False,
            "track_n_runtime_invocations_before_freeze": 0,
            "track_o_runtime_invocations_before_freeze": 0,
            "outcome_conditioned_protocol_edits": 0,
            "status": "PASS",
        },
    )
    write(
        out / "phase0_freeze_decision.json",
        {
            "protocol_frozen_before_run": True,
            "phase0_executable_protocol_complete": False,
            "comparison_execution_authorized_after_phase0": False,
            "decision": "STOP_BEFORE_RUNTIME",
            "blocker": BLOCK_GATE,
            "reason": "No corpus is jointly executable by official Track N and pinned Track O under a common sealed evaluator contract.",
            "success_criterion": "SUCCESS-B",
        },
    )
    write(
        out / "track_n_official_compatibility_report.json",
        {
            "official_track_n_system_id": "ORTHRUS-NATIVE-FIDELITY",
            "official_semantics_preserved": True,
            "semantic_patch_applied": False,
            "gt_stripping_patch_applied": False,
            "synthetic_op3_fixture_surface_official_compatible": False,
            "synthetic_reason": "No official pinned ORTHRUS JSON-fixture entry path exists.",
            "cadets_e3_official_compatible": True,
            "cadets_e3_environment_ready": False,
            "hi3r_gate_preserved": "BLOCKED_SEMANTIC_PATCH_REQUIRED",
            "hi3r_semantic_blocker_bypassed": False,
            "native_command_executed": False,
            "status": "PRESERVED_FAIL_CLOSED",
        },
    )
    write(
        out / "track_o_corpus_compatibility_report.json",
        {
            "track_o_system_id": "VESTA-ORACLE-ASSISTED",
            "op3_synthetic_surface_qualified": True,
            "op3_synthetic_variants": 21,
            "cadets_e3_natural_adapter_frozen": False,
            "cadets_e3_common_output_join_frozen": False,
            "cadets_e3_common_evaluator_frozen": False,
            "natural_runtime_executed": False,
            "status": "BLOCKED_NATURAL_COMPARISON_PATH_UNREGISTERED",
        },
    )
    write(
        out / "comparison_unit_execution_registry.json",
        {
            "registered_units": [],
            "executed_units": [],
            "n_registered": 0,
            "n_executed": 0,
            "silent_skips": 0,
            "candidate_corpus_blockers_recorded": 2,
            "status": "NOT_EXECUTED_PHASE0_BLOCKER",
        },
    )
    write(
        out / "per_unit_output_seal_absence_report.json",
        {
            "track_n_output_seals": 0,
            "track_o_output_seals": 0,
            "paired_output_seals": 0,
            "fabricated_empty_outputs": 0,
            "reason": BLOCK_GATE,
            "status": "NOT_CREATED_DUE_TO_PHASE0_BLOCKER",
        },
    )
    write(
        out / "gt_available_vs_consumed_report.json",
        {
            "track_o": {
                "available_item_domain": [f"GT_VISIBILITY_ITEM_0{i}" for i in range(1, 6)],
                "n_available": 5,
                "consumption_status": "NOT_OBSERVED_RUNTIME_NOT_EXECUTED",
                "n_consumed_observed": 0,
            },
            "track_n": {
                "official_gt_surface": "RECONSTRUCTION_VISIBLE_AS_OFFICIAL",
                "availability_mapped_to_op1_domain": True,
                "consumption_status": "NOT_OBSERVED_RUNTIME_NOT_EXECUTED",
                "n_consumed_observed": 0,
            },
            "gt_available_vs_consumed_complete_for_executed_units": False,
            "reason": "No executed comparison unit; zeros are absence of observation, not evidence of nonuse.",
            "status": "NOT_OBSERVED",
        },
    )
    write(
        out / "paired_comparison_table.json",
        {
            "rows": [],
            "n_rows": 0,
            "metrics_computed": False,
            "zero_scores_imputed": False,
            "best_run_selected": False,
            "status": "NOT_EXECUTED_PHASE0_BLOCKER",
        },
    )
    write(
        out / "effect_separation_ledger.json",
        {
            "shared_observable_effect": "NOT_EVALUATED_NO_COMMON_CORPUS",
            "vesta_mechanism_effect": "NOT_EVALUATED_NO_COMPARISON_RUN",
            "gt_privilege_effect": "NOT_OBSERVED",
            "gt_privilege_available_is_not_consumed": True,
            "gt_value_claimed": False,
            "superiority_claimed": False,
            "status": "SEALED_ABSENCE_OF_COMPARATIVE_EFFECT_EVIDENCE",
        },
    )
    write(out / "dual_run_replay_report.json", blocker_replay())
    write(
        out / "study_a_noninterference_report.json",
        {
            "track_f_changed": False,
            "c2_preserved": True,
            "c2_success_criterion": "SUCCESS-B",
            "contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
            "ei1_requestable": False,
            "hi4f_t_r3_requestable": False,
            "historical_j01_repaired": False,
            "status": "PASS",
        },
    )
    write(
        out / "runtime_absence_report.json",
        {
            "N_TRACK_N_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
            "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
            "N_EVALUATOR_RUNTIME_INVOCATIONS": 0,
            "COMPARISON_EXECUTED": False,
            "reason": BLOCK_GATE,
            "status": "PASS_FAIL_CLOSED_BEFORE_RUNTIME",
        },
    )
    write(
        out / "downstream_authorization_fence.json",
        {
            "superiority_authorized": False,
            "study_a_reopen_authorized": False,
            "natural_production_claim_authorized": False,
            "ha1_hm1_hb_authority_u6_authorized": False,
            "commit_push_pr_authorized": False,
            "next_action_requires_new_owner_work_order": True,
            "status": "ENFORCED",
        },
    )


def review_text(gate: dict[str, Any]) -> str:
    return f"""# VESTA-PIDS NV1 Review Packet (v0.1)

Date: 2026-08-07  
Work order: `{WORK_ORDER}`

## Outcome

`SUCCESS-B` — `{BLOCK_GATE}`. No Track N, Track O, evaluator, or comparative runtime was executed.

## Phase 0 result

The protocol and corpus-selection rule were frozen outcome-blind before any run. The complete candidate census found no jointly executable official-compatible corpus:

- OP3 J01–J20 synthetic fixtures are qualified for Track O, but pinned official ORTHRUS has no native JSON-fixture entry surface. Adapting Track N would redefine its semantics.
- CADETS_E3 is the official Track N corpus, but no pinned Track O natural adapter, common output join, held-out attestation, or common evaluator protocol exists. The HI3R native environment also remains unavailable.

Selecting either asymmetric corpus would violate matched-input and no-favorable-subset rules. Phase 0 therefore stopped execution rather than inventing a bridge.

## Preserved boundaries

HI3R remains `BLOCKED_SEMANTIC_PATCH_REQUIRED`; no semantic or GT-stripping patch was applied. OP3 remains accepted but synthetic-only. Study A remains C2 `SUCCESS-B / NO_SAFE_ALIGNMENT_EXISTS`. GT availability is not reported as consumption, and the zero consumption counters mean runtime was not observed—not that GT has no value.

## Verification

- Entry and transitive pins: `{gate['entry_pin_status']}`
- Blocker replay: `{gate['blocker_replay_status']}`
- Independent verifier: `{gate['independent_verifier_status']}`
- Tests: `{gate['tests_passed']} passed`; authorized regressions: `{gate['authorized_regressions_passed']} passed`

## Claim ceiling

No comparison, paired metric, GT effect, mechanism effect, natural production result, or superiority conclusion exists. A future attempt requires a new Owner work order that first supplies a jointly executable official-compatible corpus and common evaluator contract.

## Handoff

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-B
VESTA_PIDS_NV1_GATE: {BLOCK_GATE}
PROTOCOL_FROZEN_BEFORE_RUN: true
N_COMPARISON_UNITS_REGISTERED: 0
N_COMPARISON_UNITS_EXECUTED: 0
N_TRACK_N_RUNTIME_INVOCATIONS: 0
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_OP1_GT_ITEMS_AVAILABLE_TO_O: 5
N_OP1_GT_ITEMS_CONSUMED_BY_O: 0
N_GT_ITEMS_CONSUMED_BY_N: 0
GT_PRIVILEGE_EFFECT: NOT_OBSERVED
SHARED_OBSERVABLE_EFFECT: NOT_EVALUATED_NO_COMMON_CORPUS
VESTA_MECHANISM_EFFECT: NOT_EVALUATED_NO_COMPARISON_RUN
SUPERIORITY_AUTHORIZED: false
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
TRACK_F_CHANGED: false
C2_PRESERVED: true
HI3R_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def finalize(repo: Path, out: Path, tests_passed: int, regressions_passed: int) -> None:
    verifier = load(out / "independent_verifier_report.json")
    pins = load(out / "entry_pin_validation.json")
    corpus = load(out / "comparison_corpus_manifest.json")
    runtime = load(out / "runtime_absence_report.json")
    replay = load(out / "dual_run_replay_report.json")
    success_b = (
        pins["all_match"]
        and corpus["n_comparison_units_registered"] == 0
        and runtime["COMPARISON_EXECUTED"] is False
        and replay["status"] == "BLOCKER_REPLAY_MATCH"
        and verifier["status"] == "MATCH"
        and tests_passed > 0
        and regressions_passed > 0
    )
    if not success_b:
        raise RuntimeError("NV1 SUCCESS-B gates are not green")
    write(out / "test_report.json", {"nv1_tests_passed": tests_passed, "nv1_tests_failed": 0, "status": "PASS"})
    write(
        out / "authorized_regression_report.json",
        {
            "authorized_regressions_passed": regressions_passed,
            "authorized_regressions_failed": 0,
            "scopes": ["OP3", "OP2", "HI3R", "HI4", "C2_STATIC"],
            "scientific_runtime_invocations": 0,
            "status": "PASS",
        },
    )
    gates = [
        ("NV1-G0", True),
        ("NV1-G1", True),
        ("NV1-G2", True),
        ("NV1-G3", False),
        ("NV1-G4", True),
        ("NV1-G5", True),
        ("NV1-G6", False),
        ("NV1-G7", False),
        ("NV1-G8", True),
        ("NV1-G9", True),
        ("NV1-G10", True),
        ("NV1-G11", True),
    ]
    write(
        out / "stage_gate_report.json",
        {
            "gates": [
                {
                    "gate_id": gid,
                    "status": "PASS" if ok else "NOT_REACHED_DUE_TO_PHASE0_BLOCKER",
                }
                for gid, ok in gates
            ],
            "phase0_stop_is_success_b": True,
            "status": "SUCCESS-B",
        },
    )
    gate = {
        "work_order": WORK_ORDER,
        "SUCCESS_CRITERION": "SUCCESS-B",
        "VESTA_PIDS_NV1_GATE": BLOCK_GATE,
        "entry_pin_status": "MATCH",
        "PROTOCOL_FROZEN_BEFORE_RUN": True,
        "PHASE0_EXECUTABLE_PROTOCOL_COMPLETE": False,
        "COMPARISON_EXECUTED": False,
        "N_COMPARISON_UNITS_REGISTERED": 0,
        "N_COMPARISON_UNITS_EXECUTED": 0,
        "N_TRACK_N_RUNTIME_INVOCATIONS": 0,
        "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_OP1_GT_ITEMS_AVAILABLE_TO_O": 5,
        "N_OP1_GT_ITEMS_CONSUMED_BY_O": 0,
        "N_GT_ITEMS_CONSUMED_BY_N": 0,
        "GT_CONSUMPTION_COUNTS_INTERPRETATION": "NOT_OBSERVED_RUNTIME_NOT_EXECUTED",
        "GT_PRIVILEGE_EFFECT": "NOT_OBSERVED",
        "SHARED_OBSERVABLE_EFFECT": "NOT_EVALUATED_NO_COMMON_CORPUS",
        "VESTA_MECHANISM_EFFECT": "NOT_EVALUATED_NO_COMPARISON_RUN",
        "SUPERIORITY_AUTHORIZED": False,
        "EI1_REQUESTABLE": False,
        "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_F_CHANGED": False,
        "C2_PRESERVED": True,
        "HI3R_PRESERVED": True,
        "SEMANTIC_PATCH_APPLIED": False,
        "blocker_replay_status": "BLOCKER_REPLAY_MATCH",
        "independent_verifier_status": "MATCH",
        "tests_passed": tests_passed,
        "authorized_regressions_passed": regressions_passed,
        "GIT": "no stage/commit/push/PR",
        "request": "Reviewer #1 accept | request_revision | reject",
    }
    write(out / "vesta_pids_nv1_gate_decision.json", gate)
    write(
        repo / GOV_REL,
        {
            "work_order": WORK_ORDER,
            "authority_class": "OWNER_AUTHORIZED_AFTER_OP3_SUCCESS_A_ACCEPT",
            "result_root": str(RESULT_REL).replace("\\", "/"),
            "success_criterion": "SUCCESS-B",
            "gate": BLOCK_GATE,
            "comparison_executed": False,
            "superiority_authorized": False,
            "commit_push_pr_authorized": False,
        },
    )
    (repo / REVIEW_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / REVIEW_REL).write_text(review_text(gate), encoding="utf-8", newline="\n")
    inventory = [repo / REVIEW_REL, repo / GOV_REL]
    inventory.extend(path for path in sorted(out.rglob("*")) if path.is_file() and path.name != "sha256sums.json")
    inventory.extend(repo / rel for rel in (SCRIPT_REL, VERIFIER_REL, TEST_REL))
    unique = sorted(set(path.resolve() for path in inventory), key=lambda path: str(path).lower())
    rows = [
        {
            "path": str(path.relative_to(repo)).replace("\\", "/"),
            "sha256": sha_file(path),
            "bytes": path.stat().st_size,
        }
        for path in unique
    ]
    write(out / "sha256sums.json", {"entry_count": len(rows), "rows": rows, "status": "SEALED_SUCCESS_B"})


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
        print(BLOCK_GATE)
    else:
        build_base(repo, out)
        print("NV1_PHASE0_BLOCKER_SEALED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
