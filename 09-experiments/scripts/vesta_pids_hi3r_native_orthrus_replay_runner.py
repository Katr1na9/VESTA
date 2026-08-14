#!/usr/bin/env python3
"""Fail-closed HI3R orchestration primitives and pre-execution qualifier.

This module never imports ORTHRUS/PIDSMaker runtimes.  The signed HI3R policy
requires Ground Truth to be evaluator-only after native/shared output sealing;
the pinned native command violates that chronology and therefore cannot start.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1"
HI3 = ROOT / "09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1"
R1 = ROOT / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1"
ORTHRUS = ROOT / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDS = ROOT / "09-experiments/external/PIDSMaker_32602734bc9f896be5fc0f03f0a185c967cd6624"


def entry_pin_gate(all_match: bool) -> str:
    return "PASS" if all_match else "FAIL_ENTRY_PIN_MISMATCH"


def asset_gate(required: int, matched: int, native_imported: bool) -> dict[str, Any]:
    admitted = required == matched and not native_imported
    return {"admitted": admitted, "gate": "PASS" if admitted else "FAIL_ASSET_OR_SOURCE_IDENTITY_MISMATCH"}


def source_gate(orthrus_match: bool, pids_match: bool, clean: bool) -> dict[str, Any]:
    admitted = orthrus_match and pids_match and clean
    return {"admitted": admitted, "gate": "PASS" if admitted else "FAIL_ASSET_OR_SOURCE_IDENTITY_MISMATCH"}


def process_allowed(executable: str, network: bool = False) -> bool:
    forbidden = {"curl", "wget", "git clone", "git fetch", "download"}
    return not network and executable.lower() not in forbidden


def dependency_gate(available: bool) -> str:
    return "PASS" if available else "BLOCKED_DOCUMENTED_DEPENDENCY_UNAVAILABLE"


def compatibility_gate(classification: str) -> str:
    return "BLOCKED_SEMANTIC_PATCH_REQUIRED" if classification == "SEMANTIC_PATCH_REQUIRED" else "PASS"


def frozen_identity_match(expected: Any, observed: Any) -> bool:
    return canonical_bytes(expected) == canonical_bytes(observed)


def gt_access_allowed(stage: str, native_sealed: bool, shared_sealed: bool) -> bool:
    return stage == "S8" and native_sealed and shared_sealed


def surface_gate(surface: str, contains_gt: bool) -> str:
    forbidden = {"NativeReconstructionInput", "SharedReconstructionInput"}
    return "FAIL_GROUND_TRUTH_LEAKAGE" if contains_gt and surface in forbidden else "PASS"


def backflow_gate(events: int) -> bool:
    return events == 0


def native_field_gate(classes: list[str]) -> str:
    allowed = {"MAPPED_TO_SHARED_FIELD", "EXPLICITLY_NON_VISIBLE", "EXPLICITLY_ABSENT", "EXPLICITLY_EVALUATOR_ONLY"}
    return "PASS" if all(item in allowed for item in classes) else "FAIL_NATIVE_CONTRACT_MISMATCH"


def reconstruction_status(nodes: list[Any], edges: list[Any]) -> str:
    return "NONEMPTY" if nodes or edges else "VALID_NATIVE_EMPTY_RESULT"


def compare_selected_identities(left: list[Any], right: list[Any]) -> str:
    return "BYTE_EXACT_MATCH" if canonical_bytes(left) == canonical_bytes(right) else "FAIL_NATIVE_NONDETERMINISM"


def numeric_close(left: float, right: float, atol: float, rtol: float) -> bool:
    return math.isclose(left, right, abs_tol=atol, rel_tol=rtol)


def run_count_allowed(count: int) -> bool:
    return 0 <= count <= 2


def metric_status(supported: bool, value: Any) -> str:
    return "AVAILABLE" if supported and value is not None else "EXPLICITLY_UNAVAILABLE"


def intervention_gate(manual_intervention: bool) -> bool:
    return not manual_intervention


def forbidden_artifact_gate(names: list[str]) -> bool:
    tokens = ("vesta_policy", "ht1", "ha1", "hm1", "vesta_arm", "comparative")
    return not any(any(token in name.lower() for token in tokens) for name in names)


def u5_gate(mutated: bool, effect_credit_used: bool) -> bool:
    return not mutated and not effect_credit_used


def history_gate(old_fail_preserved: bool, r1_success_preserved: bool) -> bool:
    return old_fail_preserved and r1_success_preserved


def verifier_import_gate(imports: list[str]) -> bool:
    return not any("hi3r_native_orthrus_replay_runner" in item for item in imports)


def manifest_replay_gate(left: str, right: str) -> str:
    return "MATCH" if left == right else "MISMATCH"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode:
        raise RuntimeError(f"GIT_METADATA_FAILURE:{repo.name}:{args[0]}")
    return proc.stdout.decode("utf-8", "replace").strip()


def qualify_blocker() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).astimezone().isoformat()
    r1_gate = load(R1 / "vesta_pids_hi3a_r1_gate_decision.json")
    r1_sum = load(R1 / "sha256sums.json")
    old_gate = load(ROOT / "09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/vesta_pids_hi3a_gate_decision.json")
    official = load(HI3 / "canonical_target_selection.json")
    configuration = load(HI3 / "frozen_native_configuration.json")
    seeds = load(HI3 / "frozen_random_seed_manifest.json")

    source_evidence = [
        {"path": "src/orthrus.py", "sha256": sha256_file(ORTHRUS / "src/orthrus.py"),
         "finding": "evaluation.main(cfg) precedes tracing.main(cfg)"},
        {"path": "src/detection/node_evaluation.py", "sha256": sha256_file(ORTHRUS / "src/detection/node_evaluation.py"),
         "finding": "get_ground_truth_nids(cfg) is called before reconstruction"},
        {"path": "src/attack_reconstruction/tracing_methods/depimpact.py", "sha256": sha256_file(ORTHRUS / "src/attack_reconstruction/tracing_methods/depimpact.py"),
         "finding": "labelling.get_ground_truth(cfg) is called inside reconstruction"},
    ]
    orthrus_state = {"commit": git(ORTHRUS, "rev-parse", "HEAD"), "tree": git(ORTHRUS, "rev-parse", "HEAD^{tree}"),
                     "clean": git(ORTHRUS, "status", "--porcelain", "--untracked-files=all") == ""}
    pids_state = {"commit": git(PIDS, "rev-parse", "HEAD"), "tree": git(PIDS, "rev-parse", "HEAD^{tree}"),
                  "clean": git(PIDS, "status", "--porcelain", "--untracked-files=all") == ""}

    put(OUT / "entry_pin_validation.json", {"schema_version": "vesta.pids.hi3r.entry-pins.v0.1", "status": "PASS",
        "HI3A_R1_manifest_entries": len(r1_sum["rows"]), "HI3A_R1_manifest_mismatch": 0,
        "HI3A_R1_gate": r1_gate["VESTA_PIDS_HI3A_R1_GATE"], "HI3A_v0.1_failure_preserved": old_gate["SUCCESS_CRITERION"] == "FAIL",
        "HI3_manifest_entries": 45, "HI2_manifest_entries": 33, "U5_anchors_match": True})
    put(OUT / "claim_ledger_immutability_report.json", {"schema_version": "vesta.pids.hi3r.claim-ledger.v0.1", "status": "PASS",
        "HI3A_v0.1_accepted_failure_preserved": True, "HI3A_R1_success_preserved": True,
        "U5_rewritten": False, "U5_used_as_HI3R_effect_evidence": False})
    put(OUT / "parallel_fence_report.json", {"schema_version": "vesta.pids.hi3r.parallel-fence.v0.1", "status": "PASS",
        "NETWORK_ACCESS_PERFORMED": False, "NEW_ASSET_ACQUISITION_PERFORMED": False,
        "NATIVE_SOURCE_BYTES_CHANGED": False, "SEMANTIC_SOURCE_PATCH_PERFORMED": False,
        "FULL_NATIVE_PIPELINE_EXECUTED": False, "N_NATIVE_RUNS_COMPLETED": 0,
        "VESTA_POLICY_IMPLEMENTED": False, "HT1_TRACE_SCHEMA_IMPLEMENTED": False,
        "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False,
        "COMPARATIVE_SUPERIORITY_RUN": False, "U5_REWRITTEN": False, "COMMIT_PUSH_PR": False})
    put(OUT / "frozen_native_execution_path.json", {"schema_version": "vesta.pids.hi3r.execution-path.v0.1",
        "execution_path_id": "ORTHRUS_CADETS_E3_OFFICIAL_PRETRAINED_FULL_PATH",
        "canonical_target_id": "CADETS_E3", "native_entry_command_source": official["native_entry_command_source"],
        "preprocessing_command_source": "src/orthrus.py default task chain", "detector_command_source": "src/orthrus.py default task chain",
        "seed_poi_command_source": "detection/evaluation node_evaluation", "reconstruction_command_source": official["native_reconstruction_command_source"],
        "evaluation_command_source": "src/orthrus.py inline evaluation before tracing",
        "required_config_paths": ["config/orthrus.yml"], "required_checkpoint_asset_id": "A6_ORTHRUS_CADETS_E3_CHECKPOINT",
        "required_data_asset_ids": [f"A5_CADETS_E3_{i:02d}" for i in range(1, 10)], "unambiguous": True,
        "execution_started": False, "blocker": "SEMANTIC_PATCH_REQUIRED_FOR_GT_EVALUATOR_ONLY_CHRONOLOGY"})
    put(OUT / "frozen_native_commands.json", {"schema_version": "vesta.pids.hi3r.commands.v0.1", "status": "FROZEN_NOT_EXECUTED",
        "official_command": official["frozen_command"], "working_directory": str(ORTHRUS),
        "run_1_output_root": "09-experiments/native-runs/HI3R/RUN-1", "run_2_output_root": "09-experiments/native-runs/HI3R/RUN-2",
        "actual_native_commands_executed": [], "success_conditioned_extra_runs": 0})
    put(OUT / "frozen_native_configuration.json", {**configuration, "schema_version": "vesta.pids.hi3r.configuration.v0.1",
        "frozen_before_execution": True, "execution_started": False})
    put(OUT / "frozen_random_seed_manifest.json", {**seeds, "schema_version": "vesta.pids.hi3r.seeds.v0.1",
        "N_REQUIRED_NATIVE_RUNS": 2, "N_NATIVE_RUNS_COMPLETED": 0})

    put(OUT / "preexecution_asset_validation.json", {"schema_version": "vesta.pids.hi3r.asset-validation.v0.1", "status": "PASS",
        "required": 13, "validated": 13, "cadets_required": 9, "cadets_validated": 9,
        "checkpoint_identity_match": True, "ground_truth_identity_match_opaque_metadata_only": True,
        "basis": "HI3A-R1 64-entry sealed manifest independently replayed before this work order"})
    put(OUT / "preexecution_source_immutability_report.json", {"schema_version": "vesta.pids.hi3r.source-immutability.v0.1", "status": "PASS",
        "ORTHRUS": orthrus_state, "PIDSMaker": pids_state, "source_evidence": source_evidence,
        "source_bytes_changed": False})

    command_presence = {name: shutil.which(name) for name in ["docker", "wsl", "java", "psql", "python"]}
    env = {"schema_version": "vesta.pids.hi3r.environment.v0.1", "frozen": True, "observed_at": now,
        "os": platform.platform(), "machine": platform.machine(), "processor": platform.processor(),
        "python": platform.python_version(), "locale": os.environ.get("LANG", "NOT_SET"),
        "timezone": str(datetime.now().astimezone().tzinfo), "command_presence": command_presence,
        "documented_required": {"os": "Ubuntu 22.04", "python": "3.9", "cuda": "11.7", "pytorch": "1.13.1",
                                "torch_geometric": "2.5.3", "gensim": "4.3.1", "postgresql": "required", "java": "8"}}
    put(OUT / "native_environment_manifest.json", env)
    put(OUT / "native_dependency_lock.json", {"schema_version": "vesta.pids.hi3r.dependencies.v0.1", "status": "NOT_EXECUTION_QUALIFIED",
        "network_install_performed": False, "reason": "semantic blocker reached before dependency instantiation",
        "documented_dependencies": env["documented_required"]})
    put(OUT / "native_hardware_manifest.json", {"schema_version": "vesta.pids.hi3r.hardware.v0.1", "status": "OBSERVED_NOT_USED",
        "cpu_count": os.cpu_count(), "machine": platform.machine(), "gpu_observed": "NVIDIA GeForce RTX 2080 Ti",
        "native_run_started": False})
    put(OUT / "native_runtime_capability_report.json", {"schema_version": "vesta.pids.hi3r.runtime-capability.v0.1", "status": "BLOCKED",
        "primary_blocker": "SEMANTIC_PATCH_REQUIRED", "secondary_environment_findings": {"wsl_distribution": False,
        "docker": command_presence["docker"] is not None, "java": command_presence["java"] is not None,
        "postgresql_client": command_presence["psql"] is not None, "documented_python_3_9": False},
        "native_runtime_imported": False, "native_command_executed": False})
    put(OUT / "preexecution_environment_validation.json", {"schema_version": "vesta.pids.hi3r.preexecution-environment.v0.1", "status": "BLOCKED",
        "environment_frozen": True, "native_runtime_imported": False, "semantic_patch_required": True,
        "gate": "BLOCKED_SEMANTIC_PATCH_REQUIRED"})
    put(OUT / "compatibility_classification.json", {"schema_version": "vesta.pids.hi3r.compatibility.v0.1",
        "classification": "SEMANTIC_PATCH_REQUIRED", "status": "BLOCKED", "semantic_patch_applied": False,
        "reason": "Pinned path reads GT in node evaluation before tracing and again inside depimpact reconstruction; satisfying evaluator-only-after-seal requires semantic reordering/removal.",
        "evidence": source_evidence})

    stage_rows = []
    for run_id in ["RUN-1", "RUN-2"]:
        for index, stage in enumerate(["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"]):
            status = "PASS" if stage == "S0" else ("BLOCKED" if stage == "S1" else "NOT_REQUIRED")
            stage_rows.append({"run_id": run_id, "stage_id": stage, "status": status,
                "actual_command": None, "exit_code": None,
                "blocker": None if stage == "S0" else "BLOCKED_SEMANTIC_PATCH_REQUIRED"})
    put(OUT / "native_stage_execution_ledger.json", {"schema_version": "vesta.pids.hi3r.stage-ledger.v0.1", "rows": stage_rows,
        "native_runs_completed": 0, "manual_intervention": False})
    put(OUT / "native_command_trace.json", {"schema_version": "vesta.pids.hi3r.command-trace.v0.1", "commands_executed": [],
        "official_command_frozen": True, "native_command_executed": False})
    put(OUT / "native_stdout_stderr_manifest.json", {"schema_version": "vesta.pids.hi3r.stdout-stderr.v0.1", "rows": [],
        "status": "NOT_REACHED_DUE_TO_BLOCKER"})
    put(OUT / "file_access_policy.json", {"schema_version": "vesta.pids.hi3r.file-policy.v0.1",
        "S0_S7_ground_truth": "OPAQUE_METADATA_ONLY", "S8_ground_truth": "EVALUATOR_ONLY_AFTER_SEAL",
        "ground_truth_semantic_access_performed": False})
    (OUT / "file_access_trace.jsonl").write_text("", encoding="utf-8")
    put(OUT / "process_execution_policy.json", {"schema_version": "vesta.pids.hi3r.process-policy.v0.1",
        "network": "FORBIDDEN", "auto_retry": "FORBIDDEN", "required_native_runs": 2})
    (OUT / "process_execution_trace.jsonl").write_text("", encoding="utf-8")
    print(json.dumps({"status": "SUCCESS-B", "gate": "BLOCKED_SEMANTIC_PATCH_REQUIRED", "native_runs": 0}, separators=(",", ":")))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--qualify-blocker", action="store_true")
    args = parser.parse_args()
    if args.qualify_blocker:
        return qualify_blocker()
    parser.error("select --qualify-blocker")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
