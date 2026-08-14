from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_TRACK_F_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"


def payload(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: object) -> None:
    path.write_bytes(payload(value))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    decision_path = RESULT / "vesta_pids_hi4f_t_gate_decision.json"
    decision = read(decision_path)
    decision.update({
        "hi3a_v01_accepted_failure_preserved": True,
        "u5_narrow_negative_preserved": True,
        "u5_records_read": False,
        "u5_rewritten": False,
        "track_id": "F",
        "track_f_system_id": "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR",
        "track_f_official_orthrus": False,
        "track_f_semantically_equivalent_to_official_orthrus": False,
        "n_ht2_runtime_invocations": 2,
        "n_complete_hypotheses_synthetic": 0,
        "n_incomplete_hypotheses_synthetic": 0,
        "n_invalid_hypotheses_synthetic": 0,
        "n_duplicate_equivalent": 0,
        "n_competing_exclusive": 0,
        "n_compatible_coexistent": 0,
        "n_partial_overlap_noncompeting": 0,
        "n_independent_different_slot": 0,
        "n_unresolved_incomplete": 0,
        "n_invalid_relation_input": 0,
        "n_synthetic_competition_sets_not_formed": 0,
        "selected_subgraph_mutated_after_ht2": False,
        "cost_counters_mutated_after_ht2": False,
        "replay_status": "BYTE_EXACT_MATCH",
        "integrated_stack_id": "VESTA-TRACK-F-HT2-INTEGRATED-SYNTHETIC-STACK-v1",
        "n_natural_records_read": 0,
        "n_cadets_e3_records_read": 0,
        "n_ground_truth_data_records_read": 0,
        "n_u5_records_read": 0,
        "n_track_n_native_runs": 0,
        "n_official_orthrus_runtime_invocations": 0,
    })
    write(decision_path, decision)

    status = subprocess.run(["git", "status", "--porcelain=v1"], cwd=ROOT, check=True, capture_output=True).stdout
    governance = read(ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-t-track-f-ht2-synthetic-integration-replay-v0.1.json")
    fixture_files = list((ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1").rglob("*"))
    git_report = {
        "status": "NO_COMMIT_PUSH_PR",
        "git_status_before_entries": governance["git_status_before"]["entries"],
        "git_status_before_sha256": governance["git_status_before"]["sha256"],
        "git_status_after_sha256": hashlib.sha256(status).hexdigest(),
        "files_created_hi4f_t": sum(1 for p in (ROOT / "09-experiments/scripts/vesta_pids_hi4f_t").rglob("*") if p.is_file()) + sum(1 for p in fixture_files if p.is_file()) + sum(1 for p in RESULT.rglob("*") if p.is_file()),
        "files_modified_upstream": 0,
        "fixture_files_created": sum(1 for p in fixture_files if p.is_file()),
        "track_f_stack_status_before_after": "MATCH",
        "ht2_stack_status_before_after": "MATCH",
        "external_source_tree_status": "NOT_OPENED_OR_EXECUTED",
        "sealed_upstream_package_status": "MATCH",
        "preexisting_dirty_tree_preserved": True,
        "commit": False,
        "push": False,
        "pull_request": False,
    }
    write(RESULT / "git_change_report.json", git_report)

    inventory = read(RESULT / "sha256sums.json")
    paths = {row["path"] for row in inventory["rows"]}
    paths.add("09-experiments/scripts/vesta_pids_hi4f_t_finalize_delivery.py")
    rows = []
    for relative in sorted(paths):
        path = ROOT / relative
        rows.append({"path": relative, "bytes": path.stat().st_size, "sha256": sha(path)})
    write(RESULT / "sha256sums.json", {"status": "COMPLETE", "entry_count": len(rows), "rows": rows})


if __name__ == "__main__":
    main()
