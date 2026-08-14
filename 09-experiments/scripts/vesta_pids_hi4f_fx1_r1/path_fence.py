from __future__ import annotations

from pathlib import Path


ALLOWED_PARTS = {
    "VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1",
    "VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1",
    "vesta_pids_hi4f_fx1_r1",
}


def assert_allowed_path(path: str | Path) -> Path:
    target = Path(path)
    if not any(part in ALLOWED_PARTS for part in target.parts):
        raise ValueError(f"write outside R1 scope: {target}")
    if "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1" in target.parts:
        raise ValueError("historical fixture directory is read-only")
    return target

