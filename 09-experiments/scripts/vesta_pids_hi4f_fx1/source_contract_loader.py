import json
from pathlib import Path

from .canonical_json import file_sha256
from .path_fence import assert_allowed_read


def load_source_contract(path: Path, historical_root: Path) -> dict:
    assert_allowed_read(path, historical_root)
    value = json.loads(path.read_text(encoding="utf-8"))
    return {"contract": value, "sha256": file_sha256(path), "path": path.as_posix()}
