from __future__ import annotations

from pathlib import Path

from .constants import FORBIDDEN_PATH_TOKENS
from .result_types import IntegrationError


def validate_synthetic_fixture_path(path: Path, allowed_roots: list[Path]) -> Path:
    candidate = path.resolve(strict=False)
    lowered = candidate.as_posix().lower()
    if any(token in lowered for token in FORBIDDEN_PATH_TOKENS):
        raise IntegrationError("FORBIDDEN_PATH", detail=str(candidate))
    roots = [root.resolve(strict=False) for root in allowed_roots]
    if not any(candidate == root or root in candidate.parents for root in roots):
        raise IntegrationError("FIXTURE_PATH_OUTSIDE_REGISTERED_ROOT", detail=str(candidate))
    return candidate
