from __future__ import annotations

from pathlib import Path

from .error_codes import ContractError


FORBIDDEN_PARTS = ("cadets_e3", "ground_truth", "ground truth", "u5", "orthrus", "pidsmaker", "native-run", "native_run")


def validate_input_path(path: str | Path, *, allowed_roots: list[str | Path]) -> Path:
    candidate = Path(path).resolve(strict=False)
    lowered = str(candidate).replace("\\", "/").lower()
    if any(token in lowered for token in FORBIDDEN_PARTS):
        raise ContractError("FORBIDDEN_PATH_BEFORE_OPEN", detail=str(path))
    allowed = [Path(root).resolve(strict=False) for root in allowed_roots]
    if not any(candidate == root or root in candidate.parents for root in allowed):
        raise ContractError("FORBIDDEN_PATH_BEFORE_OPEN", detail=str(path))
    return candidate

