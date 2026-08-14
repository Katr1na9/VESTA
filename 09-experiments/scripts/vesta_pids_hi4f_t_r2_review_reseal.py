from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
REVIEW = ROOT / "08-writing/vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-review-packet-v0.1-20260807.md"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def main() -> int:
    review = (
        "# VESTA-PIDS-HI4F-T-R2 review packet (v0.1)\n\n"
        "Date: 2026-08-07  \n"
        "Work order: `vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1`  \n"
        "System: VESTA\n\n"
        "## Decision\n\n"
        "`SUCCESS-B / BLOCKED_NEW_HT2_CONTRACT_REJECTION`\n\n"
        "The frozen Track F → C1 path generated and sealed the ordinary J01 canonical HT2 request, but native HT2 rejected it with `INVALID_EVIDENCE_INDEX` at `$.evidence_index.node_ids`. The request SHA is `e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011`; the rejection-record SHA is `406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3`. No repair, fixture rewrite, expectation rewrite, or stack rewrite was attempted.\n\n"
        "## Immutable ledgers and entry integrity\n\n"
        "FX1-R1 372/372, A1 62/62, FX1 85/85, historical R1 134/134, C1 117/117, Track F 210/210, HT2 140/140, and the remaining HI4F/HT1/HI4/HI3R inventories all matched. The executable fixture bundle remained byte-identical. Historical HI4F-T, R1, and FX1 remain SUCCESS-B with their original gates. A1 remains future-execution-only and is not rewritten as recovered historical intent.\n\n"
        "## Execution chronology and blocker precedence\n\n"
        "J01 was the first deterministic fixture. Track F and C1 completed, the original F6 remained immutable, non-operation payload invariance passed, and the canonical four-operation request was sealed before HT2. HT2 then rejected the unmutated request. This is the earliest material scientific blocker and remains primary. RUN-B and J02–J20 were not executed.\n\n"
        "Four identical J01 pipeline invocations occurred while sealing the result. Attempts 1–3 reached the same HT2 rejection and then exposed three R2-only `None` handling defects in lineage, expected-result, and F7 packaging. Those attempts are preserved in `execution_attempt_ledger.json`; they did not change inputs, stacks, the request, or the blocker. Attempt 4 sealed the result.\n\n"
        "## Lineage, no-backflow, and verifier\n\n"
        "Raw-to-HT2-rejection lineage is complete and exact, with no fuzzy identity resolution and no fabricated compiled objects. No-backflow passed. The stdlib-only independent verifier imported none of the issuer or runtime stacks and reported 143/143 MATCH.\n\n"
        "## Tests and regressions\n\n"
        "R2: 160 passed. Track F: 40 passed. C1: 19 passed. HT2: 51 passed. Historical R1: 18 passed. A1: 46 passed. FX1-R1: 105 passed. The first C1 regression attempt had one system-temp ACL setup error after 18 passes; the unchanged suite passed 19/19 with a workspace-local pytest temp directory. TDD RED was nine collection errors before the R2 package existed; final GREEN is 160/160.\n\n"
        "## F7, replay, and downstream ceiling\n\n"
        "No successful fixture F7 manifest, integrated F7 output, or integrated stack was created. Replay is `NOT_COMPLETE` because RUN-B was correctly not started. Natural-input readiness is not requestable or authorized; F8, natural data, CADETS_E3, Ground Truth, U5, Track N, and official ORTHRUS runtime counts are all zero. No natural competition, fair A/B, or superiority claim is made.\n\n"
        "## Git and artifact policy\n\n"
        "No stage, commit, push, or PR was performed. The pre-existing dirty worktree was preserved. The full pre-run Git snapshot was not captured; this limitation is explicit, while byte-level fixture, historical, A1, Track F, C1, and HT2 immutability checks all pass.\n\n"
        "## Required handoff\n\n"
        "```text\n"
        "WORK_ORDER: vesta-pids-hi4f-t-r2-track-f-c1-ht2-synthetic-integration-replay-v0.1\n"
        "SYSTEM_NAME: VESTA\n"
        "SUCCESS_CRITERION: SUCCESS-B\n"
        "VESTA_PIDS_HI4F_T_R2_GATE: BLOCKED_NEW_HT2_CONTRACT_REJECTION\n"
        "PRIMARY_BLOCKER: J01 / INVALID_EVIDENCE_INDEX / $.evidence_index.node_ids\n"
        "REPAIR_ATTEMPTED: false\n"
        "N_EXECUTION_ATTEMPTS: 4\n"
        "N_UNIQUE_FIXTURE_VARIANTS_EXECUTED: 1\n"
        "N_TRACK_F_FIXTURE_PIPELINE_INVOCATIONS_TOTAL: 4\n"
        "N_C1_ALIGNMENT_INVOCATIONS_TOTAL: 4\n"
        "N_HT2_RUNTIME_INVOCATIONS_TOTAL: 4\n"
        "N_RUN_B_EXECUTION_VARIANTS_EXECUTED: 0\n"
        "INTEGRATION_REPLAY_STATUS: NOT_COMPLETE\n"
        "INDEPENDENT_VERIFIER_STATUS: MATCH (143/143)\n"
        "R2_TEST_STATUS: PASS (160/160)\n"
        "AUTHORIZED_REGRESSION_STATUS: PASS (279/279)\n"
        "F7_INTEGRATED_OUTPUT_SEALED: false\n"
        "INTEGRATED_STACK_FROZEN: false\n"
        "TRACK_F_NATURAL_INPUT_READINESS_REQUESTABLE: false\n"
        "F8_EVALUATOR_EXECUTED: false\n"
        "N_NATURAL_RECORDS_READ: 0\n"
        "N_CADETS_E3_RECORDS_READ: 0\n"
        "N_GROUND_TRUTH_DATA_RECORDS_READ: 0\n"
        "N_U5_RECORDS_READ: 0\n"
        "SUPERIORITY_AUTHORIZED: false\n"
        "GIT: no stage/commit/push/PR\n"
        "REQUEST: Reviewer #1 accept | request_revision | reject\n"
        "```\n"
    )
    REVIEW.write_text(review, encoding="utf-8", newline="\n")

    inventory_path = RESULT / "sha256sums.json"
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    paths = {ROOT / row["path"] for row in inventory["rows"]}
    paths.update({REVIEW, Path(__file__).resolve()})
    paths = {path.resolve() for path in paths if path.is_file() and path.resolve() != inventory_path.resolve()}
    rows = [
        {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}
        for path in sorted(paths)
    ]
    inventory_path.write_text(
        json.dumps({"status": "COMPLETE", "entries": len(rows), "rows": rows}, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
