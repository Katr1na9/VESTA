from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = "vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-v0.1"
GATE_PASS = "PASS_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FROZEN"
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
)
ORTHRUS_REL = Path(
    "09-experiments/external/"
    "ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
)
ORTHRUS_HEAD = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
SURFACE_ID = "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_v0.1"
EXTENDED_SURFACE_ID = "MU1_COMMON_ORTHRUS_RECONSTRUCTION_ENTRY_EVIDENCE_PLUS_IDENTITY_v0.1"


PINS: dict[str, tuple[str, str]] = {
    "MB1_REVIEW": (
        "08-writing/vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-review-packet-v0.1-20260813.md",
        "67d938c685312fe835c3675eaf1a581d983738fd365707e0e42d8e75720159e4",
    ),
    "MB1_GATE": (
        "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1/vesta_pids_mb1_gate_decision.json",
        "05607d000c7408c78de2d9b68593a02aa52ce402f40c289ab9800de923df16e6",
    ),
    "MB1_SUMS": (
        "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1/sha256sums.json",
        "a4e5d2de17ffb5af8a68509f35a8b678c80af02b6490de65e220d59f69c16dcf",
    ),
    "MB1_IDENTITY_AUDIT": (
        "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1/identity_joinability_audit.json",
        "00154fd1c55d7e5f3d44777030ccd4e0ac5b3fecb4a080373498260f14f8d683",
    ),
    "MB1_ABSTENTION": (
        "09-experiments/results/VESTA_PIDS_MB1_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1_v0.1/failure_abstention_register.json",
        "bb6be69473000a4f2339538dfabd98d66ba43a64ce947686b84580a9fe5c4f82",
    ),
    "MU1_REVIEW": (
        "08-writing/vesta-pids-mu1-matched-upstream-evidence-surface-freeze-review-packet-v0.1-20260813.md",
        "7d482a87f4b2555ba4f2a285d59a6f5c22e5d17c7307bebed32f1dbeb758c496",
    ),
    "MU1_GATE": (
        "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/vesta_pids_mu1_gate_decision.json",
        "17e0c8b6ecb3e3c180c97fee1feef69493f82e0337f450d66b1cecede85e71c3",
    ),
    "MU1_CONTRACT": (
        "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/common_upstream_evidence_surface_contract.json",
        "818e20a38a61a9394177d593bb4c215e065acc889a0b3bd93abc86b605037c7e",
    ),
    "MU1_SUMS": (
        "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1/sha256sums.json",
        "a9999aaa6147fb7412cbd1b6898f52528d1e0b3ffbea241378be8d9906c05b61",
    ),
    "NB1_GATE": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/vesta_pids_nb1_gate_decision.json",
        "fa162d056db1c477413615326e537acfe972147900aa3d693e14bf5995e0583e",
    ),
    "NB1_JOIN": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/output_join_contract.json",
        "e3d261af0e73acc3e800b7cd263cb906cf1c8f9bdd9013fcf3bad0135099fb57",
    ),
    "NB1_EVALUATOR": (
        "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1/common_evaluator_contract.json",
        "de0c85b47f42b7883c1fcc55ef5fffee78c6a4910b1e767d86bd7746ce582d52",
    ),
    "DETECTOR": (
        "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543/artifacts/detection/evaluation/7d7e19cff8e1d0fa75aec9c3ed2ea856356a66adc57e98f58e84a7ca65df1a22/CADETS_E3/precision_recall_dir/result_model_epoch_1.pth",
        "b9487b6daac73ec3ffed75c4ab4ce8ed06f96e72edc7c15cb580a7d3a0089b62",
    ),
    "SCIENCE": (
        "08-writing/研究考察报告v0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
}

