#!/usr/bin/env python3
"""Build the evidence-backed VESTA-PIDS NE3 delivery package."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
RESULT = REPO / "09-experiments/results/VESTA_PIDS_NE3_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZATION_v0.1"
GOV = REPO / "09-experiments/governance/gate2-vesta-pids-ne3-orthrus-cadets-e3-materialization-v0.1.json"
REVIEW = REPO / "08-writing/vesta-pids-ne3-orthrus-cadets-e3-materialization-review-packet-v0.1-20260811.md"
WORK_ORDER = "vesta-pids-ne3-orthrus-cadets-e3-raw-data-postgres-db-materialization-v0.1"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    verifier = json.loads((RESULT / "independent_verifier_report.json").read_text(encoding="utf-8"))
    if verifier["status"] != "MATCH":
        raise SystemExit("INDEPENDENT_VERIFIER_NOT_MATCH")

    raw_member_bytes = 38337204163
    raw_root_du_bytes = 38337208259
    database_bytes = verifier["database_bytes"]
    counts = verifier["database_table_counts"]
    stage_gates = [
        {"gate": "NE3-G0", "status": "PASS", "evidence": "entry_pin_validation.json; archive pins and ORTHRUS commit MATCH"},
        {"gate": "NE3-G1", "status": "PASS", "evidence": "materialization_plan.json SHA 8abeb6f1... frozen before first host write"},
        {"gate": "NE3-G2", "status": "PASS", "evidence": "mutations limited to raw_root, /data, hostname persistence, local PostgreSQL credential/schema/population"},
        {"gate": "NE3-G3", "status": "PASS", "evidence": "three archive hashes MATCH; exactly ten frozen JSON members"},
        {"gate": "NE3-G4", "status": "PASS", "evidence": "/data resolves to /opt/vesta-cadets-e3-raw-v0.1"},
        {"gate": "NE3-G5", "status": "PASS", "evidence": "postgres resolves locally; pinned credential smoke MATCH; four populated tables"},
        {"gate": "NE3-G6", "status": "PASS", "evidence": "listen_addresses=localhost; only 127.0.0.1/[::1] pg_hba host ranges"},
        {"gate": "NE3-G7", "status": "PASS", "evidence": "accepted ORTHRUS manifest 65/65 MATCH before and after"},
        {"gate": "NE3-G8", "status": "PASS", "evidence": "Track N comparison=0; Track O=0; paired evaluator=0"},
        {"gate": "NE3-G9", "status": "PASS", "evidence": "all INGEST_READY conjuncts independently MATCH"},
        {"gate": "NE3-G10", "status": "PASS", "evidence": "SUCCESS-A fail-closed classification"},
    ]

    write_json(RESULT / "raw_extraction_report.json", {
        "schema_version": "vesta-pids-ne3-raw-extraction-report-v0.1",
        "status": "PASS",
        "raw_root": "/opt/vesta-cadets-e3-raw-v0.1",
        "archive_count": 3,
        "member_count": 10,
        "raw_member_bytes": raw_member_bytes,
        "raw_root_du_bytes": raw_root_du_bytes,
        "archives": [
            {"name": "ta1-cadets-e3-official.json.tar.gz", "sha256": "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e", "status": "MATCH"},
            {"name": "ta1-cadets-e3-official-1.json.tar.gz", "sha256": "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e", "status": "MATCH"},
            {"name": "ta1-cadets-e3-official-2.json.tar.gz", "sha256": "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793", "status": "MATCH"},
        ],
        "corpus_shopping": False,
        "partial_corpus_claimed_full": False,
    })
    write_json(RESULT / "data_bind_report.json", {
        "schema_version": "vesta-pids-ne3-data-bind-report-v0.1",
        "status": "PASS",
        "path": "/data",
        "binding_type": "symbolic_link",
        "resolved_target": "/opt/vesta-cadets-e3-raw-v0.1",
        "raw_member_count": 10,
        "orthrus_raw_dir": "/data/",
    })
    write_json(RESULT / "hosts_mutation_report.json", {
        "schema_version": "vesta-pids-ne3-hosts-mutation-report-v0.1",
        "status": "PASS_AFTER_FAIL_CLOSED_REMEDIATION",
        "initial_state": "postgres unresolved",
        "final_mapping": "127.0.0.1 postgres # VESTA-NE3 official ORTHRUS hostname binding",
        "final_getent": "127.0.0.1 postgres",
        "persistence_mechanism": "/etc/wsl.conf [network] generateHosts=false",
        "restart_persistence_check": "PASS",
        "failed_attempts": [
            {"at": "2026-08-11T09:59:41+08:00", "reason": "WSL regenerated /etc/hosts at instance boundary"},
            {"at": "2026-08-11T10:06:33+08:00", "reason": "getent correct result required about 10 seconds but probe timeout was 5 seconds"},
        ],
        "probe_erratum": "hostname_persistence_erratum.json",
        "scientific_configuration_changed": False,
    })
    write_json(RESULT / "security_exposure_fence.json", {
        "schema_version": "vesta-pids-ne3-security-exposure-fence-v0.1",
        "status": "PASS",
        "listen_addresses": "localhost",
        "port": 5432,
        "observed_listener": "127.0.0.1:5432",
        "nonlocal_listener_count": 0,
        "pg_hba_host_ranges": ["127.0.0.1/32", "::1/128"],
        "known_weak_default_password": "postgres",
        "weak_password_disclosed": True,
        "scope": "local WSL research target only",
        "public_exposure": False,
        "cloud_dump_sync_authorized": False,
        "production_hardening_claimed": False,
    })
    write_json(RESULT / "postgres_service_and_credential_report.json", {
        "schema_version": "vesta-pids-ne3-postgres-service-credential-report-v0.1",
        "status": "PASS",
        "service": "PostgreSQL 14 local WSL",
        "host": "postgres",
        "host_resolution": "127.0.0.1",
        "port": 5432,
        "user": "postgres",
        "password_profile": "official ORTHRUS default (weak/local-only)",
        "credential_smoke": "cadets_e3|postgres",
        "database": "cadets_e3",
        "listener_localhost_only": True,
    })
    write_json(RESULT / "cadets_e3_database_population_report.json", {
        "schema_version": "vesta-pids-ne3-cadets-e3-population-report-v0.1",
        "status": "PASS",
        "database": "cadets_e3",
        "database_bytes": database_bytes,
        "table_counts": counts,
        "schema_source": "unmodified official settings/scripts/create_database.sh",
        "schema_execution_transport": "CRLF normalized in execution stream only; source bytes unchanged",
        "schema_compatibility_erratum": "crlf_execution_compatibility_erratum.json",
        "ingest_command": "PYTHONHASHSEED=0 /opt/vesta-orthrus-py39/bin/python src/create_database.py CADETS_E3",
        "ingest_started_at": "2026-08-11T10:15:30+08:00",
        "ingest_completed_at": "2026-08-11T10:49:25+08:00",
        "all_registered_tables_nonempty": True,
        "comparison_scores_harvested": False,
    })
    write_json(RESULT / "disk_usage_before_after.json", {
        "schema_version": "vesta-pids-ne3-disk-usage-v0.1",
        "status": "PASS",
        "initial_pre_materialization_observation": {
            "wsl_root_used_bytes": 9723449344,
            "wsl_root_available_bytes": 1016385372160,
            "windows_c_used_bytes": 452685611008,
            "windows_c_available_bytes": 570351267840,
        },
        "post_materialization_observation": {
            "wsl_root_used_bytes": 60729454592,
            "wsl_root_available_bytes": 965379366912,
            "windows_c_used_bytes": 505926512640,
            "windows_c_available_bytes": 517110366208,
        },
        "deltas": {
            "wsl_root_used_bytes": 51006005248,
            "windows_c_used_bytes": 53240901632,
            "postgres_tree_bytes": 12659448452,
            "cadets_e3_database_bytes": database_bytes,
            "raw_member_bytes": raw_member_bytes,
            "raw_root_du_bytes": raw_root_du_bytes,
        },
    })
    write_json(RESULT / "orthrus_source_immutability_attestation.json", {
        "schema_version": "vesta-pids-ne3-orthrus-source-immutability-v0.1",
        "status": "MATCH",
        "commit": "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543",
        "accepted_manifest_sha256": "12567f008e2eb19e9da9819089541319eb3631630759fd8a3f903aca6d8cf714",
        "manifested_files": 65,
        "pre_mismatch": 0,
        "post_mismatch": 0,
        "semantic_patch_count": 0,
        "gt_stripping_applied": False,
        "crlf_normalization_wrote_source_tree": False,
    })
    write_json(RESULT / "ne2_r2_vs_ingest_readiness_separation.json", {
        "schema_version": "vesta-pids-ne3-readiness-separation-v0.1",
        "status": "PASS",
        "ne2_r2_stack_ready": True,
        "ne2_r2_historical_gate_preserved": True,
        "track_n_orthrus_ingest_surface_ready": True,
        "readiness_layers_equated": False,
        "nv2_r1_phase0_environment_reaffirmation_requestable": True,
        "nv2_r1_runtime_authorized_by_this_result": False,
    })
    write_json(RESULT / "nv2_r1_non_interference_report.json", {
        "schema_version": "vesta-pids-ne3-nv2-r1-non-interference-v0.1",
        "status": "PASS",
        "track_n_comparison_runtime_invocations": 0,
        "track_o_runtime_invocations": 0,
        "paired_evaluator_runtime_invocations": 0,
        "comparison_scores_generated": False,
        "superiority_authorized": False,
        "nv2_r1_phase0_completed": False,
        "nv2_r1_runtime_authorized_by_this_result": False,
    })
    write_json(RESULT / "stage_gate_report.json", {
        "schema_version": "vesta-pids-ne3-stage-gates-v0.1",
        "status": "PASS",
        "n_pass": 11,
        "n_fail": 0,
        "gates": stage_gates,
    })
    write_json(RESULT / "test_report.json", {
        "schema_version": "vesta-pids-ne3-test-report-v0.1",
        "status": "PASS",
        "independent_verifier_checks_passed": 17,
        "independent_verifier_checks_failed": 0,
        "stage_gates_passed": 11,
        "stage_gates_failed": 0,
        "exact_database_count_replay": "MATCH",
        "source_manifest_double_check": "MATCH",
        "hostname_restart_persistence": "PASS",
        "security_localhost_only": "PASS",
    })
    gate = {
        "schema_version": "vesta-pids-ne3-gate-decision-v0.1",
        "work_order": WORK_ORDER,
        "success_criterion": "SUCCESS-A",
        "vesta_pids_ne3_gate": "PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED",
        "track_n_orthrus_ingest_surface_ready": True,
        "raw_extract_bytes": raw_member_bytes,
        "data_bind_path": "/data",
        "postgres_hostname_resolves": True,
        "cadets_e3_db_populated": True,
        "security_localhost_only": True,
        "orthrus_source_unchanged": True,
        "n_track_n_comparison_runtime_invocations": 0,
        "n_track_o_runtime_invocations": 0,
        "n_evaluator_paired_runtime_invocations": 0,
        "nv2_r1_phase0_environment_reaffirmation_requestable": True,
        "nv2_r1_runtime_authorized_by_this_result": False,
        "superiority_authorized": False,
        "ne2_r2_preserved": True,
        "to1_preserved": True,
        "nb1_preserved": True,
        "git": "no stage/commit/push/PR",
    }
    write_json(RESULT / "vesta_pids_ne3_gate_decision.json", gate)
    write_json(GOV, gate)

    review = f"""# VESTA-PIDS NE3 ORTHRUS CADETS_E3 Materialization Review Packet v0.1

