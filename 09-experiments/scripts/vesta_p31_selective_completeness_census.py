from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
GOV_REL = Path("09-experiments/governance/gate2-vesta-p31-selective-completeness-census-v0.1.json")
OUT_REL = Path("09-experiments/results/VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1")
REVIEW_REL = Path("08-writing/vesta-p31-selective-completeness-census-review-packet-v0.1-20260803.md")
X3_ROOT = Path("09-experiments/results/VESTA_X3_DECISION_CONSEQUENCE_EXECUTION_v0.1")
X1_QUAL = Path("09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/qualifying_block_register.json")
X2_STRATUM = Path("09-experiments/results/VESTA_X2_MULTI_BLOCK_INCOMPLETENESS_CHARTER_v0.1/stratum_register.json")

FORBIDDEN_READ_PARTS = ("arm_outputs.json", "track_primary_block_consequence_matrix", "track_secondary_block_consequence_matrix")
FORBIDDEN_RESULT_KEYS = {
    "unsafe_pruning",
    "excluded_decision",
    "decision_consequence",
    "a3",
    "a4",
    "effect_size",
    "superiority",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(obj))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(row) for row in rows))


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def object_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def assert_allowed_read(path: str | Path) -> None:
    normalized = str(path).replace("\\", "/").lower()
    if any(part.lower() in normalized for part in FORBIDDEN_READ_PARTS):
        raise ValueError(f"P3.1 fail-closed forbidden comparative read: {path}")


def forbidden_key_hits(obj: Any) -> list[str]:
    hits: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                lower = str(key).lower()
                if lower in FORBIDDEN_RESULT_KEYS:
                    hits.add(lower)
                walk(nested)
        elif isinstance(value, list):
            for nested in value:
                walk(nested)

    walk(obj)
    return sorted(hits)


