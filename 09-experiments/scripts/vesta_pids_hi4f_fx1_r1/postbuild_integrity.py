from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1"
BUNDLE = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1"
REVIEW = ROOT / "08-writing/vesta-pids-hi4f-fx1-r1-j02-j20-synthetic-fixture-materialization-retry-review-packet-v0.1-20260807.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-fx1-r1-j02-j20-synthetic-fixture-materialization-retry-v0.1.json"
WRAPPER = ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_r1_materialize_fixtures.py"
IMPL = ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_r1_materialize_fixtures_impl.py"
VERIFIER = ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_r1_independent_verifier.py"


def cbytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def csha(value) -> str:
    return hashlib.sha256(cbytes(value)).hexdigest()


def fsha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, value) -> None:
    path.write_bytes(cbytes(value))


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def snapshot(root: Path) -> list[dict]:
    return [{"path": rel(p), "bytes": p.stat().st_size, "sha256": fsha(p)} for p in sorted(root.rglob("*")) if p.is_file()]


def repair_j19_lineage() -> str:
    for base in (RESULT / "run_a", RESULT / "run_b", BUNDLE):
        folder = base / "J19_permuted_order"
        a_sha = fsha(folder / "fixture_input_a.json")
        b_sha = fsha(folder / "fixture_input_b.json")
        combined = csha({"fixture_input_a_sha256": a_sha, "fixture_input_b_sha256": b_sha})
        lineage = json.loads((folder / "lineage.json").read_text(encoding="utf-8"))
        lineage["fixture_input_sha256"] = combined
        lineage["fixture_input_sha256_a"] = a_sha
        lineage["fixture_input_sha256_b"] = b_sha
        lineage["fixture_input_cardinality"] = 2
        lineage["LINEAGE_COMPLETE"] = True
        write(folder / "lineage.json", lineage)
    report = json.loads((RESULT / "fx1_r1_source_authority_recipe_input_lineage.json").read_text(encoding="utf-8"))
    corrected = json.loads((BUNDLE / "J19_permuted_order/lineage.json").read_text(encoding="utf-8"))
    report["rows"] = [corrected if row["fixture_id"] == "J19_permuted_order" else row for row in report["rows"]]
    report["LINEAGE_COMPLETE"] = all(row.get("LINEAGE_COMPLETE") for row in report["rows"])
    write(RESULT / "fx1_r1_source_authority_recipe_input_lineage.json", report)
    return corrected["fixture_input_sha256"]


def refresh_bundle_digest() -> str:
    manifest_path = RESULT / "r2_executable_fixture_bundle_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["bundle_files"] = snapshot(BUNDLE)
    core = dict(manifest)
    core.pop("FIXTURE_BUNDLE_MANIFEST_SHA256", None)
    core.pop("status", None)
    digest = csha(core)
    manifest["FIXTURE_BUNDLE_MANIFEST_SHA256"] = digest
    manifest["status"] = "FROZEN"
    write(manifest_path, manifest)
    gate_path = RESULT / "vesta_pids_hi4f_fx1_r1_gate_decision.json"
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    old = gate["FIXTURE_BUNDLE_MANIFEST_SHA256"]
    gate["FIXTURE_BUNDLE_MANIFEST_SHA256"] = digest
    write(gate_path, gate)
    review = REVIEW.read_text(encoding="utf-8")
    review = review.replace(old, digest)
    REVIEW.write_text(review, encoding="utf-8", newline="\n")
    return digest


def rebuild_inventory() -> tuple[int, str]:
    files = []
    for base in (RESULT, BUNDLE, ROOT / "09-experiments/scripts/vesta_pids_hi4f_fx1_r1"):
        files.extend(p for p in base.rglob("*") if p.is_file() and p.name != "sha256sums.json" and "__pycache__" not in p.parts)
    files.extend([GOV, REVIEW, WRAPPER, IMPL, VERIFIER])
    files.extend((ROOT / "09-experiments/tests").glob("*vesta_pids_hi4f_fx1_r1*.py"))
    unique = sorted({p for p in files if p.exists()}, key=rel)
    rows = [{"path": rel(p), "bytes": p.stat().st_size, "sha256": fsha(p)} for p in unique]
    inventory = {"entry_count": len(rows), "rows": rows, "status": "COMPLETE", "self_excluded": True}
    write(RESULT / "sha256sums.json", inventory)
    return len(rows), fsha(RESULT / "sha256sums.json")


def main() -> None:
    combined = repair_j19_lineage()
    bundle_digest = refresh_bundle_digest()
    count, inventory_sha = rebuild_inventory()
    print(json.dumps({"j19_combined_input_sha256": combined, "bundle_manifest_sha256": bundle_digest, "inventory_entries": count, "inventory_sha256": inventory_sha}, sort_keys=True))


if __name__ == "__main__":
    main()
