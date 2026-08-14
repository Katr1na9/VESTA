from __future__ import annotations

from pathlib import Path

from .result_types import R2ContractError


FORBIDDEN_TOKENS = ("evaluator_only", "ground_truth", "ground-truth", "cadets_e3", "cadets-e3", "u5_records")


def assert_public_synthetic_path(path: Path, *, root: Path) -> Path:
    resolved = path.resolve(strict=True)
    if root.resolve() not in resolved.parents:
        raise R2ContractError("FAIL_NATURAL_OR_GT_SCOPE_BREACH", detail=str(path))
    lowered = resolved.as_posix().lower()
    if any(token in lowered for token in FORBIDDEN_TOKENS):
        raise R2ContractError("FAIL_NATURAL_OR_GT_SCOPE_BREACH", detail=str(path))
    return resolved

