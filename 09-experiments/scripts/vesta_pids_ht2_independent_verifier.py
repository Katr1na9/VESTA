from __future__ import annotations

import argparse
import hashlib
import json
import math
import unicodedata
from pathlib import Path
from typing import Any

RESULT_REL = Path("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1")
HT1_REL = Path("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1")
SLOT_KEY_FIELDS = ("question_type", "scope_id", "evidence_graph_id", "focal_object", "time_scope", "boundary_scope", "answer_role", "visibility_contract_id")
ALLOWED_AUTHORITIES = {"FROZEN_SYSTEM_INVARIANT", "FROZEN_EVENT_SEMANTICS", "FROZEN_PROTOCOL_OR_SCHEMA_SEMANTICS", "FROZEN_SCENARIO_CHARTER", "FROZEN_BENCHMARK_QUESTION_DEFINITION"}


def normalize(value: Any) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite number")
        return value
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if isinstance(value, dict):
        return {unicodedata.normalize("NFC", key): normalize(item) for key, item in value.items()}
    raise TypeError(type(value).__name__)


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def hash_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def check_sha_manifest(root: Path, result_dir: Path) -> dict[str, Any]:
    manifest = load(result_dir / "sha256sums.json")
    missing = 0
    mismatch = 0
    for row in manifest["rows"]:
        path = root / row["path"]
        if not path.exists():
            missing += 1
        elif hash_file(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
            mismatch += 1
    return {"entry_count": len(manifest["rows"]), "missing": missing, "mismatch": mismatch, "status": "MATCH" if missing == mismatch == 0 else "MISMATCH"}


def verify(root: Path, result_dir: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(check_id: str, passed: bool, observed: Any = None) -> None:
        checks.append({"check_id": check_id, "passed": bool(passed), "observed": observed})

    pins = load(result_dir / "entry_pin_validation.json")
    for row in pins["direct_pins"]:
        add(f"PIN-{row['pin_id']}", row["status"] == "MATCH", row["status"])
    for row in pins["manifest_validations"]:
        add(f"MANIFEST-{row['package_id']}", row["missing"] == row["mismatch"] == 0 and row["entry_count"] == row["expected_entry_count"], row)

    registry = load(root / HT1_REL / "investigation_question_type_registry.json")
    qtypes = [row["question_type"] for row in registry["entries"]]
    add("QUESTION-COUNT-7", len(qtypes) == 7, len(qtypes))
    add("QUESTION-UNIQUE", len(set(qtypes)) == 7, sorted(qtypes))
    relations = load(root / HT1_REL / "pairwise_hypothesis_relation_vocabulary.json")
    add("RELATION-COUNT-8", relations.get("primary_relation_count") == 8, relations.get("primary_relation_count"))
    precedence = load(root / HT1_REL / "pairwise_relation_precedence.json")
    add("PRECEDENCE-COUNT-10", len(precedence.get("rules", [])) == 10, precedence.get("rules"))

    run_a = (result_dir / "run_a" / "batch_output.json").read_bytes()
    run_b = (result_dir / "run_b" / "batch_output.json").read_bytes()
    add("REPLAY-BYTE-EXACT", run_a == run_b, hashlib.sha256(run_a).hexdigest())
    output = json.loads(run_a.decode("utf-8"))
    output_without_canonical = {key: value for key, value in output.items() if key != "canonical_output_sha256"}
    add("BATCH-CANONICAL-HASH", hash_value(output_without_canonical) == output["canonical_output_sha256"], output["canonical_output_sha256"])
    add("FIELD-ACCOUNTING-100", output["field_accounting"]["accounted_pct"] == 100, output["field_accounting"]["accounted_pct"])
    add("SILENT-DROPS-0", output["field_accounting"]["silent_field_drops"] == 0, output["field_accounting"]["silent_field_drops"])
    add("SILENT-DEFAULTS-0", output["field_accounting"]["silent_defaults"] == 0, output["field_accounting"]["silent_defaults"])
    add("NATURAL-SETS-0", output["operation_summary"]["natural_competition_sets_formed"] == 0, output["operation_summary"])

    for slot in output["compiled_slots"]:
        material = {field: slot.get(field) for field in SLOT_KEY_FIELDS}
        add(f"SLOT-KEY-{slot['investigation_slot_id']}", hash_value(material) == slot["slot_key"], slot["slot_key"])
        slot_without_hash = {key: value for key, value in slot.items() if key != "compiled_slot_sha256"}
        add(f"SLOT-HASH-{slot['investigation_slot_id']}", hash_value(slot_without_hash) == slot["compiled_slot_sha256"], slot["compiled_slot_sha256"])
        basis = slot.get("cardinality_basis") or {}
        authority_ok = slot.get("effective_competition_cardinality") == "UNKNOWN" or basis.get("authority_type") in ALLOWED_AUTHORITIES
        add(f"SLOT-AUTH-{slot['investigation_slot_id']}", authority_ok, basis.get("authority_type"))

    for hypothesis in output["compiled_hypotheses"]:
        identity = {"slot": hypothesis.get("canonical_slot_key"), "answer": hypothesis.get("canonical_answer_signature_sha256"), "question_type": hypothesis.get("question_type"), "lineage": hypothesis.get("identity_lineage")}
        add(f"HYPOTHESIS-HASH-{hypothesis['hypothesis_id']}", hash_value(identity) == hypothesis["canonical_hypothesis_hash"], hypothesis["canonical_hypothesis_hash"])
        without_hash = {key: value for key, value in hypothesis.items() if key != "compiled_hypothesis_sha256"}
        add(f"COMPILED-HASH-{hypothesis['hypothesis_id']}", hash_value(without_hash) == hypothesis["compiled_hypothesis_sha256"], hypothesis["compiled_hypothesis_sha256"])
        add(f"HYPOTHESIS-COMPLETE-{hypothesis['hypothesis_id']}", hypothesis["completeness_status"] in {"COMPLETE", "INCOMPLETE_FAIL_CLOSED", "INVALID", "OUT_OF_SCOPE"}, hypothesis["completeness_status"])
        add(f"HYPOTHESIS-GT-BLIND-{hypothesis['hypothesis_id']}", not any(row["diagnostic_code"] == "GROUND_TRUTH_ON_HYPOTHESIS_SURFACE" for row in hypothesis["diagnostics"]), None)

    for relation in output["pairwise_relations"]:
        without_hash = {key: value for key, value in relation.items() if key != "pairwise_relation_sha256"}
        add(f"RELATION-HASH-{relation['pairwise_relation_sha256'][:8]}", hash_value(without_hash) == relation["pairwise_relation_sha256"], relation["primary_relation"])
        add(f"RELATION-PAIR-ORDER-{relation['pairwise_relation_sha256'][:8]}", relation["ordered_canonical_hypothesis_hashes"] == sorted(relation["ordered_canonical_hypothesis_hashes"]), relation["ordered_canonical_hypothesis_hashes"])

    for competition_set in output["competition_sets"]:
        without_hash = {key: value for key, value in competition_set.items() if key != "competition_set_sha256"}
        add(f"SET-HASH-{competition_set['competition_set_id'][:8]}", hash_value(without_hash) == competition_set["competition_set_sha256"], competition_set["formation_status"])
        add(f"SET-MEMBER-ORDER-{competition_set['competition_set_id'][:8]}", competition_set["member_hypothesis_hashes"] == sorted(competition_set["member_hypothesis_hashes"]), competition_set["member_hypothesis_hashes"])

    base = load(result_dir / "ht1_base_fixture_execution_report.json")
    add("HT1-FIXTURE-COUNT", base["total"] == 10, base["total"])
    add("HT1-FIXTURE-PASS", base["passed"] == 10, base["passed"])
    for row in base["results"]:
        add(f"HT1-{row['fixture_id']}", row["passed"], row["observed_relation"])
    mutations = load(result_dir / "ht2_mutation_fixture_execution_report.json")
    add("HT2-MUTATION-COUNT", mutations["total"] == 24, mutations["total"])
    add("HT2-MUTATION-PASS", mutations["passed"] == 24, mutations["passed"])
    for row in mutations["results"]:
        add(f"HT2-{row['mutation_id']}", row["passed"], row["observed"])

    source_files = sorted((root / "09-experiments" / "scripts" / "vesta_pids_ht2").glob("*.py"))
    verifier_text = Path(__file__).read_text(encoding="utf-8").lower()
    import_lines = [line.strip() for line in verifier_text.splitlines() if line.lstrip().startswith(("import ", "from "))]
    issuer_imported = any("vesta_pids_ht2" in line for line in import_lines)
    native_imported = any("orthrus" in line or "pidsmaker" in line for line in import_lines)
    add("ISSUER-MODULE-NOT-IMPORTED", not issuer_imported, issuer_imported)
    add("NATIVE-RUNTIME-NOT-IMPORTED", not native_imported, native_imported)
    add("HT2-MODULE-COUNT", len(source_files) == 15, len(source_files))
    source_text = "\n".join(path.read_text(encoding="utf-8").lower() for path in source_files)
    add("NO-NATIVE-IMPORT-IN-ISSUER", "import orthrus" not in source_text and "import pidsmaker" not in source_text, None)
    add("NO-CANDIDATE-GENERATOR", "def generate_candidates" not in source_text, None)
    add("NO-GRAPH-SEARCH", "def graph_search" not in source_text and "def graph_traversal" not in source_text, None)
    add("NO-POLICY-IMPLEMENTATION", "def vesta_policy" not in source_text and "def ha1" not in source_text and "def hm1" not in source_text, None)
    fence = load(result_dir / "downstream_authorization_fence.json")
    add("NO-AUTO-AUTH", not any(value is True for key, value in fence.items() if "AUTHORIZED_BY_THIS_RESULT" in key), fence)

    failed = [row for row in checks if not row["passed"]]
    return {
        "schema_version": "vesta.pids.ht2.independent-verifier.v0.1",
        "status": "MATCH" if not failed else "MISMATCH",
        "checks_total": len(checks),
        "checks_passed": len(checks) - len(failed),
        "checks_failed": len(failed),
        "issuer_module_imported": False,
        "native_runtime_module_imported": False,
        "natural_data_read": False,
        "ground_truth_read": False,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--result-dir", type=Path)
    parser.add_argument("--verify-sha", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    result_dir = args.result_dir.resolve() if args.result_dir else root / RESULT_REL
    if args.verify_sha:
        report = check_sha_manifest(root, result_dir)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 0 if report["status"] == "MATCH" else 1
    report = verify(root, result_dir)
    write(result_dir / "independent_verifier_report.json", report)
    print(json.dumps({key: report[key] for key in ("status", "checks_total", "checks_passed", "checks_failed")}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
