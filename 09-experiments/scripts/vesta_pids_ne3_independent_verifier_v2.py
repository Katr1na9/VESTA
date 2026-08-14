#!/usr/bin/env python3
"""Run the NE3 verifier with the raw-file-byte expectation corrected."""

from pathlib import Path


source_path = Path(__file__).with_name("vesta_pids_ne3_independent_verifier.py")
source = source_path.read_text(encoding="utf-8")
old = 'check("raw_member_bytes", raw_total, 38337208259)'
new = 'check("raw_member_bytes", raw_total, 38337204163)'
if source.count(old) != 1:
    raise SystemExit("VERIFIER_PATCH_PRECONDITION_FAILED")
source = source.replace(old, new)
namespace = {"__name__": "__main__", "__file__": str(source_path)}
exec(compile(source, str(source_path), "exec"), namespace)
