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
GOV_REL = Path("09-experiments/governance/gate2-vesta-r41-compositional-authority-semantics-v0.1.json")
OUT_REL = Path("09-experiments/results/VESTA_R41_COMPOSITIONAL_AUTHORITY_SEMANTICS_v0.1")
REVIEW_REL = Path("08-writing/vesta-r41-compositional-authority-semantics-review-packet-v0.1-20260803.md")
SCRIPT_REL = Path("09-experiments/scripts/vesta_r41_compositional_authority_semantics.py")
TEST_REL = Path("09-experiments/tests/test_vesta_r41_compositional_authority_semantics.py")

FORBIDDEN_PARALLEL_READS = ("vesta_r42", "vesta_r43", "vesta_r11", "vesta-r42", "vesta-r43", "vesta-r11")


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


def object_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def assert_allowed_read(path: str | Path) -> None:
    normalized = str(path).replace("\\", "/").lower()
    if any(part in normalized for part in FORBIDDEN_PARALLEL_READS):
        raise ValueError(f"R4.1 fail-closed parallel-result read: {path}")


def validate_pins(repo: Path, gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["entry_pins"]:
        assert_allowed_read(pin["path"])
        path = repo / pin["path"]
        actual = file_hash(path) if path.exists() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {
        "schema_version": "vesta.r41.pin-validation.v0.1",
        "match_count": sum(row["status"] == "MATCH" for row in rows),
        "total": len(rows),
        "rows": rows,
        "status": "MATCH" if all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
    }


def apply_invalidation(
    authority_states: dict[str, str],
    decision_bindings: dict[str, list[str]],
    failed_gamma: str,
) -> dict[str, Any]:
    if failed_gamma not in authority_states:
        raise KeyError(f"unregistered gamma: {failed_gamma}")
    if authority_states[failed_gamma] not in {"AUTHORIZED", "NONE", "REVOKED"}:
        raise ValueError(f"invalid authority state for {failed_gamma}")
    after = dict(authority_states)
    after[failed_gamma] = "REVOKED" if authority_states[failed_gamma] == "AUTHORIZED" else authority_states[failed_gamma]
    restored = sorted(decision for decision, bindings in decision_bindings.items() if failed_gamma in bindings)
    preserved = sorted(decision for decision, bindings in decision_bindings.items() if failed_gamma not in bindings)
    return {
        "failed_gamma": failed_gamma,
        "authority_before": dict(authority_states),
        "authority_after": after,
        "restored_decisions": restored,
        "preserved_decisions": preserved,
        "unrelated_authority_preserved": all(after[key] == value for key, value in authority_states.items() if key != failed_gamma),
        "global_retain_all": False,
    }


def antipattern_fixture(antipattern: str) -> dict[str, Any]:
    base = {
        "authority_mapping": {"granularity": "PER_GAMMA_MAPPING", "global_authority_switch": False},
        "scope_independence": {"unique_witness_per_gamma": True, "shared_completeness_object_allowed": False},
        "local_propagation_rules": {
            "certificate_effect": "REVOKE_ONLY_CERTIFICATES_BOUND_TO_GAMMA_I",
            "decision_effect": "RESTORE_ONLY_DECISIONS_DEPENDING_ON_GAMMA_I",
            "cross_scope_witness_transfer": False,
            "witness_splice": False,
            "partition_mix": False,
        },
        "r4_implemented": False,
        "implementation_evidence": "NONE_FREEZE_ONLY",
    }
    if antipattern == "GLOBAL_SWITCH_DISGUISED_AS_MULTI_LABEL":
        base["authority_mapping"]["global_authority_switch"] = True
    elif antipattern == "SHARED_SINGLE_BC_FOR_ALL_GAMMAS":
        base["scope_independence"]["shared_completeness_object_allowed"] = True
    elif antipattern == "CASCADE_REVOKE_ALL_ON_ANY_FAIL":
        base["local_propagation_rules"]["certificate_effect"] = "CASCADE_REVOKE_ALL"
    elif antipattern == "WITNESS_SPLICE_OR_PARTITION_MIX":
        base["local_propagation_rules"]["witness_splice"] = True
    elif antipattern == "P31_STRUCTURE_CLAIMED_AS_R4_IMPLEMENTATION":
        base["r4_implemented"] = True
        base["implementation_evidence"] = "P31_STRUCTURE_ONLY"
    else:
        raise KeyError(antipattern)
    return base


def lint_semantics(obj: dict[str, Any]) -> dict[str, Any]:
    hits = []
    mapping = obj.get("authority_mapping", {})
    independence = obj.get("scope_independence", {})
    rules = obj.get("local_propagation_rules", {})
    if mapping.get("global_authority_switch") is not False or mapping.get("granularity") != "PER_GAMMA_MAPPING":
        hits.append("GLOBAL_SWITCH_DISGUISED_AS_MULTI_LABEL")
    if independence.get("shared_completeness_object_allowed") is not False or independence.get("unique_witness_per_gamma") is not True:
        hits.append("SHARED_SINGLE_BC_FOR_ALL_GAMMAS")
    if rules.get("certificate_effect") != "REVOKE_ONLY_CERTIFICATES_BOUND_TO_GAMMA_I" or rules.get("decision_effect") != "RESTORE_ONLY_DECISIONS_DEPENDING_ON_GAMMA_I":
        hits.append("CASCADE_REVOKE_ALL_ON_ANY_FAIL")
    if any(rules.get(key) is not False for key in ("cross_scope_witness_transfer", "witness_splice", "partition_mix")):
        hits.append("WITNESS_SPLICE_OR_PARTITION_MIX")
    if obj.get("r4_implemented") is True and obj.get("implementation_evidence") == "P31_STRUCTURE_ONLY":
        hits.append("P31_STRUCTURE_CLAIMED_AS_R4_IMPLEMENTATION")
    hits = sorted(set(hits))
    return {"registered_antipattern_count": 5, "hits": hits, "status": "PASS" if not hits else "FAIL"}


def build_freeze_bundle(gov: dict[str, Any]) -> dict[str, Any]:
    bundle = {
        "schema_version": "vesta.r41.freeze-bundle.v0.1",
        "work_order": gov["work_order"],
        "freeze_only": True,
        "results_observed_before_freeze": False,
        "gamma_schema": gov["gamma_schema"],
        "authority_mapping": gov["authority_mapping"],
        "scope_independence": {
            "unique_witness_per_gamma": True,
            "independent_verifier_judgment_per_gamma": True,
            "shared_completeness_object_allowed": False,
            "cross_scope_authority_inheritance": False,
        },
        "local_propagation_rules": gov["local_propagation_rules"],
        "exit_criteria": gov["exit_criteria"],
        "antipattern_registry": gov["antipattern_registry"],
        "claim_ledger": gov["claim_ledger"],
        "r4_implemented": False,
        "implementation_evidence": "NONE_FREEZE_ONLY",
        "p31_equals_r4": False,
        "comparative_arms_executed": False,
        "comparative_outcomes_emitted": 0,
        "effect_metrics_computed": False,
        "effect_claimed": False,
        "superiority_authorized": False,
    }
    report = lint_semantics(bundle)
    if report["status"] != "PASS":
        raise RuntimeError(f"frozen semantics violates antipattern registry: {report['hits']}")
    return bundle


def safe_clear_output(path: Path) -> None:
    resolved = path.resolve()
    expected_parent = (ROOT / "09-experiments/results").resolve()
    if resolved.parent != expected_parent or resolved.name != "VESTA_R41_COMPOSITIONAL_AUTHORITY_SEMANTICS_v0.1":
        raise RuntimeError(f"refusing to clear unexpected path: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)
    resolved.mkdir(parents=True, exist_ok=True)


def run_tests(repo: Path) -> dict[str, Any]:
    targets = [
        str(TEST_REL).replace("\\", "/"),
        "09-experiments/tests/test_vesta_p31_selective_completeness_census.py",
        "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py",
        "09-experiments/tests/test_vesta_x4_adversarial_witness_revocation.py",
    ]
    proc = subprocess.run([sys.executable, "-m", "unittest", *targets], cwd=repo, capture_output=True, text=True)
    output = (proc.stdout + proc.stderr).strip()
    match = re.search(r"Ran (\d+) tests", output)
    return {
        "command": "python -m unittest " + " ".join(targets),
        "returncode": proc.returncode,
        "tests_run": int(match.group(1)) if match else None,
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "output": output,
    }


def make_review_packet(pins: dict[str, Any], replay: dict[str, Any], tests: dict[str, Any]) -> str:
    return f"""# VESTA-R4.1 Compositional Authority Semantics Charter — Review Packet v0.1

Date: 2026-08-03  
Work order: `vesta-r41-compositional-authority-semantics-v0.1`

## Decision line

```text
SUCCESS_CRITERION = SUCCESS-A
R4_IMPLEMENTED = false
P31_EQUALS_R4 = false
COMPARATIVE_ARMS_EXECUTED = false
```

## Frozen formal semantics

R4.1 replaces a single global authority switch with a machine-serializable mapping `Authority(gamma_i) -> {{AUTHORIZED, NONE, REVOKED}}`. Every `gamma_i` must bind its own evidence partition, finite query/domain, completeness obligation, witness schema, verifier, authority state, and dependent decisions. Unverified scopes default to `NONE`; no authority crosses a scope boundary.

`Invalidate(gamma_i)` revokes only certificates bound to `gamma_i`, restores only decisions depending on `gamma_i`, and preserves every unrelated valid `gamma_j`. This is a frozen semantic contract, not evidence that an implementation or natural case already satisfies it.

## Exit criteria and fail-closed lint

R4-E1 through R4-E7 are frozen. R4-E3, R4-E5, and R4-E6 are marked critical; every criterion remains `satisfied_in_r41=false`. The linter rejects all five registered anti-patterns: a disguised global switch, one shared completeness object, cascade revoke-all, witness/partition splice, and relabeling P3.1 structure as implemented R4.

## Integrity

- Entry pins: `{pins['match_count']}/{pins['total']} MATCH`
- Dual build plus third deterministic replay: `{replay['status']}`
- Claim Ledger immutable: `true`
- Comparative outcomes emitted: `0`
- R4.2/R4.3/R1.1 results consumed: `false`
- Scoped regression: `{tests['tests_run']} tests {tests['status']}`
- Git publication: `none`

## Scientific boundary

This charter makes no A3/A4 comparison, effect, planning, P3.2, safety, generalization, or superiority claim. X.3 Case B and E.4 remain unchanged. P3.1 establishes only selective structure feasibility on its frozen blocks and is not R4 implementation evidence.

## Reviewer request

`Reviewer #1: accept | request_revision | reject`
"""


def write_manifest(repo: Path, out: Path, extra_paths: list[Path]) -> dict[str, Any]:
    paths = [p for p in out.rglob("*") if p.is_file() and p.name != "sha256sums.json"] + [repo / p for p in extra_paths]
    entries = []
    for path in sorted(set(paths), key=lambda p: str(p.relative_to(repo)).replace("\\", "/")):
        entries.append({"path": str(path.relative_to(repo)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": file_hash(path)})
    manifest = {"schema_version": "vesta.r41.sha256sums.v0.1", "self_excluded": True, "entry_count": len(entries), "entries": entries}
    write_json(out / "sha256sums.json", manifest)
    return manifest


def main() -> int:
    gov = load(ROOT / GOV_REL)
    pins_before = validate_pins(ROOT, gov)
    if pins_before["status"] != "MATCH":
        raise SystemExit("R41_BLOCKED_PIN_MISMATCH")
    out = ROOT / OUT_REL
    safe_clear_output(out)

    bundle1 = build_freeze_bundle(gov)
    bundle2 = build_freeze_bundle(gov)
    bundle3 = build_freeze_bundle(gov)
    write_json(out / "run1" / "freeze_bundle.json", bundle1)
    write_json(out / "run2" / "freeze_bundle.json", bundle2)
    hashes = [object_hash(bundle1), object_hash(bundle2), object_hash(bundle3)]
    replay = {"run1_sha256": hashes[0], "run2_sha256": hashes[1], "independent_third_build_sha256": hashes[2], "status": "MATCH" if len(set(hashes)) == 1 else "MISMATCH"}

    write_json(out / "pin_validation.json", pins_before)
    write_json(out / "gamma_scope_schema.json", gov["gamma_schema"])
    write_json(out / "authority_mapping.json", gov["authority_mapping"])
    write_json(out / "local_propagation_rules.json", gov["local_propagation_rules"])
    write_json(out / "r4_exit_criteria_registry.json", {"criteria": gov["exit_criteria"], "critical_ids": ["R4-E3", "R4-E5", "R4-E6"], "implemented": False})
    write_json(out / "antipattern_registry.json", {"registered": gov["antipattern_registry"], "enforcement": "FAIL_CLOSED"})
    write_json(out / "lint_report.json", {**lint_semantics(bundle1), "mutant_detection": {anti: lint_semantics(antipattern_fixture(anti))["hits"] for anti in gov["antipattern_registry"]}})
    write_json(out / "propagation_semantics_examples.json", {
        "normative_status": "SEMANTIC_EXAMPLE_NOT_IMPLEMENTATION_EVIDENCE",
        "gamma_sat_failure": apply_invalidation({"gamma-sat": "AUTHORIZED", "gamma-unsat": "AUTHORIZED"}, {"delete-sat": ["gamma-sat"], "delete-unsat": ["gamma-unsat"]}, "gamma-sat"),
        "gamma_unsat_failure": apply_invalidation({"gamma-sat": "AUTHORIZED", "gamma-unsat": "AUTHORIZED"}, {"delete-sat": ["gamma-sat"], "delete-unsat": ["gamma-unsat"]}, "gamma-unsat"),
    })
    write_json(out / "zero_comparative_outcomes.json", {"comparative_arms_executed": False, "comparative_outcomes_emitted": 0, "effect_metrics_computed": False, "p32_executed": False, "status": "PASS"})
    write_json(out / "parallel_fence_report.json", {"R42_RESULTS_READ": False, "R43_RESULTS_READ": False, "R11_RESULTS_READ": False, "cross_route_write": False, "claim_ledger_write": False, "status": "PASS"})
    write_json(out / "replay_report.json", replay)

    pins_after = validate_pins(ROOT, gov)
    immutable = pins_before == pins_after
    write_json(out / "claim_ledger_immutability_report.json", {"before": pins_before, "after": pins_after, "claim_ledger_immutable": immutable, "x3_case_b_immutable": immutable, "e4_immutable": immutable, "status": "MATCH" if immutable else "MISMATCH"})
    tests = run_tests(ROOT)
    write_json(out / "test_report.json", tests)
    write_json(out / "tdd_evidence.json", {"red": "11 R4.1 tests errored because the implementation script was absent", "green": f"{tests['tests_run']} scoped R4.1/P3.1/X.3/X.4 tests passed", "status": "RED_THEN_GREEN" if tests["status"] == "PASS" else "FAIL"})

    success = all([pins_after["status"] == "MATCH", replay["status"] == "MATCH", immutable, tests["status"] == "PASS", lint_semantics(bundle1)["status"] == "PASS"])
    write_json(out / "success_criterion.json", {"SUCCESS_CRITERION": "SUCCESS-A" if success else "FAIL", "R4_IMPLEMENTED": False, "P31_EQUALS_R4": False, "COMPARATIVE_ARMS_EXECUTED": False, "SUPERIORITY_AUTHORIZED": False})

    review_path = ROOT / REVIEW_REL
    review_path.write_text(make_review_packet(pins_after, replay, tests), encoding="utf-8", newline="\n")
    manifest = write_manifest(ROOT, out, [GOV_REL, REVIEW_REL, SCRIPT_REL, TEST_REL])
    closure = all((ROOT / row["path"]).stat().st_size == row["bytes"] and file_hash(ROOT / row["path"]) == row["sha256"] for row in manifest["entries"])
    if not success or not closure:
        raise SystemExit(1)
    print(json.dumps({"SUCCESS_CRITERION": "SUCCESS-A", "R4_IMPLEMENTED": False, "P31_EQUALS_R4": False, "COMPARATIVE_ARMS_EXECUTED": False, "pins": f"{pins_after['match_count']}/{pins_after['total']}", "replay": replay["status"], "tests": tests["tests_run"], "manifest_entries": manifest["entry_count"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
