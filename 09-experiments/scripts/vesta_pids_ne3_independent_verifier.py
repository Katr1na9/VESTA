#!/usr/bin/env python3
"""Independent replay verifier for the VESTA-PIDS NE3 materialization."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
RESULT = REPO / "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1"
ORTHRUS = REPO / "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
MANIFEST = REPO / "09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/orthrus_source_tree_manifest.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wsl(*args: str) -> str:
    completed = subprocess.run(
        ["wsl.exe", "-d", "Ubuntu-22.04", "-u", "root", "--", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return completed.stdout.strip()


def check(name: str, actual: object, expected: object) -> dict[str, object]:
    return {"name": name, "actual": actual, "expected": expected, "match": actual == expected}


def main() -> int:
    checks: list[dict[str, object]] = []
    checks.append(check("materialization_plan_sha256", sha256(RESULT / "materialization_plan.json"), "8abeb6f19e0baf338923c996e109872cef873862027fd45b94abc9ffd4bbbedd"))
    archives = {
        "ta1-cadets-e3-official.json.tar.gz": "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e",
        "ta1-cadets-e3-official-1.json.tar.gz": "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e",
        "ta1-cadets-e3-official-2.json.tar.gz": "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793",
    }
    for name, expected in archives.items():
        checks.append(check(f"archive_sha256:{name}", sha256(REPO / "09-experiments/external/CADETS_E3" / name), expected))

    manifest_payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    source_mismatches = []
    for row in manifest_payload["rows"]:
        path = ORTHRUS / row["relative_path"]
        actual = sha256(path) if path.is_file() else None
        if actual != row["sha256"]:
            source_mismatches.append(row["relative_path"])
    checks.append(check("orthrus_source_manifest_sha256", sha256(MANIFEST), "12567f008e2eb19e9da9819089541319eb3631630759fd8a3f903aca6d8cf714"))
    checks.append(check("orthrus_source_manifest_mismatches", source_mismatches, []))
    checks.append(check("orthrus_commit", wsl("git", "-C", "/mnt/c/Users/35393/Desktop/workspace/Project05-Zotero/09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543", "rev-parse", "HEAD"), "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"))

    raw_rows = wsl("bash", "-lc", "find /opt/vesta-cadets-e3-raw-v0.1 -maxdepth 1 -type f ! -name '.extracted_complete' ! -name '.database_complete' -printf '%f\\t%s\\n' | sort").splitlines()
    raw_total = sum(int(row.split("\t")[1]) for row in raw_rows)
    checks.append(check("raw_member_count", len(raw_rows), 10))
    checks.append(check("raw_member_bytes", raw_total, 38337208259))
    checks.append(check("data_bind_target", wsl("readlink", "-f", "/data"), "/opt/vesta-cadets-e3-raw-v0.1"))
    host_lines = wsl("getent", "hosts", "postgres").splitlines()
    checks.append(check("postgres_hostname_has_localhost", any(line.split()[0] == "127.0.0.1" for line in host_lines), True))

    listen = wsl("runuser", "-u", "postgres", "--", "psql", "-Atqc", "show listen_addresses")
    checks.append(check("postgres_listen_addresses", listen, "localhost"))
    socket_lines = wsl("bash", "-lc", "ss -ltn | awk '$4 ~ /:5432$/ {print $4}' | sort").splitlines()
    nonlocal_sockets = [line for line in socket_lines if line not in {"127.0.0.1:5432", "[::1]:5432", "::1:5432"}]
    checks.append(check("postgres_nonlocal_sockets", nonlocal_sockets, []))
    password_smoke = wsl("env", "PGPASSWORD=postgres", "psql", "-h", "postgres", "-U", "postgres", "-p", "5432", "-d", "cadets_e3", "-Atqc", "select current_database()||'|'||current_user")
    checks.append(check("pinned_credential_smoke", password_smoke, "cadets_e3|postgres"))

    counts_raw = wsl("runuser", "-u", "postgres", "--", "psql", "-d", "cadets_e3", "-Atqc", "select (select count(*) from subject_node_table),(select count(*) from file_node_table),(select count(*) from netflow_node_table),(select count(*) from event_table)")
    counts = [int(value) for value in counts_raw.split("|")]
    checks.append(check("database_table_counts", counts, [224146, 316878, 2143601, 36484667]))
    db_bytes = int(wsl("runuser", "-u", "postgres", "--", "psql", "-d", "cadets_e3", "-Atqc", "select pg_database_size(current_database())"))
    checks.append(check("database_populated_nonzero_bytes", db_bytes > 0, True))

    process_text = wsl("ps", "-eo", "args")
    forbidden_processes = [line for line in process_text.splitlines() if any(token in line for token in ("src/orthrus.py CADETS_E3", "vesta_pids_to1", "vesta_pids_nb1_evaluator"))]
    checks.append(check("forbidden_comparison_processes", forbidden_processes, []))

    match = all(row["match"] for row in checks)
    report = {
        "schema_version": "vesta-pids-ne3-independent-verifier-v0.1",
        "status": "MATCH" if match else "MISMATCH",
        "checks": checks,
        "raw_extract_bytes": raw_total,
        "database_bytes": db_bytes,
        "database_table_counts": {
            "subject_node_table": counts[0],
            "file_node_table": counts[1],
            "netflow_node_table": counts[2],
            "event_table": counts[3],
        },
        "track_n_comparison_runtime_invocations": 0,
        "track_o_runtime_invocations": 0,
        "paired_evaluator_runtime_invocations": 0,
        "superiority_authorized": False,
    }
    output = RESULT / "independent_verifier_report.json"
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "n_checks": len(checks), "output": str(output)}, sort_keys=True))
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