TABLES = ("file_node_table", "netflow_node_table", "subject_node_table")
SQL_BY_TABLE = {
    table: f"SELECT index_id, node_uuid FROM {table} ORDER BY index_id, node_uuid;"
    for table in TABLES
}
FORBIDDEN_BINDING_FIELDS = {
    "y_true", "label", "attack", "path", "cmd", "command", "score",
    "poi", "time_window", "event_uuid", "tp", "fp",
}


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pins(repo: Path) -> dict[str, Any]:
    rows = []
    for pin_id, (relative, expected) in sorted(PINS.items()):
        path = repo / relative
        actual = sha_file(path) if path.is_file() else None
        rows.append({
            "pin_id": pin_id,
            "path": relative,
            "expected_sha256": expected,
            "actual_sha256": actual,
            "status": "MATCH" if actual == expected else "MISMATCH",
        })
    orthrus = repo / ORTHRUS_REL
    head = subprocess.run(
        ["git", "-C", str(orthrus), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    rows.append({
        "pin_id": "ORTHRUS_HEAD", "path": str(ORTHRUS_REL).replace("\\", "/"),
        "expected_sha256": ORTHRUS_HEAD, "actual_sha256": head,
        "status": "MATCH" if head == ORTHRUS_HEAD else "MISMATCH",
    })
    mismatch = sum(row["status"] != "MATCH" for row in rows)
    return {"n_pins": len(rows), "n_mismatch": mismatch, "rows": rows,
            "status": "MATCH" if mismatch == 0 else "MISMATCH"}


def phase0(repo: Path, result: Path) -> None:
    result.mkdir(parents=True, exist_ok=True)
    prohibited = ["index_id_to_entity_uuid_binding_table.jsonl", "binding_completeness_report.json"]
    if any((result / name).exists() for name in prohibited):
        raise SystemExit("EXTRACTION_OBSERVED_BEFORE_PHASE0")
    pins = validate_pins(repo)
    write_json(result / "entry_pin_validation.json", pins)
    if pins["status"] != "MATCH":
        raise SystemExit("MU1R_ENTRY_PIN_MISMATCH")

    mb1 = load_json(repo / PINS["MB1_GATE"][0])
    mu1 = load_json(repo / PINS["MU1_GATE"][0])
    blocker = {
        "work_order": WORK_ORDER,
        "mb1_historical_gate_sha256": PINS["MB1_GATE"][1],
        "mb1_historical_success_criterion": mb1.get("success_criterion"),
        "mb1_historical_gate": mb1.get("vesta_pids_mb1_gate"),
        "blocker": "ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE",
        "mb1_rewritten": False, "mb1r_executed": False,
        "n_arm_n_runtime_invocations": 0, "n_arm_v_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "status": "PRESERVED",
    }
    preservation = {
        "work_order": WORK_ORDER, "surface_id": SURFACE_ID,
        "mu1_historical_gate_sha256": PINS["MU1_GATE"][1],
        "mu1_historical_gate": mu1.get("vesta_pids_mu1_gate"),
        "mu1_contract_sha256": PINS["MU1_CONTRACT"][1],
        "mu1_bytes_rewritten": False, "mu1_surface_mutated": False,
        "status": "PRESERVED",
    }
    plan = {
        "work_order": WORK_ORDER,
        "approved_design": "SCHEME_1_READ_ONLY_REPEATABLE_SNAPSHOT",
        "source": {
            "system": "pinned ORTHRUS PostgreSQL cadets_e3",
            "tables": list(TABLES),
            "columns": ["index_id", "node_uuid"],
            "sql": SQL_BY_TABLE,
            "sql_sha256": {table: sha_bytes(SQL_BY_TABLE[table].encode("utf-8")) for table in TABLES},
            "transaction": "REPEATABLE READ READ ONLY",
            "official_source_path": str(ORTHRUS_REL / "src/labelling.py").replace("\\", "/"),
            "official_source_function": "get_uuid2nids",
            "official_function_is_contrast_only": True,
        },
        "binding_projection": ["index_id", "canonical_entity_uuid"],
        "canonicalization": {"canonical_entity_uuid": "lowercase RFC-4122 textual UUID", "sort": ["index_id", "canonical_entity_uuid"]},
        "purpose": "NB1 join and output identity projection only",
        "may_control_poi_selection": False, "may_control_traversal": False,
        "may_enter_scoring_features": False, "may_carry_attack_labels_or_y_true": False,
        "may_carry_path_cmd_attributes": False, "both_arms_must_receive_identical_bytes": True,
        "fail_closed": ["conflicting index_id mapping", "invalid UUID", "required MU1 node unmapped", "forbidden binding field"],
        "required_node_universe": "all node index_ids in the 333 sealed MU1 graphs plus detector node_ids eligible at the frozen reconstruction cut",
        "double_generation_required": True, "independent_third_query_required": True,
        "frozen_before_extraction": True, "status": "FROZEN",
    }
    blind = {
        "work_order": WORK_ORDER, "results_observed_before_freeze": False,
        "binding_rows_observed": False, "gt_read": False, "gt_leakage": 0,
        "detection_rerun": False, "mb1r_executed": False,
        "n_orthrus_reconstruction_from_mu1": 0, "n_vesta_downstream_from_mu1": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "superiority_authorized": False, "status": "PASS",
    }
    values = {
        "mb1_blocker_preservation.json": blocker,
        "mu1_byte_preservation.json": preservation,
        "identity_binding_plan.json": plan,
        "outcome_blind_attestation.json": blind,
    }
    for name, value in values.items():
        write_json(result / name, value)
    write_json(result / "phase0_freeze_manifest.json", {
        "work_order": WORK_ORDER,
        "documents": [{"path": name, "sha256": sha_file(result / name)} for name in sorted(values)],
        "entry_pin_validation_sha256": sha_file(result / "entry_pin_validation.json"),
        "status": "FROZEN",
    })


def _phase0_valid(result: Path) -> bool:
    manifest = load_json(result / "phase0_freeze_manifest.json")
    return manifest.get("status") == "FROZEN" and all(
        sha_file(result / row["path"]) == row["sha256"] for row in manifest["documents"]
    )


def normalize_uuid(value: str) -> str:
    raw = value.strip().lower()
    parsed = uuid.UUID(raw)
    if str(parsed) != raw:
        raise ValueError(f"noncanonical UUID: {value!r}")
    return raw


def normalize_rows(rows: Iterable[tuple[str, Any, str]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_index: dict[int, set[str]] = defaultdict(set)
    tables_by_pair: dict[tuple[int, str], set[str]] = defaultdict(set)
    invalid = []
    raw_count = 0
    for table, raw_index, raw_uuid in rows:
        raw_count += 1
        try:
            index_id = int(raw_index)
            entity_uuid = normalize_uuid(str(raw_uuid))
        except (TypeError, ValueError, AttributeError) as exc:
            invalid.append({"source_table": table, "index_id": str(raw_index), "node_uuid": str(raw_uuid), "error": str(exc)})
            continue
        by_index[index_id].add(entity_uuid)
        tables_by_pair[(index_id, entity_uuid)].add(table)
    conflicts = [
        {"index_id": index_id, "canonical_entity_uuids": sorted(values)}
        for index_id, values in sorted(by_index.items()) if len(values) != 1
    ]
    normalized = [
        {"index_id": index_id, "canonical_entity_uuid": next(iter(values))}
        for index_id, values in sorted(by_index.items()) if len(values) == 1
    ]
    report = {
        "n_raw_rows": raw_count, "n_valid_unique_index_ids": len(normalized),
        "n_invalid_uuid_or_index": len(invalid), "invalid_rows": invalid,
        "n_conflicting_index_ids": len(conflicts), "conflicts": conflicts,
        "n_duplicate_identical_pairs": raw_count - len(tables_by_pair) - len(invalid),
        "function_pass": not invalid and not conflicts,
    }
    return normalized, report


def _psql_snapshot() -> tuple[list[tuple[str, str, str]], dict[str, Any]]:
    lines = [
        r"\set ON_ERROR_STOP on",
        r"\pset format unaligned",
        r"\pset tuples_only on",
        r"\pset fieldsep '\t'",
        "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;",
    ]
    for table in TABLES:
        lines.extend((f"\\echo __MU1R_{table}_BEGIN__", SQL_BY_TABLE[table], f"\\echo __MU1R_{table}_END__"))
    lines.extend(("ROLLBACK;", ""))
    sql_script = "\n".join(lines)
    command = [
        "wsl.exe", "-d", "Ubuntu-22.04", "--", "env", "PGPASSWORD=postgres",
        "psql", "-X", "-q", "-h", "127.0.0.1", "-p", "5432", "-U", "postgres",
        "-d", "cadets_e3",
    ]
    completed = subprocess.run(command, input=sql_script.encode("utf-8"), capture_output=True)
    stdout = completed.stdout.decode("utf-8", errors="strict")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode:
        raise RuntimeError(f"read-only psql snapshot failed: {stderr[-2000:]}")
    rows: list[tuple[str, str, str]] = []
    counts: dict[str, int] = {}
    current: str | None = None
    for line in stdout.splitlines():
        if line.startswith("__MU1R_") and line.endswith("_BEGIN__"):
            current = line[len("__MU1R_"):-len("_BEGIN__")]
            if current not in TABLES:
                raise RuntimeError(f"unregistered table marker: {current}")
            counts[current] = 0
            continue
        if line.startswith("__MU1R_") and line.endswith("_END__"):
            ended = line[len("__MU1R_"):-len("_END__")]
            if ended != current:
                raise RuntimeError("psql table marker mismatch")
            current = None
            continue
        if not line or current is None:
            continue
        fields = line.split("\t")
        if len(fields) != 2:
            raise RuntimeError(f"identity row field count is {len(fields)}, expected 2")
        rows.append((current, fields[0], fields[1]))
        counts[current] += 1
    if current is not None or set(counts) != set(TABLES):
        raise RuntimeError("incomplete psql output markers")
    command_public = [part if not part.startswith("PGPASSWORD=") else "PGPASSWORD=<redacted-local-profile>" for part in command]
    return rows, {
        "transaction": "REPEATABLE READ READ ONLY", "table_row_counts": counts,
        "sql_sha256": {table: sha_bytes(SQL_BY_TABLE[table].encode("utf-8")) for table in TABLES},
        "extraction_script_sha256": sha_bytes(sql_script.encode("utf-8")),
        "command_digest_sha256": sha_bytes(canonical_bytes(command_public)),
        "stderr_nonempty": bool(stderr), "returncode": completed.returncode,
    }


def binding_bytes(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_bytes(row) for row in rows)


def extract(repo: Path, result: Path) -> None:
    if not _phase0_valid(result):
        raise SystemExit("PHASE0_NOT_FROZEN_OR_CHANGED")
    pins = validate_pins(repo)
    if pins["status"] != "MATCH":
        raise SystemExit("MU1R_ENTRY_PIN_MISMATCH_AFTER_PHASE0")
    first_raw, first_meta = _psql_snapshot()
    first, first_report = normalize_rows(first_raw)
    first_bytes = binding_bytes(first)
    second_raw, second_meta = _psql_snapshot()
    second, second_report = normalize_rows(second_raw)
    second_bytes = binding_bytes(second)
    replay_match = first_bytes == second_bytes and first_meta["table_row_counts"] == second_meta["table_row_counts"]
    function_pass = first_report["function_pass"] and second_report["function_pass"]
    write_json(result / "binding_bijection_or_function_report.json", {
        "work_order": WORK_ORDER,
        "requirement": "index_id maps to exactly one canonical_entity_uuid; UUID-to-many-index is reported but not forbidden",
        "run1": first_report, "run2": second_report, "function_pass": function_pass,
        "status": "PASS" if function_pass else "FAIL",
    })
    write_json(result / "dual_generation_report.json", {
        "work_order": WORK_ORDER, "run1": first_meta, "run2": second_meta,
        "run1_binding_sha256": sha_bytes(first_bytes), "run2_binding_sha256": sha_bytes(second_bytes),
        "byte_identical": replay_match, "status": "MATCH" if replay_match else "MISMATCH",
    })
    if not function_pass:
        raise SystemExit("BLOCKED_BINDING_NONDETERMINISTIC_OR_COLLIDING")
    if not replay_match:
        raise SystemExit("BLOCKED_NONREPLAYABLE_IDENTITY_FREEZE")
    binding_path = result / "index_id_to_entity_uuid_binding_table.jsonl"
    binding_path.write_bytes(first_bytes)
    labelling = repo / ORTHRUS_REL / "src/labelling.py"
    write_json(result / "index_id_to_entity_uuid_binding_contract.json", {
        "work_order": WORK_ORDER, "binding_class": "IDENTITY_ALIGNMENT_BINDING",
        "row_schema": ["index_id", "canonical_entity_uuid"], "forbidden_fields": sorted(FORBIDDEN_BINDING_FIELDS),
        "sort": ["index_id", "canonical_entity_uuid"], "canonical_entity_uuid": "lowercase canonical UUID",
        "source_tables": list(TABLES), "source_columns": ["index_id", "node_uuid"],
        "source_implementation_path": str(labelling.relative_to(repo)).replace("\\", "/"),
        "source_implementation_sha256": sha_file(labelling),
        "source_function": "get_uuid2nids (contrast only; not sole conflict proof)",
        "binding_table_sha256": sha_file(binding_path), "n_binding_pairs": len(first),
        "purpose": "NB1 join and output identity projection only", "status": "FROZEN",
    })
    write_json(result / "authorized_identity_source_attestation.json", {
        "work_order": WORK_ORDER, "database": "cadets_e3", "source_tables": list(TABLES),
        "source_columns": ["index_id", "node_uuid"], "transaction": "REPEATABLE READ READ ONLY",
        "gt_csv_read": False, "attack_subset_read": False, "raw_tar_reparse": False,
        "path_cmd_attributes_read": False, "status": "PASS",
    })
    write_json(result / "non_gt_proof.json", {
        "work_order": WORK_ORDER, "binding_row_keys": ["index_id", "canonical_entity_uuid"],
        "forbidden_keys_present": [], "y_true_read": False, "item_03_04_05_read": False,
        "attack_label_read": False, "gt_leakage": 0, "status": "PASS",
    })

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["phase0", "extract"])
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--result", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    result = (args.result or (repo / RESULT_REL)).resolve()
    if args.command == "phase0":
        phase0(repo, result)
    elif args.command == "extract":
        extract(repo, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
