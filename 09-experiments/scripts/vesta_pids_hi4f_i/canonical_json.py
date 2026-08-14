from __future__ import annotations

import hashlib
import json
import math
import unicodedata
from typing import Any

from .error_codes import ContractError


def _normalize(value: Any) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ContractError("NONFINITE_NUMBER_FORBIDDEN")
        return value
    if isinstance(value, dict):
        return {unicodedata.normalize("NFC", str(k)): _normalize(v) for k, v in sorted(value.items(), key=lambda item: str(item[0]))}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    if isinstance(value, set):
        raise ContractError("UNORDERED_SET_FORBIDDEN")
    return value


def canonical_text(value: Any) -> str:
    return json.dumps(_normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def canonical_bytes(value: Any) -> bytes:
    return canonical_text(value).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def load_json_strict(text: str) -> Any:
    def reject_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ContractError("DUPLICATE_JSON_KEY_FORBIDDEN", f"$.{key}")
            out[key] = value
        return out

    return json.loads(text, object_pairs_hook=reject_duplicates, parse_constant=lambda token: (_ for _ in ()).throw(ContractError("NONFINITE_NUMBER_FORBIDDEN", detail=token)))