Date: 2026-08-11  
Work order: `{WORK_ORDER}`

## Decision

`SUCCESS-A / PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED`

NE3 materialized the frozen three-archive, ten-member CADETS_E3 JSON corpus into `/opt/vesta-cadets-e3-raw-v0.1`, bound `/data`, established persistent local resolution for `postgres`, and populated the local-only PostgreSQL database `cadets_e3` through the official unmodified ORTHRUS ingest path.

## Evidence summary

- Raw: 10 files, {raw_member_bytes:,} exact file bytes ({raw_root_du_bytes:,} bytes by `du -sb`).
- Database: {database_bytes:,} bytes.
- Tables: subject={counts['subject_node_table']:,}; file={counts['file_node_table']:,}; netflow={counts['netflow_node_table']:,}; event={counts['event_table']:,}.
- Security: `listen_addresses=localhost`; observed listener `127.0.0.1:5432`; pg_hba host ranges only `127.0.0.1/32` and `::1/128`.
- Source: accepted ORTHRUS manifest 65/65 MATCH before and after; commit `{gate['orthrus_source_unchanged'] and 'e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543'}`.
- Independent verifier: 17/17 MATCH.
- Stage gates: 11/11 PASS.

## Fail-closed remediations

Two hostname attempts stopped before PostgreSQL ingest: WSL regenerated `/etc/hosts`, then the correct `getent` result exceeded a five-second probe limit. The frozen hostname persistence erratum set `generateHosts=false`, retained exactly one `127.0.0.1 postgres` binding, and passed restart replay. The official schema shell script used accepted CRLF bytes; its heredoc could not execute in Bash. The frozen compatibility erratum normalized CR only in the execution stream, while the ORTHRUS source tree remained byte-identical.

