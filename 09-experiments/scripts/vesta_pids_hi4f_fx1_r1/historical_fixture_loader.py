from __future__ import annotations

import json
from pathlib import Path


def load_contracts(historical_root: str | Path) -> list[dict]:
    root = Path(historical_root)
    rows = []
    for path in sorted(root.glob("J*/fixture_contract.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    if len(rows) != 19:
        raise ValueError(f"expected 19 contracts, got {len(rows)}")
    return rows

