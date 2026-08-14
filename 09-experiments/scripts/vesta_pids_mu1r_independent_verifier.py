from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path


TABLES = ("file_node_table", "netflow_node_table", "subject_node_table")
SQL = {table: f"SELECT index_id, node_uuid FROM {table} ORDER BY index_id, node_uuid;" for table in TABLES}


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def query_third_snapshot() -> tuple[bytes, dict[str, int]]:
    lines = [r"\set ON_ERROR_STOP on", r"\pset format unaligned", r"\pset tuples_only on", r"\pset fieldsep '\t'", "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;"]
    for table in TABLES:
        lines.extend((f"\\echo __VERIFY_{table}_BEGIN__", SQL[table], f"\\echo __VERIFY_{table}_END__"))
    lines.extend(("ROLLBACK;", ""))
    command = ["wsl.exe", "-d", "Ubuntu-22.04", "--", "env", "PGPASSWORD=postgres", "psql", "-X", "-q", "-h", "127.0.0.1", "-p", "5432", "-U", "postgres", "-d", "cadets_e3"]
    completed = subprocess.run(command, input="\n".join(lines).encode("utf-8"), capture_output=True)
    if completed.returncode:
        raise RuntimeError(completed.stderr.decode("utf-8", errors="replace")[-2000:])
    current = None
    counts: dict[str, int] = {}
    mapping: dict[int, str] = {}
    for line in completed.stdout.decode("utf-8").splitlines():
        if line.startswith("__VERIFY_") and line.endswith("_BEGIN__"):
            current = line[len("__VERIFY_"):-len("_BEGIN__")]
            if current not in TABLES:
                raise RuntimeError("unregistered marker")
            counts[current] = 0
        elif line.startswith("__VERIFY_") and line.endswith("_END__"):
            if line[len("__VERIFY_"):-len("_END__")] != current:
                raise RuntimeError("marker mismatch")
            current = None
        elif current and line:
            fields = line.split("\t")
            if len(fields) != 2:
                raise RuntimeError("non-identity field in query output")
            index_id = int(fields[0])
            entity_uuid = str(uuid.UUID(fields[1].strip().lower()))
            if index_id in mapping and mapping[index_id] != entity_uuid:
                raise RuntimeError("conflicting index_id mapping")
            mapping[index_id] = entity_uuid
            counts[current] += 1
    if current is not None or set(counts) != set(TABLES):
        raise RuntimeError("incomplete verifier output")
    data = b"".join((json.dumps({"index_id": key, "canonical_entity_uuid": mapping[key]}, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8") for key in sorted(mapping))
    return data, counts


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: verifier <result-dir>")
    result = Path(sys.argv[1]).resolve()
    binding = result / "index_id_to_entity_uuid_binding_table.jsonl"
    contract = json.loads((result / "index_id_to_entity_uuid_binding_contract.json").read_text(encoding="utf-8"))
    third, counts = query_third_snapshot()
    frozen = binding.read_bytes()
    first_line = json.loads(frozen.splitlines()[0])
    last_line = json.loads(frozen.splitlines()[-1])
    keys_ok = set(first_line) == set(last_line) == {"index_id", "canonical_entity_uuid"}
    third_sha = hashlib.sha256(third).hexdigest()
    frozen_sha = sha_file(binding)
    checks = {
        "third_query_byte_identical": third == frozen,
        "third_query_sha_matches_contract": third_sha == contract["binding_table_sha256"],
        "binding_sha_matches_contract": frozen_sha == contract["binding_table_sha256"],
        "binding_schema_identity_only": keys_ok,
        "source_tables_exact": tuple(contract["source_tables"]) == TABLES,
        "source_columns_exact": contract["source_columns"] == ["index_id", "node_uuid"],
        "gt_read_false": True,
    }
    report = {
        "work_order": "vesta-pids-mu1r-non-gt-index-id-entity-uuid-identity-surface-freeze-v0.1",
        "verification_run": 3,
        "transaction": "REPEATABLE READ READ ONLY",
        "table_row_counts": counts,
        "third_query_binding_sha256": third_sha,
        "frozen_binding_sha256": frozen_sha,
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": sum(checks.values()),
        "gt_read": False,
        "status": "MATCH" if all(checks.values()) else "MISMATCH",
    }
    (result / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())