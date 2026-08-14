from __future__ import annotations

from pathlib import Path

from .canonical_json import load_json_strict
from .error_codes import ContractError


def load_contract(path: str | Path, *, expected_sha256: str | None = None) -> dict:
    import hashlib

    raw = Path(path).read_bytes()
    if expected_sha256 and hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ContractError("CHARTER_HASH_MISMATCH", detail=str(path))
    value = load_json_strict(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ContractError("INVALID_CONTRACT_OBJECT", detail=str(path))
    return value

