from .constants import SYNTHETIC_PREFIX


def synthetic_identity(fixture_id: str, kind: str, index: int = 1) -> str:
    return f"{SYNTHETIC_PREFIX}{fixture_id}/{kind}/{index:03d}"


def is_synthetic_identity(value: str) -> bool:
    return value.startswith(SYNTHETIC_PREFIX)
