from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(obj))


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--cards", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    repo = Path(args.repo)
    issued = {row["candidate_id"]: row for row in load_jsonl(Path(args.cards))}

    rebuilt: dict[str, list[str]] = {}
    units_path = repo / "09-experiments/results/S5B9_NARROW_ALT_EXCLUSION_v0.1/unit_registry.json"
    for unit in sorted(load(units_path)["units"], key=lambda row: row["unit_id"]):
        d = unit["definition"]
        rebuilt[f"R11-Q-{unit['unit_id']}"] = sorted(set([d["target_q1"], *d["alternative_family"]]))

    p31_sum = load(repo / "09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1/sha256sums.json")
    registry_rel = "09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1/candidate_block_registry.json"
    registry_pin = next(row for row in p31_sum["entries"] if row["path"].replace("\\", "/") == registry_rel)
    registry_path = repo / registry_rel
    registry_closed = file_hash(registry_path) == registry_pin["sha256"]
    for block_id in sorted(load(registry_path)["primary"]):
        config_path = repo / "09-experiments/real_cases" / block_id / "case_config.json"
        if not config_path.exists():
            continue
        config = load(config_path)
        nodes = sorted({node["node_id"] for node in config.get("cti_nodes", []) if node.get("critical") is True})
        rebuilt[f"R11-C-{block_id}"] = ["NO_REGISTERED_MEDIATOR", *nodes]

    rows = []
    for candidate_id in sorted(set(issued) | set(rebuilt)):
        issued_q = issued.get(candidate_id, {}).get("Q")
        rebuilt_q = rebuilt.get(candidate_id)
        rows.append({
            "candidate_id": candidate_id,
            "issued_Q": issued_q,
            "rebuilt_Q": rebuilt_q,
            "status": "MATCH" if issued_q == rebuilt_q else "MISMATCH",
        })
    report = {
        "schema_version": "vesta.r11.independent-evaluator.v0.1",
        "issuer_module_imported": False,
        "ground_truth_read": False,
        "result_outcomes_read": False,
        "registry_closed_by_p31_manifest": registry_closed,
        "issued_count": len(issued),
        "rebuilt_count": len(rebuilt),
        "rows": rows,
        "status": "MATCH" if registry_closed and len(issued) == len(rebuilt) and all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
    }
    write_json(Path(args.output), report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
