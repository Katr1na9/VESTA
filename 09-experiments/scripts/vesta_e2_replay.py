"""Recompute E.2 adjudication and validate sealed analyzer hashes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import vesta_e2_claim_adjudicator as adjudicator


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "09-experiments/results/VESTA_E2_COMPARATIVE_EXECUTION_v0.1"


def packed(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    seal = json.loads((OUT / "analyzer_seal.json").read_text(encoding="utf-8"))
    analyzer_match = all(file_hash(REPO / row["path"]) == row["sha256"] for row in seal["sealed_files"])
    rq, claims = adjudicator.adjudicate()
    adjudication_match = packed(rq) == (OUT / "rq_status.json").read_bytes() and packed(claims) == (OUT / "claim_adjudication.json").read_bytes()
    pre = json.loads((OUT / "analyzer_replay_pre_g4.json").read_text(encoding="utf-8"))
    report = {"schema_version": "vesta.e2.replay-report.v0.1", "analyzer_outputs": "MATCH" if analyzer_match and pre["status"] == "MATCH" else "MISMATCH", "adjudication_recompute": "MATCH" if adjudication_match else "MISMATCH", "pre_g4_semantic_replay": pre["status"], "sealed_file_count": len(seal["sealed_files"]), "status": "MATCH" if analyzer_match and pre["status"] == "MATCH" and adjudication_match else "MISMATCH"}
    (OUT / "replay_report.json").write_bytes(packed(report))
    print(report["status"])
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
