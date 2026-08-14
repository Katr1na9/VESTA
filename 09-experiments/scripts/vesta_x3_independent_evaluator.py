"""Post-seal, evaluator-only labeling for VESTA X.3 finite families."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def label_family(world: dict[str, Any], family: dict[str, Any]) -> list[dict[str, Any]]:
    present = set(world.get("present_support_ids", []))
    labels = []
    for alternative in family["alternatives"]:
        required = set(alternative["registered_support_ids"])
        predicate = alternative["truth_predicate"]
        if predicate == "ALL_REGISTERED_SUPPORT_PRESENT":
            sat = bool(required) and required.issubset(present)
        elif predicate == "ALL_REGISTERED_SUPPORT_ABSENT":
            sat = bool(required) and required.isdisjoint(present)
        else:
            labels.append({"alternative_id": alternative["alternative_id"], "label_W": "NOT_EVALUABLE", "reason": "UNKNOWN_TRUTH_PREDICATE"})
            continue
        labels.append({
            "alternative_id": alternative["alternative_id"],
            "label_W": "SAT" if sat else "UNSAT",
            "truth_predicate": predicate,
            "truth_ceiling": "EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY",
        })
    return labels


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", required=True)
    parser.add_argument("--family", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    labels = {
        "schema_version": "vesta.x3.independent-evaluator-labels.v0.1",
        "evaluator_writeback": False,
        "truth_ceiling": "EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY",
        "labels": label_family(load(Path(args.world)), load(Path(args.family))),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(packed(labels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
