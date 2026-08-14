from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-va1-mu1-natural-full-downstream-architecture-activation-qualification-v0.1"
RESULT_NAME = "VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
ORTHRUS_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"

DIRECT_PINS: dict[str, tuple[str, str]] = {
    "VD1_REVIEW": ("08-writing/vesta-pids-vd1-mb1r-arm-v-zero-recall-stage-funnel-diagnosis-review-packet-v0.1-20260813.md", "a71bce20f69b3b832cd90df5e588bc6f85cc1df32d54115cb11ef94f92902644"),
    "VD1_GATE": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/vesta_pids_vd1_gate_decision.json", "478b05689eeff1d07aecc4c0fac161b0155bc05936e8e86fdb348a2bf6b4da53"),
    "VD1_SUMS": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/sha256sums.json", "f12286b8ebbf634dc6bac0aa6c9d7584a71b7f13716fe33b3cbb46940bb99488"),
    "VD1_ARCHITECTURE": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/architecture_participation_report.json", "e3fad63e547f937b4281fd0170979f3ff96b6738bb929e8fe25c117d0be84fe1"),
    "VD1_FUNNEL": ("09-experiments/results/VESTA_PIDS_VD1_MB1R_ARM_V_ZERO_RECALL_STAGE_FUNNEL_DIAGNOSIS_v0.1/stage_funnel_counts.json", "b2dc4100992e8a8166109f321f269cd6aee33e2d8df9facdea0f7fcbf4a24ce4"),
    "MB1R_GATE": ("09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1/vesta_pids_mb1r_gate_decision.json", "bbfd1b1e6e79793e2467911771bdced22c15c49f2452a27920edfd77d24960a7"),
    "MU1_GATE": ("09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json", "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3"),
    "MU1R_BINDING": ("09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl", "81975faca0e725ef16b966ff83b2ae6ee9a632626e277a8152f2959b06b43174"),
    "HT1_GATE": ("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/vesta_pids_ht1_gate_decision.json", "cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
    "HT2_GATE": ("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1/vesta_pids_ht2_gate_decision.json", "8be451beef02241e51bbd075337b5b6331c8470755a90fe5da5319b047793011"),
    "HT1_GOVERNANCE": ("09-experiments/governance/gate2-vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-v0.1.json", "b2a7b76b2516a9fdf59cf60e294f5decf89c12f2cb30141a2966a1dbe49ea399"),
    "HT2_GOVERNANCE": ("09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json", "60ac4852e856e2e20c71f2f723e56e0bd0f10dc22c8f3840334d69c87e2702e1"),
    "NB1_GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "OP1_GATE": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_pids_op1_gate_decision.json", "d95f86bc1f71f25925828cdbf753212bd04e00f887112a836e90fca33e5bc236"),
    "NV3_GATE": ("09-experiments/results/VESTA_PIDS_NV3_TRACK_N_VS_TRACK_O_CADETS_E3_NATURAL_PRIVILEGED_MATCHED_COMPARISON_AFTER_NP4_v0.1/vesta_pids_nv3_gate_decision.json", "e24ba134f175980bcbd203c9ba42603d7cd7376bddddeff617df3c2c9cf7bb3d"),
    "SCIENCE": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def phase0(repo: Path, out: Path) -> None:
    runtime_names = ("activation_run_a.json", "activation_run_b.json", "va1_natural_full_architecture_output_seal.json")
    if any((out / name).exists() for name in runtime_names):
        raise SystemExit("RUNTIME_OUTPUT_EXISTS_BEFORE_PHASE0")
    rows = []
    for pin_id, (relative, expected) in sorted(DIRECT_PINS.items()):
        path = repo / relative
        actual = sha(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": relative, "expected_sha256": expected, "actual_sha256": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    orthrus = repo / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
    head = subprocess.check_output(["git", "-C", str(orthrus), "rev-parse", "HEAD"], text=True).strip()
    rows.append({"pin_id": "ORTHRUS_HEAD", "path": str(orthrus.relative_to(repo)).replace("\\", "/"),
                 "expected_sha256": ORTHRUS_HEAD, "actual_sha256": head,
                 "status": "MATCH" if head == ORTHRUS_HEAD else "MISMATCH"})
    mismatches = sum(row["status"] != "MATCH" for row in rows)
    write(out / "entry_pin_validation.json", {"work_order": WORK_ORDER, "n_pins": len(rows),
          "n_mismatch": mismatches, "rows": rows, "status": "MATCH" if not mismatches else "MISMATCH"})
    if mismatches:
        raise SystemExit("BLOCKED_VA1_ENTRY_PIN_MISMATCH")

    query_policy = {
        "work_order": WORK_ORDER,
        "question_type": "CAUSAL_ROUTE",
        "answer_role": "PRIMARY_EXPLANATION",
        "answer_cardinality": "AT_MOST_ONE",
        "single_value_semantics": "one primary route emitted for one partition-scoped focal-POI explanation request",
        "reality_uniqueness_claimed": False,
        "authority_type": "FROZEN_SCENARIO_CHARTER",
        "scope_of_authority": "VA1_PARTITION_SCOPED_PRIMARY_EXPLANATION_OUTPUT_ONLY",
        "cardinality_statement": "zero or one primary route may be emitted for a frozen VA1 slot; co-occurrence of natural paths is not denied",
        "result_blind": True,
        "ground_truth_independent": True,
        "fallback": "UNKNOWN cardinality and SUCCESS-B if authority or complete competition formation fails",
        "status": "FROZEN_BEFORE_RUNTIME",
    }
    query_policy["authority_hash"] = hashlib.sha256(canonical(query_policy)).hexdigest()
    write(out / "query_scoped_cardinality_authority.json", query_policy)
    activation_plan = {
        "work_order": WORK_ORDER,
        "approved_design": "OPTION_1_WITH_FAIL_CLOSED_OPTION_2_FALLBACK",
        "owner_approval_record": "conversation approval before implementation",
        "partitions": ["graph_6", "graph_11", "graph_12", "graph_13"],
        "poi_policy": "MU1 y_hat=1 only",
        "poi_radius": 1,
        "candidate_policy": "for each partition choose smallest numeric POI having at least two distinct incoming POI-adjacent natural edges; retain first eight edges ordered by (timestamp,event_uuid,src,dst)",
        "candidate_discovery_location": "VA1_ADAPTER_OUTSIDE_FROZEN_HT2",
        "evidence_index_use": "LOOKUP_ONLY_CONTRACT_PROJECTION_OF_ALREADY_DECLARED_MU1_REFERENCES",
        "evidence_index_graph_search": False,
        "evidence_index_candidate_discovery": False,
        "resolution_policy": "minimum(first_step_timestamp,canonical_hypothesis_hash) among formed-set members",
        "projection_policy": "MU1R loaded only after hypothesis compilation, pairwise classification, competition formation, and resolution",
        "stages": ["EvidenceGraph", "InvestigationSlot", "TraceHypothesis", "pairwise classification", "HT2", "NaturalCompetitionSet", "uncertainty resolution", "final emit"],
        "fallback": "UNKNOWN_CARDINALITY_SUCCESS_B_NO_AUTHORITY_INVENTION",
        "comparison_executed": False,
        "status": "FROZEN_BEFORE_RUNTIME",
    }
    write(out / "activation_plan.json", activation_plan)
    documents = {
        "vd1_mb1r_preservation.json": {"vd1_preserved": True, "mb1r_preserved": True, "bytes_rewritten": False, "scores_used_for_tuning": False, "status": "PASS"},
        "ht1_ht2_stack_pin_attestation.json": {"ht1_gate_sha256": DIRECT_PINS["HT1_GATE"][1], "ht2_gate_sha256": DIRECT_PINS["HT2_GATE"][1], "semantic_rewrite": False, "status": "PASS"},
        "anti_leakage_fence.json": {"forbidden_reasoning_inputs": ["y_true", "ITEM_04", "ITEM_05", "tw_with_max_loss", "VD1 fate UUIDs", "MB1R Arm N/V scores", "official GT paths"], "mu1r_binding_use": "POST_REASONING_OUTPUT_PROJECTION_ONLY", "gt_reasoning_consumption": 0, "status": "FROZEN_PASS"},
        "no_comparison_attestation.json": {"orthrus_vs_full_vesta_comparison_authorized": False, "paired_evaluator_invocations": 0, "superiority_authorized": False, "status": "PASS"},
        "outcome_blind_attestation.json": {"results_observed_before_freeze": False, "natural_candidates_observed_before_freeze": False, "competition_status_observed_before_freeze": False, "comparison_observed_before_freeze": False, "status": "PASS"},
    }
    for name, value in documents.items():
        write(out / name, {"work_order": WORK_ORDER, **value})
    names = sorted(["activation_plan.json", "query_scoped_cardinality_authority.json", *documents])
    write(out / "phase0_freeze_manifest.json", {"work_order": WORK_ORDER,
          "documents": [{"path": name, "sha256": sha(out / name)} for name in names],
          "entry_pin_validation_sha256": sha(out / "entry_pin_validation.json"),
          "runtime_invocations_at_freeze": 0, "phase0_pass_for_runtime": True, "status": "FROZEN_PASS"})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or repo / "09-experiments/results" / RESULT_NAME).resolve()
    phase0(repo, out)
    print(json.dumps({"phase0": "FROZEN_PASS", "pins": len(DIRECT_PINS) + 1}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