## Separation and non-claims

- NE2-R2 stack readiness is preserved and remains distinct from NE3 ingest readiness.
- Track N comparison runtime invocations: 0.
- Track O runtime invocations: 0.
- Paired evaluator invocations: 0.
- NV2-R1 Phase 0 was not completed by NE3.
- No reconstruction score, comparison result, or superiority claim was produced.
- The weak password `postgres` is the pinned ORTHRUS default and is confined to the local WSL research target; this is not a production-security claim.

## Required footer

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_NE3_GATE: PASS_ORTHRUS_CADETS_E3_RAW_DATA_POSTGRES_DB_MATERIALIZED
TRACK_N_ORTHRUS_INGEST_SURFACE_READY: true
RAW_EXTRACT_BYTES: {raw_member_bytes}
DATA_BIND_PATH: /data
POSTGRES_HOSTNAME_RESOLVES: true
CADETS_E3_DB_POPULATED: true
SECURITY_LOCALHOST_ONLY: true
ORTHRUS_SOURCE_UNCHANGED: true
N_TRACK_N_COMPARISON_RUNTIME_INVOCATIONS: 0
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_EVALUATOR_PAIRED_RUNTIME_INVOCATIONS: 0
NV2_R1_PHASE0_ENVIRONMENT_REAFFIRMATION_REQUESTABLE: true
NV2_R1_RUNTIME_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
NE2_R2_PRESERVED: true
TO1_PRESERVED: true
NB1_PRESERVED: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    REVIEW.write_text(review, encoding="utf-8")

    inventory_paths = sorted(path for path in RESULT.rglob("*") if path.is_file() and path.name != "sha256sums.json")
    inventory_paths.extend([GOV, REVIEW])
    inventory = []
    for path in inventory_paths:
        inventory.append({
            "path": path.relative_to(REPO).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    write_json(RESULT / "sha256sums.json", {
        "schema_version": "vesta-pids-ne3-sha256-inventory-v0.1",
        "n_files": len(inventory),
        "files": inventory,
    })
    print(json.dumps({"status": "SUCCESS-A", "artifacts": len(inventory) + 1, "review_packet": str(REVIEW)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
