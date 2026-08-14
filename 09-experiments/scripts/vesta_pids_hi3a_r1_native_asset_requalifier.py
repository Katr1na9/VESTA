#!/usr/bin/env python3
"""Required HI3A-R1 entry point; implementation is split into audited modules."""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import vesta_pids_hi3a_r1_core as _core
import vesta_pids_hi3a_r1_filteraware as _filteraware
from vesta_pids_hi3a_r1_core import *  # noqa: F401,F403


def _manifest_dispatch(path: Path, expected_count: int) -> dict:
    data = _core.load_json(path)
    rows = data.get("rows", data.get("entries", []))
    mismatches = []
    for row in rows:
        target = _core.ROOT / row["path"]
        actual = _core.file_hash(target)[1] if target.is_file() else None
        if actual != row["sha256"]:
            mismatches.append(row["path"])
    return {"path":path.relative_to(_core.ROOT).as_posix(),"expected_entries":expected_count,"actual_entries":len(rows),"missing_or_mismatch":mismatches,"match":len(rows) == expected_count and not mismatches}


def main() -> int:
    import vesta_pids_hi3a_r1_runner as runner
    runner._canonical = _core._canonical
    runner.verify_manifest_file = _manifest_dispatch
    runner.source_tree_manifest = lambda repo, gt, trace: _filteraware.source_tree_manifest(repo, gt, trace, _core)
    runner.opaque_tree_qualification = lambda root, handler: _filteraware.opaque_tree_qualification(root, handler, _core)
    return runner.main()


if __name__ == "__main__":
    raise SystemExit(main())