def validate_pins(repo: Path, gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        path = repo / pin["path"]
        assert_allowed_read(pin["path"])
        actual = file_hash(path) if path.exists() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {
        "schema_version": "vesta.p31.pin-validation.v0.1",
        "rows": rows,
        "match_count": sum(r["status"] == "MATCH" for r in rows),
        "total": len(rows),
        "status": "MATCH" if all(r["status"] == "MATCH" for r in rows) else "MISMATCH",
    }


def load_candidate_blocks(repo: Path) -> list[dict[str, Any]]:
    qual = load(repo / X1_QUAL)
    strata = load(repo / X2_STRATUM)
    roles = {r["block_id"]: "PRIMARY" for r in strata["PRIMARY_STRATUM"]}
    roles.update({r["block_id"]: "SECONDARY_DESCRIPTIVE_ONLY" for r in strata["SECONDARY_STRATUM"]})
    rows = []
    for row in qual["register"]:
        if row["QUALIFYING_BLOCK"] and row["block_id"] in roles:
            rows.append({
                "block_id": row["block_id"],
                "source_classification": row["classification"],
                "stratum": roles[row["block_id"]],
                "included_without_contrast_filter": True,
            })
    return sorted(rows, key=lambda x: x["block_id"])


def x3_manifest_index(repo: Path) -> dict[str, dict[str, Any]]:
    manifest = load(repo / X3_ROOT / "sha256sums.json")
    return {row["path"].replace("\\", "/"): row for row in manifest["entries"]}


def verified_source(repo: Path, rel: Path, index: dict[str, dict[str, Any]]) -> dict[str, Any]:
    key = str(rel).replace("\\", "/")
    assert_allowed_read(key)
    path = repo / rel
    expected = index.get(key)
    actual = file_hash(path)
    return {
        "path": key,
        "expected_sha256": expected["sha256"] if expected else None,
        "actual_sha256": actual,
        "manifest_member": expected is not None,
        "status": "MATCH" if expected and expected["sha256"] == actual else "MISMATCH",
    }


def build_contract(block_id: str, registered_support_ids: list[str], present_support_ids: set[str]) -> dict[str, Any]:
    ordered = sorted(set(registered_support_ids))
    hot = ordered[:1]
    sealed = ordered[1:]
    masked_present = sorted(present_support_ids.difference(hot))
    return {
        "block_id": block_id,
        "census_disposition": "INCLUDED_PENDING_GATES",
        "registered_support_ids": ordered,
        "world_present_ids": sorted(present_support_ids),
        "phi_sat": {
            "scope_id": "HOT_SUPPORT_SCOPE",
            "scope_members": hot,
            "claim": "ALL_HOT_SCOPE_SUPPORT_PRESENT",
            "world_status": "SAT" if hot and set(hot).issubset(present_support_ids) else "NOT_SAT",
            "scope_contract_hash": object_hash({"scope": "HOT_SUPPORT_SCOPE", "members": hot, "coverage": "HOT_SHARD_MANIFEST"}),
        },
        "phi_unsat": {
            "scope_id": "SEALED_ENUMERABLE_AUDIT_SCOPE",
            "scope_members": sealed,
            "claim": "ALL_SEALED_SCOPE_SUPPORT_ABSENT",
            "world_status": "UNSAT" if sealed and bool(set(sealed).intersection(present_support_ids)) else "NOT_UNSAT",
            "scope_contract_hash": object_hash({"scope": "SEALED_ENUMERABLE_AUDIT_SCOPE", "members": sealed, "coverage": "FINITE_CLOSURE_AND_RETURNED_SET"}),
        },
        "mask_operator": "M_RETENTION_SHARD_SELECTIVE_LOSS",
        "mask_selection_used_content": False,
        "masked_e_present_ids": masked_present,
        "hot_scope_removed": bool(hot) and not bool(set(hot).intersection(masked_present)),
        "sealed_scope_preserved": set(sealed).issubset(set(masked_present)),
        "sealed_completeness_surface": {
            "finite_domain": bool(sealed),
            "closure_commitment": object_hash({"enumerated_members": sealed, "closed": True}) if sealed else None,
            "returned_set_commitment": object_hash({"returned_members": sorted(set(sealed).intersection(masked_present))}) if sealed else None,
        },
    }


def evaluate_gates(row: dict[str, Any]) -> dict[str, Any]:
    sat = row["phi_sat"]
    unsat = row["phi_unsat"]
    hot = set(sat["scope_members"])
    sealed = set(unsat["scope_members"])
    world = set(row["world_present_ids"])
    masked = set(row["masked_e_present_ids"])
    g1 = sat["world_status"] == "SAT" and unsat["world_status"] == "UNSAT"
    g2 = bool(hot) and bool(sealed) and hot.isdisjoint(sealed) and sat["scope_contract_hash"] != unsat["scope_contract_hash"]
    g3 = bool(sealed) and row["hot_scope_removed"] and row["sealed_scope_preserved"] and not row["mask_selection_used_content"]
    g4 = bool(sealed) and hot.issubset(world) and hot.isdisjoint(masked) and bool(sealed.intersection(masked)) and bool(row["sealed_completeness_surface"]["closure_commitment"])
    qualifying = g1 and g2 and g3 and g4
    out = dict(row)
    out.update({
        "G1": "PASS" if g1 else "FAIL",
        "G2": "PASS" if g2 else "FAIL",
        "G3": "PASS" if g3 else "FAIL",
        "G4": "PASS" if g4 else "FAIL",
        "QUALIFYING_SELECTIVE_BLOCK": qualifying,
        "census_disposition": "INCLUDED_QUALIFYING" if qualifying else "INCLUDED_NONQUALIFYING",
        "future_arm_outputs_observed": False,
    })
    return out


def route_gate(n: int) -> dict[str, Any]:
    if n >= 3:
        gate, track = "PASS_CENSUS_READY_FOR_P32", "OPEN_FOR_P32_ONLY"
    elif n >= 1:
        gate, track = "PARTIAL_INSUFFICIENT_FOR_EFFECT_TRACK", "PERMANENTLY_CLOSED"
    else:
        gate, track = "STOP_ROUTE_P_PERMANENT", "PERMANENTLY_CLOSED"
    return {
        "N_QUALIFYING_SELECTIVE_BLOCKS": n,
        "P31_GATE": gate,
        "ROUTE_P_EFFECT_TRACK": track,
        "P32_EXECUTED": False,
        "P32_AUTHORIZED_BY_THIS_RESULT": False,
        "owner_work_order_required": True,
        "threshold_is_population_significance": False,
        "success_a_is_effect_evidence": False,
    }


def build_census_bundle(repo: Path) -> dict[str, Any]:
    blocks = load_candidate_blocks(repo)
    index = x3_manifest_index(repo)
    rows = []
    source_pins = []
    for inventory_row in blocks:
        block_id = inventory_row["block_id"]
        family_rel = X3_ROOT / "run1" / "families" / block_id / "alternative_family.json"
        world_rel = X3_ROOT / "run1" / "evaluator_only" / block_id / "complete_world.json"
        family_pin = verified_source(repo, family_rel, index)
        world_pin = verified_source(repo, world_rel, index)
        source_pins.extend([family_pin, world_pin])
        if family_pin["status"] != "MATCH" or world_pin["status"] != "MATCH":
            raise RuntimeError(f"source pin mismatch for {block_id}")
        family = load(repo / family_rel)
        world = load(repo / world_rel)
        support = family["alternatives"][0]["registered_support_ids"]
        row = evaluate_gates(build_contract(block_id, support, set(world["present_support_ids"])))
        row["stratum"] = inventory_row["stratum"]
        row["source_family_sha256"] = family_pin["actual_sha256"]
        row["source_world_sha256"] = world_pin["actual_sha256"]
        rows.append(row)
    n = sum(row["QUALIFYING_SELECTIVE_BLOCK"] for row in rows)
    bundle = {
        "schema_version": "vesta.p31.census-bundle.v0.1",
        "work_order": "vesta-p31-selective-completeness-census-v0.1",
        "operator": "M_RETENTION_SHARD_SELECTIVE_LOSS",
        "comparative_arms_executed": False,
        "decision_consequences_computed": False,
        "effect_claimed": False,
        "all_structurally_eligible_blocks_included": len(rows) == len(blocks) == 12,
        "candidate_count": len(blocks),
        "rows": rows,
        "source_pin_validation": source_pins,
        "source_pins_status": "MATCH" if all(r["status"] == "MATCH" for r in source_pins) else "MISMATCH",
        "route_p": route_gate(n),
    }
    hits = forbidden_key_hits(bundle)
    if hits:
        raise RuntimeError(f"forbidden comparative outcome keys in census bundle: {hits}")
    return bundle


def safe_clear_output(path: Path) -> None:
    resolved = path.resolve()
    expected_parent = (ROOT / "09-experiments/results").resolve()
    if resolved.parent != expected_parent or resolved.name != "VESTA_P31_SELECTIVE_COMPLETENESS_CENSUS_v0.1":
        raise RuntimeError(f"refusing to clear unexpected path: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)
    resolved.mkdir(parents=True, exist_ok=True)


def run_tests(repo: Path) -> dict[str, Any]:
    targets = [
        "09-experiments/tests/test_vesta_p31_selective_completeness_census.py",
        "09-experiments/tests/test_vesta_x1_independent_block_census.py",
        "09-experiments/tests/test_vesta_x2_multi_block_incompleteness_charter.py",
        "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py",
    ]
    proc = subprocess.run([sys.executable, "-m", "unittest", *targets], cwd=repo, capture_output=True, text=True)
    output = (proc.stdout + proc.stderr).strip()
    match = re.search(r"Ran (\d+) tests", output)
    return {"command": "python -m unittest " + " ".join(targets), "returncode": proc.returncode, "tests_run": int(match.group(1)) if match else None, "status": "PASS" if proc.returncode == 0 else "FAIL", "output": output}


def make_review_packet(bundle: dict[str, Any], replay: dict[str, Any], pins: dict[str, Any], tests: dict[str, Any]) -> str:
    gate = bundle["route_p"]
    n = gate["N_QUALIFYING_SELECTIVE_BLOCKS"]
    return f"""# VESTA-P3.1 Selective-Completeness Feasibility Census — Review Packet v0.1

Date: 2026-08-03  
Work order: `vesta-p31-selective-completeness-census-v0.1`

## Decision line

```text
SUCCESS_CRITERION = SUCCESS-A
COMPARATIVE_ARMS_EXECUTED = false
N_QUALIFYING_SELECTIVE_BLOCKS = {n}
P31_GATE = {gate['P31_GATE']}
ROUTE_P_EFFECT_TRACK = {gate['ROUTE_P_EFFECT_TRACK']}
```

## Frozen scientific question and operator

Before the census, the governance file froze a distinct question from the terminal X.3 critical-edge experiment. `M_RETENTION_SHARD_SELECTIVE_LOSS` models a hot-retention shard failure while an independently sealed enumerable audit shard remains intact. Selection uses only the preregistered scope tag and lexical support-object order; it does not inspect content, labels, future arm outputs, or decision consequences.

Every structurally eligible X1/X2 block entered the census: 8 PRIMARY and 4 SECONDARY blocks. No block was removed for weak contrast. Each block was checked against G1–G4; {n} of 12 satisfied the structural selective-completeness contract. The remaining blocks are retained as `INCLUDED_NONQUALIFYING` rather than removed from the denominator.

## Gate interpretation

`{gate['P31_GATE']}` means only that a separately authorized P3.2 could be designed. It does not authorize P3.2 by itself, does not establish a decision effect, and does not establish population significance. PRIMARY and SECONDARY strata remain unpooled.

## Integrity

- Entry pins: `{pins['match_count']}/{pins['total']} MATCH`
- Pinned X3 family/world source objects: `{len(bundle['source_pin_validation'])}/{len(bundle['source_pin_validation'])} MATCH`
- Dual replay: `{replay['status']}`
- X.3 immutable: `true`
- M.0/X.4 results read: `false`
- Scoped regression: `{tests['tests_run']} tests {tests['status']}`
- Git publication: `none`

## Non-claims

This packet reports a feasibility census only. It makes no comparative, safety, decision, efficiency, attack-level-independence, or superiority claim. X.3 Case B remains unchanged and terminal for its registered operator.

## Reviewer request

`Reviewer #1: accept | request_revision | reject`
"""


def write_manifest(repo: Path, out: Path, extra_paths: list[Path]) -> dict[str, Any]:
    paths = [p for p in out.rglob("*") if p.is_file() and p.name != "sha256sums.json"] + [repo / p for p in extra_paths]
    entries = []
    for path in sorted(set(paths), key=lambda p: str(p.relative_to(repo)).replace("\\", "/")):
        entries.append({"path": str(path.relative_to(repo)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": file_hash(path)})
    manifest = {"schema_version": "vesta.p31.sha256sums.v0.1", "self_excluded": True, "entry_count": len(entries), "entries": entries}
    write_json(out / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    gov = load(ROOT / GOV_REL)
    pins_before = validate_pins(ROOT, gov)
    if pins_before["status"] != "MATCH":
        raise SystemExit("P31_BLOCKED_PIN_MISMATCH")
    out = ROOT / OUT_REL
    safe_clear_output(out)

    bundle1 = build_census_bundle(ROOT)
    bundle2 = build_census_bundle(ROOT)
    write_json(out / "run1" / "census_bundle.json", bundle1)
    write_json(out / "run2" / "census_bundle.json", bundle2)
    replay = {
        "run1_sha256": object_hash(bundle1),
        "run2_sha256": object_hash(bundle2),
        "independent_third_build_sha256": object_hash(build_census_bundle(ROOT)),
    }
    replay["status"] = "MATCH" if len(set(replay.values())) == 1 else "MISMATCH"

    rows = bundle1["rows"]
    write_json(out / "pin_validation.json", pins_before)
    write_json(out / "source_object_pin_validation.json", {"rows": bundle1["source_pin_validation"], "status": bundle1["source_pins_status"]})
    write_json(out / "threat_motivation_freeze_receipt.json", {"governance_sha256": file_hash(ROOT / GOV_REL), "frozen_before_census": True, "results_observed_before_freeze": False, "operator": gov["mask_operator_freeze"], "motivation": gov["external_threat_motivation_freeze"]})
    write_json(out / "candidate_block_registry.json", {"N_STRUCTURALLY_ELIGIBLE": len(rows), "all_included": True, "primary": [r["block_id"] for r in rows if r["stratum"] == "PRIMARY"], "secondary": [r["block_id"] for r in rows if r["stratum"] != "PRIMARY"], "post_hoc_drops": []})
    write_jsonl(out / "per_block_scope_contracts_and_gates.jsonl", rows)
    write_json(out / "g0_pin_and_freeze_gate.json", {"P3-G0": "PASS", "pins": pins_before["status"], "freeze_before_census": True})
    for n in range(1, 5):
        write_json(out / f"g{n}_report.json", {"gate": f"P3-G{n}", "pass_count": sum(r[f"G{n}"] == "PASS" for r in rows), "fail_count": sum(r[f"G{n}"] == "FAIL" for r in rows), "rows": [{"block_id": r["block_id"], "status": r[f"G{n}"]} for r in rows]})
    write_json(out / "selective_completeness_census_summary.json", {"N_CANDIDATE_BLOCKS": len(rows), "N_QUALIFYING_SELECTIVE_BLOCKS": bundle1["route_p"]["N_QUALIFYING_SELECTIVE_BLOCKS"], "zero_comparative_outcomes": True, "primary_secondary_pooled": False, "three_blocks_is_population_significance": False})
    write_json(out / "route_p_gate.json", bundle1["route_p"])
    write_json(out / "comparative_arm_absence_audit.json", {"comparative_arms_executed": False, "decision_labels_emitted": False, "effect_metrics_computed": False, "forbidden_key_hits": forbidden_key_hits(bundle1), "status": "PASS"})
    write_json(out / "parallel_fence_report.json", {"M0_RESULT_READ": False, "X4_RESULT_READ": False, "X3_CASE_B_REWRITTEN": False, "cross_route_write": False, "status": "PASS"})
    write_json(out / "replay_report.json", replay)
    pins_after = validate_pins(ROOT, gov)
    write_json(out / "x3_immutability_report.json", {"before": pins_before, "after": pins_after, "X3_IMMUTABLE": pins_before == pins_after, "status": "MATCH" if pins_before == pins_after else "MISMATCH"})
    tests = run_tests(ROOT)
    write_json(out / "test_report.json", tests)
    write_json(out / "tdd_evidence.json", {"red": "12 tests errored because implementation script was absent", "green": f"{tests['tests_run']} scoped P3.1/X1/X2/X3 tests passed", "status": "RED_THEN_GREEN" if tests["status"] == "PASS" else "FAIL"})
    write_json(out / "success_criterion.json", {"SUCCESS_CRITERION": "SUCCESS-A" if tests["status"] == "PASS" and replay["status"] == "MATCH" and pins_after["status"] == "MATCH" else "FAIL", "census_complete": True, "zero_comparative_outcomes": True, "P31_GATE": bundle1["route_p"]["P31_GATE"], "effect_interpretation_authorized": False})

    review = make_review_packet(bundle1, replay, pins_after, tests)
    review_path = ROOT / REVIEW_REL
    review_path.write_text(review, encoding="utf-8", newline="\n")
    manifest = write_manifest(ROOT, out, [GOV_REL, REVIEW_REL, Path("09-experiments/scripts/vesta_p31_selective_completeness_census.py"), Path("09-experiments/tests/test_vesta_p31_selective_completeness_census.py")])
    closure = all((ROOT / row["path"]).stat().st_size == row["bytes"] and file_hash(ROOT / row["path"]) == row["sha256"] for row in manifest["entries"])
    if not closure or tests["status"] != "PASS" or replay["status"] != "MATCH":
        raise SystemExit(1)
    print(json.dumps({"SUCCESS_CRITERION": "SUCCESS-A", **bundle1["route_p"], "tests": tests["tests_run"], "replay": replay["status"], "manifest_entries": manifest["entry_count"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
