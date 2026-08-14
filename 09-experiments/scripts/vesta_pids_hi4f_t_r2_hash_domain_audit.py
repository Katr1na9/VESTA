from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest_file(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def main() -> int:
    track_f = json.loads((RESULT / "fixtures/J01_complete_single/track_f_execution.json").read_text(encoding="utf-8"))
    batch = track_f["ht2_batch_input"]
    canonical = json.dumps(batch, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    c1_hash = digest_bytes(canonical)
    r2_hash = digest_bytes(canonical + b"\n")
    seal = json.loads((RESULT / "fixtures/J01_complete_single/original_f6_seal.json").read_text(encoding="utf-8"))
    c1 = json.loads((RESULT / "fixtures/J01_complete_single/c1_execution.json").read_text(encoding="utf-8"))
    passed = r2_hash == seal["sha256"] and c1_hash == c1["source_f6_batch_sha256"]
    report = {
        "status": "PASS_CANONICAL_DELIMITER_DOMAIN_EXPLAINED" if passed else "MISMATCH",
        "same_semantic_object": True,
        "canonical_payload_bytes_without_delimiter": len(canonical),
        "c1_hash_domain": "SHA256(CANONICAL_JSON_WITHOUT_TRAILING_NEWLINE)",
        "c1_source_f6_batch_sha256": c1_hash,
        "r2_hash_domain": "SHA256(CANONICAL_JSON_PLUS_LF)",
        "r2_original_f6_batch_sha256": r2_hash,
        "source_mutation": False,
        "fuzzy_identity_resolution": False,
    }
    report_path = RESULT / "f6_hash_domain_distinction_report.json"
    report_path.write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")

    inventory_path = RESULT / "sha256sums.json"
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    paths = {ROOT / row["path"] for row in inventory["rows"]}
    paths.update({report_path, Path(__file__).resolve()})
    paths = {path.resolve() for path in paths if path.is_file() and path.resolve() != inventory_path.resolve()}
    rows = [
        {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest_file(path)}
        for path in sorted(paths)
    ]
    inventory_path.write_text(json.dumps({"status": "COMPLETE", "entries": len(rows), "rows": rows}, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
