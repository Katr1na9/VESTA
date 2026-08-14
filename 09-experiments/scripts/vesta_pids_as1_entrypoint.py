from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

from vesta_pids_as1 import CORE_ARTIFACTS, RESULT_REL, WORK, generate


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    path.write_text(payload, encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or (repo / RESULT_REL)).resolve()
    if repo not in out.parents:
        raise SystemExit("BLOCKED_AS1_OUTPUT_OUTSIDE_REPO")
    with tempfile.TemporaryDirectory(prefix="vesta_as1_dual_", dir=repo / "09-experiments") as scratch_name:
        scratch = Path(scratch_name)
        run_a, run_b = scratch / "run_a", scratch / "run_b"
        generate(repo, run_a, out)
        generate(repo, run_b, out)
        rows = []
        for name in CORE_ARTIFACTS:
            a, b = run_a / name, run_b / name
            a_sha, b_sha = sha(a), sha(b)
            match = a.read_bytes() == b.read_bytes()
            rows.append({"artifact": name, "run_a_sha256": a_sha, "run_b_sha256": b_sha, "status": "MATCH" if match else "MISMATCH"})
            if not match:
                raise SystemExit(f"BLOCKED_ANSWER_SPACE_REPLAY_MISMATCH:{name}")
        out.mkdir(parents=True, exist_ok=True)
        for name in CORE_ARTIFACTS:
            shutil.copyfile(run_a / name, out / name)
    write(out / "dual_generation_report.json", {
        "core_artifacts": rows,
        "dual_generation": "MATCH",
        "n_match": len(rows),
        "n_mismatch": 0,
        "phase0_source": str((repo / RESULT_REL).relative_to(repo)).replace("\\", "/"),
        "status": "MATCH",
        "work_order": WORK,
    })
    print(json.dumps({"status": "MATCH", "core_artifacts": len(rows), "out": str(out)}, sort_keys=True))


if __name__ == "__main__":
    main()
