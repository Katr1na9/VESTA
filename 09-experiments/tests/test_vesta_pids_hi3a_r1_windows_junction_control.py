#!/usr/bin/env python3
"""Windows junction fallback for mandatory T18 when symlink privilege is absent."""
from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "09-experiments/scripts/vesta_pids_hi3a_r1_native_asset_requalifier.py"
SPEC = importlib.util.spec_from_file_location("vesta_pids_hi3a_r1_junction_under_test", MODULE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load HI3A-R1 requalifier")
R1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R1)


class HI3AR1WindowsJunctionControl(unittest.TestCase):
    def test_t18_junction_into_gt_is_opaque_and_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "Ground_Truth"
            root.mkdir()
            alias = base / "junction_alias"
            made = subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(root)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            self.assertEqual(made.returncode, 0)
            handler = R1.GroundTruthOpaqueMetadataHandler([root])
            self.assertEqual(handler.classify_path(alias / "x"), "GT_OPAQUE")
            self.assertEqual(handler.authorize_generic_scanner(alias / "x")["status"], "REJECT_PRE_OPEN")


if __name__ == "__main__":
    unittest.main()
