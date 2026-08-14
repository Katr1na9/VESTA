from pathlib import Path

FORBIDDEN_PARTS = frozenset({"evaluator_only", "ground_truth", "cadets_e3", "u5"})


def assert_allowed_read(path: Path, historical_root: Path) -> None:
    resolved = path.resolve()
    if any(part.lower() in FORBIDDEN_PARTS for part in resolved.parts):
        raise PermissionError(f"forbidden source: {path}")
    if historical_root.resolve() not in (resolved, *resolved.parents):
        raise PermissionError(f"outside frozen fixture root: {path}")


def assert_not_historical_write(path: Path, historical_root: Path) -> None:
    resolved = path.resolve()
    if historical_root.resolve() in (resolved, *resolved.parents):
        raise PermissionError(f"historical fixture write forbidden: {path}")
