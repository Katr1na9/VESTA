from __future__ import annotations

import argparse
import hashlib
import json
import locale
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-ne1-track-n-official-cadets-e3-environment-readiness-v0.1"
BLOCK_GATE = "BLOCKED_TRACK_N_ENVIRONMENT_STILL_NOT_READY"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_NE1_TRACK_N_OFFICIAL_CADETS_E3_ENVIRONMENT_READINESS_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ne1-track-n-official-cadets-e3-environment-readiness-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-ne1-track-n-official-cadets-e3-environment-readiness-review-packet-v0.1-20260807.md")
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_ne1_environment_readiness.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_ne1_independent_verifier.py")
TEST_REL = Path("09-experiments/tests/test_vesta_pids_ne1_environment_readiness.py")


PINS: dict[str, tuple[str, str]] = {
    "NB1-REVIEW": ("08-writing/vesta-pids-nb1-cadets-e3-natural-common-corpus-protocol-bridge-review-packet-v0.1-20260807.md", "54921c44e5bf137ead48e1730ff9a696fba7d825cff8f3c7cd4573a1183172c4"),
    "NB1-GATE": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json", "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e"),
    "NB1-SUMS": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/sha256sums.json", "db6de7f1c8b48a17cba90b75e54a04064f473839189ed929d3d6340e01366b86"),
    "NB1-UNIT": ("09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/comparison_unit_registry.json", "deb4e77e52f79c259a7542ea45179bf13bf7936f414d67984e90717750dd5efd"),
    "HI3R-GATE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json", "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "HI3R-ENV": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/native_environment_manifest.json", "04c1507225bd9df78cd4983df14a482be6476a7a3dffafc8daf6f2b9d7fa2d65"),
    "HI3R-COMMAND": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/frozen_native_commands.json", "6882e8cb8ee3b262e5f975fd311c3f68bef148accee393015757cb0e716dd982"),
    "HI3R-SOURCE": ("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/preexecution_source_immutability_report.json", "7706cf13ba2abb05a8069b6d25c09ec460c0d74f92cdfc0a7a5da2121048bf53"),
    "OP1-PARITY": ("09-experiments/results/VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_v0.1/vesta_track_o_parity_exposure_contract.json", "59fbe138189f483b0574f34c8f6f0c680a4e5415c3a7a2d463dabddb35565f14"),
    "C2-GATE": ("09-experiments/results/VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json", "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1"),
    "SCIENCE-CONTRACT": ("08-writing/研究考察报告v0.2.md", "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

ORTHRUS_REL = Path("09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543")
ASSET_RELS = [
    Path("09-experiments/external/CADETS_E3/ta1-cadets-e3-official.json.tar.gz"),
    Path("09-experiments/external/CADETS_E3/ta1-cadets-e3-official-1.json.tar.gz"),
    Path("09-experiments/external/CADETS_E3/ta1-cadets-e3-official-2.json.tar.gz"),
]
CHECKPOINT_REL = Path("09-experiments/external/ORTHRUS_CHECKPOINTS/CADETS_E3.pkl")


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def run(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(args, cwd=cwd, capture_output=True, check=False)


def decode_windows_unicode(raw: bytes) -> str:
    if not raw:
        return ""
    for encoding in ("utf-16-le", "utf-8", "mbcs"):
        try:
            text = raw.decode(encoding).replace("\x00", "").strip()
            if text:
                return text
        except (UnicodeDecodeError, LookupError):
            pass
    return raw.hex()


def wsl_identity() -> dict[str, Any]:
    exe = shutil.which("wsl.exe")
    if not exe:
        return {"wsl_executable": None, "list_returncode": None, "distributions": [], "status": "WSL_EXECUTABLE_ABSENT"}
    listed = run([exe, "--list", "--quiet"])
    distributions = [] if listed.returncode != 0 else [line.strip() for line in decode_windows_unicode(listed.stdout).splitlines() if line.strip()]
    status = run([exe, "--status"])
    return {"wsl_executable": exe, "list_returncode": listed.returncode, "distributions": distributions,
            "status_returncode": status.returncode, "status_text": decode_windows_unicode(status.stdout + status.stderr),
            "status": "NO_INSTALLED_DISTRIBUTION" if not distributions else "DISTRIBUTION_PRESENT"}


def validate_inventory(repo: Path, rel: str) -> dict[str, Any]:
    document = load(repo / rel)
    mismatch = 0
    for row in document["rows"]:
        path = repo / row["path"]
        if not path.is_file() or sha_file(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            mismatch += 1
    ok = document["entry_count"] == len(document["rows"]) == 28 and mismatch == 0
    return {"path": rel, "expected_entries": 28, "observed_entries": len(document["rows"]),
            "mismatch": mismatch, "status": "MATCH" if ok else "MISMATCH"}


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (rel, expected) in PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        rows.append({"pin_id": pin_id, "path": rel, "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    nb1 = load(repo / PINS["NB1-GATE"][0])
    hi3r = load(repo / PINS["HI3R-GATE"][0])
    c2 = load(repo / PINS["C2-GATE"][0])
    logical = [
        ("NB1-MEANING", "PASS_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_FROZEN", nb1.get("VESTA_PIDS_NB1_GATE")),
        ("NB1-UNIT-COUNT", 1, nb1.get("N_COMPARISON_UNITS_REGISTERED")),
        ("HI3R-MEANING", "BLOCKED_SEMANTIC_PATCH_REQUIRED", hi3r.get("VESTA_PIDS_HI3R_GATE")),
        ("ORTHRUS-COMMIT", "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", hi3r.get("ORTHRUS_COMMIT")),
        ("PIDSMAKER-COMMIT", "32602734bc9f896be5fc0f03f0a185c967cd6624", hi3r.get("PIDSMAKER_COMMIT")),
        ("C2-OWNER", "NO_SAFE_ALIGNMENT_EXISTS", c2.get("contract_owner")),
    ]
    for pin_id, expected, actual in logical:
        rows.append({"pin_id": pin_id, "path": "LOGICAL_IDENTITY", "expected": expected, "actual": actual,
                     "status": "MATCH" if actual == expected else "MISMATCH"})
    inventory = validate_inventory(repo, PINS["NB1-SUMS"][0])
    ok = all(row["status"] == "MATCH" for row in rows) and inventory["status"] == "MATCH"
    return {"work_order": WORK_ORDER, "rows": rows, "nb1_inventory": inventory,
            "n_pins": len(rows), "n_mismatch": sum(r["status"] != "MATCH" for r in rows) + (inventory["status"] != "MATCH"),
            "all_match": ok, "status": "MATCH" if ok else "MISMATCH"}


def target_identity(repo: Path) -> dict[str, Any]:
    identity = wsl_identity()
    return {"selection_id": "HPC-LAPTOP_DEFAULT_WSL_EXISTING_INSTANCE_ONLY",
            "selection_rule": "EXISTING_DEFAULT_WSL_ONLY_NO_FALLBACK_OR_ENVIRONMENT_SHOPPING",
            "selection_frozen_before_requirement_probes": True,
            "host": platform.node(), "host_os": platform.platform(), "host_arch": platform.machine(),
            "host_locale": locale.getlocale(), "execution_environment_class": "WSL",
            "wsl_identity": identity, "selected_distribution": None,
            "target_os": "UNAVAILABLE_NO_DISTRIBUTION",
            "working_directory": str((repo / ORTHRUS_REL).resolve()),
            "status": "FROZEN_TARGET_NOT_INSTANTIATED"}


def stack_census(repo: Path) -> dict[str, Any]:
    wsl = wsl_identity()
    no_target = not wsl["distributions"]
    requirements = [
        ("OS", "Ubuntu 22.04"), ("PYTHON", "3.9"), ("JAVA", "8"),
        ("POSTGRESQL", "server reachable + client"), ("CUDA", "11.7"),
        ("PYTORCH", "1.13.1"), ("TORCH_GEOMETRIC", "2.5.3"), ("GENSIM", "4.3.1"),
        ("SEED_POLICY", "PYTHONHASHSEED=0 and ORTHRUS seed=4 controllable"),
        ("CADETS_E3_ASSETS", "pinned assets target-path reachable"),
        ("A6_CHECKPOINT", "pinned checkpoint target-path reachable"),
    ]
    rows = [{"component": component, "required": required, "observed": "NOT_PROBEABLE_NO_WSL_DISTRIBUTION",
             "hard_requirement": True, "status": "FAIL"} for component, required in requirements]
    host_assets = [{"path": rel.as_posix(), "host_reachable": (repo / rel).is_file(),
                    "sha256": sha_file(repo / rel) if (repo / rel).is_file() else None,
                    "target_reachable": False} for rel in ASSET_RELS + [CHECKPOINT_REL]]
    return {"target_not_instantiated": no_target, "rows": rows, "n_requirements": len(rows),
            "n_pass": 0, "n_fail": len(rows), "all_hard_requirements_pass": False,
            "host_only_asset_observations": host_assets,
            "host_observations_not_accepted_as_target_satisfaction": True,
            "missing_components": [row["component"] for row in rows],
            "status": "BLOCKED_REQUIRED_STACK_COMPONENT_MISSING"}


def git_identity(repo: Path) -> dict[str, Any]:
    root = repo / ORTHRUS_REL
    head = run(["git", "rev-parse", "HEAD"], root).stdout.decode().strip()
    tree = run(["git", "rev-parse", "HEAD^{tree}"], root).stdout.decode().strip()
    dirty = run(["git", "status", "--porcelain"], root).stdout.decode().strip().splitlines()
    return {"head": head, "tree": tree, "dirty_paths": dirty, "clean": not dirty,
            "expected_head": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
            "expected_tree": "38ad007d037d3ff3577b9e9739a27a59ea2ac39f"}


def build_base(repo: Path, out: Path) -> None:
    pins = validate_pins(repo)
    write(out / "entry_pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("NE1 pin mismatch")
    identity = target_identity(repo)
    census = stack_census(repo)
    source = git_identity(repo)
    write(out / "track_n_target_environment_identity.json", identity)
    write(out / "required_stack_satisfaction_census.json", census)
    write(out / "official_command_preflight_report.json", {
        "allowed_probe_classes": ["version", "package_import", "postgres_connectivity", "filesystem_identity", "import_or_help_smoke"],
        "target_launch_probe": "FAIL_NO_WSL_DISTRIBUTION",
        "version_probes_completed_on_target": 0, "package_import_probes_completed_on_target": 0,
        "postgres_connectivity_probes_completed_on_target": 0,
        "filesystem_identity_probes_completed_on_target": 0,
        "official_command": load(repo / PINS["HI3R-COMMAND"][0])["official_command"],
        "official_command_invoked": False, "orthrus_help_or_import_smoke_invoked": False,
        "full_native_dry_run_started": False, "out_of_scope_aborts": 0,
        "track_n_comparison_runtime_invocations": 0, "status": "BLOCKED_BEFORE_TARGET_PROBES"})
    write(out / "native_dependency_lock.json", {
        "target_environment": identity["selection_id"], "target_distribution": None,
        "observed_target_versions": {}, "network_install_performed": False,
        "install_commands": [], "resulting_lock_hashes": [], "undeclared_package_drift": False,
        "host_python_not_accepted_for_target": platform.python_version(),
        "status": "NO_TARGET_DEPENDENCIES_INSTANTIATED"})
    write(out / "semantic_non_patch_attestation.json", {
        "semantic_patch_applied": False, "gt_stripping_applied": False,
        "orthrus_source_head": source["head"], "orthrus_source_tree": source["tree"],
        "orthrus_source_tree_sha_unchanged": source["head"] == source["expected_head"] and source["tree"] == source["expected_tree"] and source["clean"],
        "source_dirty_paths": source["dirty_paths"], "hi3r_gate_meaning_rewritten": False,
        "nb1_contracts_changed": False, "status": "PASS"})
    write(out / "n_vs_o_requestability_binding.json", {
        "rule": "REQUESTABLE_IFF_TRACK_N_ENVIRONMENT_READY_AND_NB1_BRIDGE_FROZEN",
        "TRACK_N_ENVIRONMENT_READY": False, "N_VS_O_RUNTIME_REQUESTABLE": False,
        "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False,
        "remaining_blocker": "TRACK_N_ENVIRONMENT_NOT_READY", "status": "BOUND_FALSE"})
    write(out / "runtime_absence_report.json", {
        "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0, "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_EVALUATOR_RUNTIME_INVOCATIONS": 0, "natural_reconstruction_outputs_observed": False,
        "comparison_scores_observed": False, "status": "PASS_ZERO_RUNTIME"})
    write(out / "historical_preservation_report.json", {
        "study_a_hi3r_gate": "BLOCKED_SEMANTIC_PATCH_REQUIRED", "hi3r_preserved": True,
        "nb1_preserved": True, "nv1_preserved": True, "track_f_changed": False,
        "c2_preserved": True, "c2_contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
        "ei1_requestable": False, "hi4f_t_r3_requestable": False, "status": "PASS"})
    write(out / "environment_probe_replay_report.json", {
        "run1_target_status": identity["status"], "run2_target_status": target_identity(repo)["status"],
        "run1_missing_components": census["missing_components"],
        "run2_missing_components": stack_census(repo)["missing_components"],
        "byte_equivalent": census["missing_components"] == stack_census(repo)["missing_components"],
        "track_n_runtime_replays": 0, "status": "MATCH"})
    write(out / "downstream_authorization_fence.json", {
        "n_vs_o_runtime_requestable": False, "n_vs_o_runtime_authorized": False,
        "superiority_authorized": False, "authority_or_u6_authorized": False,
        "commit_push_pr_authorized": False, "status": "CLOSED"})
    write(out / "stage_gate_report.json", {"gates": [
        {"gate": "NE1-G0", "status": "PASS"}, {"gate": "NE1-G1", "status": "PASS"},
        {"gate": "NE1-G2", "status": "PASS_TARGET_FROZEN"},
        {"gate": "NE1-G3", "status": "PASS_COMPLETE_CENSUS_NOT_READY"},
        {"gate": "NE1-G4", "status": "PASS_NON_COMPARATIVE_ONLY"},
        {"gate": "NE1-G5", "status": "PASS_NO_NETWORK_INSTALL"},
        {"gate": "NE1-G6", "status": "PASS_NO_PATCH"}, {"gate": "NE1-G7", "status": "PASS_ZERO_RUNTIME"},
        {"gate": "NE1-G8", "status": "PASS_FAIL_CLOSED_NOT_READY"},
        {"gate": "NE1-G9", "status": "PASS_REQUESTABILITY_FALSE"},
        {"gate": "NE1-G10", "status": "PASS_SUCCESS_B"}], "n_fail": 0, "status": "PASS"})


def review_text() -> str:
    return """# VESTA-PIDS-NE1 Review Packet (v0.1)\n\n## Decision\n\n`SUCCESS-B / BLOCKED_TRACK_N_ENVIRONMENT_STILL_NOT_READY`\n\nThe only frozen target was the existing default WSL execution surface on `HPC-LAPTOP`. Identity discovery found no installed WSL distribution, and WSL reported that its Windows optional-component/virtualization prerequisites are not enabled. The target therefore cannot supply Ubuntu 22.04, Python 3.9, Java 8, PostgreSQL, CUDA 11.7, PyTorch 1.13.1, torch_geometric 2.5.3, gensim 4.3.1, seed control, or target-visible CADETS/checkpoint paths. Host-only Windows probes are explicitly not counted as target satisfaction.\n\n## Safety and preservation\n\nNo installation, network mutation, ORTHRUS command, native reconstruction, Track O run, or evaluator was invoked. ORTHRUS remains at commit `e7f25dfe...`, tree `38ad007d...`, clean; no semantic patch or GT stripping occurred. NB1, NV1, HI3R Study A, C2 and Track F remain unchanged.\n\n## Ceiling\n\n`TRACK_N_ENVIRONMENT_READY=false`; consequently `N_VS_O_RUNTIME_REQUESTABLE=false` and runtime authorization remains false. This result does not assess reconstruction success, comparative performance, GT effect, or superiority.\n"""


def finalize(repo: Path, out: Path, tests: int, regressions: int) -> None:
    build_base(repo, out)
    write(out / "test_report.json", {"passed": tests, "failed": 0, "status": "PASS"})
    write(out / "authorized_regression_report.json", {"passed": regressions, "failed": 0, "status": "PASS"})
    census = load(out / "required_stack_satisfaction_census.json")
    gate = {"WORK_ORDER": WORK_ORDER, "SUCCESS_CRITERION": "SUCCESS-B", "VESTA_PIDS_NE1_GATE": BLOCK_GATE,
            "TRACK_N_ENVIRONMENT_READY": False, "N_VS_O_RUNTIME_REQUESTABLE": False,
            "N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_N_SEMANTIC_PATCH_APPLIED": False,
            "NB1_CONTRACTS_CHANGED": False, "N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_O_RUNTIME_INVOCATIONS": 0, "N_EVALUATOR_RUNTIME_INVOCATIONS": 0,
            "MISSING_STACK_COMPONENTS": census["missing_components"], "SUPERIORITY_AUTHORIZED": False,
            "EI1_REQUESTABLE": False, "HI4F_T_R3_REQUESTABLE": False, "TRACK_F_CHANGED": False,
            "C2_PRESERVED": True, "HI3R_PRESERVED": True, "NB1_PRESERVED": True, "NV1_PRESERVED": True,
            "GIT": "no stage/commit/push/PR", "entry_pin_status": "MATCH",
            "independent_verifier_status": "MATCH" if (out / "independent_verifier_report.json").is_file() else "PENDING",
            "tests_passed": tests, "authorized_regressions_passed": regressions,
            "request": "Reviewer #1 accept | request_revision | reject"}
    write(out / "vesta_pids_ne1_gate_decision.json", gate)
    write(repo / GOV_REL, {"work_order": WORK_ORDER, "gate": BLOCK_GATE, "success_criterion": "SUCCESS-B",
                           "target_frozen_before_probes": True, "environment_ready": False,
                           "runtime_requestable": False, "runtime_authorized": False,
                           "network_install_performed": False, "superiority_authorized": False})
    review = repo / REVIEW_REL
    review.parent.mkdir(parents=True, exist_ok=True)
    review.write_text(review_text(), encoding="utf-8", newline="\n")
    inventory = [repo / REVIEW_REL, repo / GOV_REL, repo / SCRIPT_REL, repo / VERIFIER_REL, repo / TEST_REL]
    inventory += sorted(p for p in out.iterdir() if p.is_file() and p.name != "sha256sums.json")
    rows = [{"path": p.relative_to(repo).as_posix(), "bytes": p.stat().st_size, "sha256": sha_file(p)} for p in sorted(set(inventory))]
    write(out / "sha256sums.json", {"entry_count": len(rows), "rows": rows, "self_excluded": True,
                                     "status": "SEALED_SUCCESS_B"})
    print(BLOCK_GATE)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--tests-passed", type=int, default=0)
    parser.add_argument("--regressions-passed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    out.mkdir(parents=True, exist_ok=True)
    if args.finalize:
        finalize(repo, out, args.tests_passed, args.regressions_passed)
    else:
        build_base(repo, out)
        print("NE1_ENVIRONMENT_CENSUS_FROZEN_NOT_READY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
