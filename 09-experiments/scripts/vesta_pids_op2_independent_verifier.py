from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-op2-vesta-oracle-assisted-gt-binding-"
    "evidence-index-materialization-v0.1"
)
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_OP2_VESTA_ORACLE_ASSISTED_GT_BINDING_"
    "EVIDENCE_INDEX_MATERIALIZATION_v0.1"
)
J01_REL = Path(
    "09-experiments/fixtures/"
    "VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1/"
    "J01_complete_single/fixture.json"
)
REQUIRED = {
    "evidence_graph_id",
    "node_ids",
    "edge_ids",
    "event_ids",
    "identity_alias_map",
    "timestamp_records",
    "edge_event_types",
    "host_process_file_identity_records",
    "visibility_contract_id",
    "manifest_hash",
    "synthetic_or_contract_only",
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def independently_derive(fixture: dict[str, Any]) -> dict[str, Any]:
    graph = fixture["evidence_graph"]
    nodes = sorted(graph["nodes"], key=lambda row: row["identity"])
    edges = sorted(graph["edges"], key=lambda row: row["identity"])
    events = sorted(graph["events"], key=lambda row: row["identity"])
    timestamps: dict[str, Any] = {}
    event_types: dict[str, Any] = {}
    identity_records: dict[str, Any] = {}
    for row in nodes:
        identity = row["identity"]
        timestamps[identity] = row["timestamp"]
        identity_records[identity] = {
            "host_id": row.get("host_id"),
            "object_type": row.get("object_type"),
            "process_id": row.get("process_id"),
        }
    for row in edges:
        identity = row["identity"]
        timestamps[identity] = row["timestamp"]
        event_types[identity] = row["event_type"]
        identity_records[identity] = {
            "host_id": row.get("host_id"),
            "object_type": "EDGE",
            "process_id": row.get("process_id"),
            "source_id": row["source"],
            "target_id": row["target"],
        }
    for row in events:
        identity = row["identity"]
        if identity in timestamps and timestamps[identity] != row["timestamp"]:
            raise ValueError("conflicting timestamp")
        timestamps[identity] = row["timestamp"]
        if identity in event_types and event_types[identity] != row["event_type"]:
            raise ValueError("conflicting event type")
        event_types[identity] = row["event_type"]
    event_ids = {row["identity"] for row in events}
    event_ids.update(row["event_id"] for row in edges)
    return {
        "evidence_graph_id": graph["evidence_graph_id"],
        "node_ids": sorted(row["identity"] for row in nodes),
        "edge_ids": sorted(row["identity"] for row in edges),
        "event_ids": sorted(event_ids),
        "identity_alias_map": {
            key: graph["identity_alias_map"][key]
            for key in sorted(graph["identity_alias_map"])
        },
        "timestamp_records": {key: timestamps[key] for key in sorted(timestamps)},
        "edge_event_types": {key: event_types[key] for key in sorted(event_types)},
        "host_process_file_identity_records": {
            key: identity_records[key] for key in sorted(identity_records)
        },
        "visibility_contract_id": fixture["visibility_contract"]["visibility_contract_id"],
        "manifest_hash": graph["manifest_hash"],
        "synthetic_or_contract_only": True,
    }


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if condition else "FAIL",
                "detail": detail,
            }
        )

    pins = load(out / "op1_pin_validation.json")
    registry = load(out / "field_authority_registry.json")
    recovery = load(out / "shared_observable_recovery_report.json")
    gt_map = load(out / "op1_gt_binding_map.json")
    proof = load(out / "ht2_evidence_index_materialization_proof.json")
    stage = load(out / "stage_legality_report.json")
    lineage = load(out / "provenance_lineage_report.json")
    schema = load(out / "track_o_reconstruction_input_bundle_schema.json")
    replay = load(out / "synthetic_materialization_replay_report.json")
    study_a = load(out / "study_a_noninterference_report.json")
    runtime = load(out / "runtime_absence_report.json")
    stack = load(out / "materializer_stack_manifest.json")
    run1 = load(out / "synthetic_replay/run1/evidence_index.json")
    run2 = load(out / "synthetic_replay/run2/evidence_index.json")
    fixture = load(repo / J01_REL)
    independent = independently_derive(fixture)

    check("OP2-V-01", pins["all_match"] is True, "all immutable entry pins match")
    check(
        "OP2-V-02",
        registry["n_required_fields"] == 11
        and registry["n_classified"] == 11
        and registry["n_unclassified"] == 0
        and {row["field"] for row in registry["rows"]} == REQUIRED,
        "all eleven HT2 fields have frozen authority",
    )
    check(
        "OP2-V-03",
        registry["n_from_shared_observables"] == 11
        and registry["n_from_op1_gt_items"] == 0
        and recovery["ground_truth_records_read"] == 0,
        "shared observables first; zero GT reads",
    )
    check(
        "OP2-V-04",
        gt_map["bindings"] == []
        and gt_map["item_04_consumed"] is False
        and gt_map["item_05_consumed"] is False,
        "empty GT binding map",
    )
    check(
        "OP2-V-05",
        stage["item_05_can_feed_pre_trace_index"] is False
        and stage["earlier_gt_exposure"] is False
        and stage["parity_excess"] is False
        and stage["traversal_control_rewritten"] is False,
        "stage legality and parity fences",
    )
    check(
        "OP2-V-06",
        set(run1) == REQUIRED
        and run1 == run2
        and run1 == independent
        and proof["sealed_example"] == independent,
        "independent derivation matches both materializer runs",
    )
    check(
        "OP2-V-07",
        replay["status"] == "BYTE_EXACT_MATCH"
        and sha(out / "synthetic_replay/run1/evidence_index.json")
        == sha(out / "synthetic_replay/run2/evidence_index.json"),
        "byte-exact dual replay",
    )
    check(
        "OP2-V-08",
        proof["status"] == "COMPLETE_DETERMINISTIC"
        and proof["required_equals_materialized"] is True
        and proof["forbidden_source_dependency"] is False,
        "complete without invention",
    )
    example_bundle = schema["sealed_example_bundle"]
    check(
        "OP2-V-09",
        schema["status"] == "FROZEN_MINIMAL_SCHEMA"
        and example_bundle["system_id"] == "VESTA-ORACLE-ASSISTED"
        and example_bundle["op1_gt_bindings"] == []
        and example_bundle["evidence_indexes"][run1["evidence_graph_id"]] == run1,
        "minimal Track O input bundle frozen",
    )
    check(
        "OP2-V-10",
        lineage["expected_fixture_results_read"] == 0
        and lineage["evaluator_outputs_read"] == 0
        and lineage["future_ht2_outputs_read"] == 0
        and lineage["study_a_expectation_registry_read"] == 0,
        "forbidden sources absent",
    )
    check(
        "OP2-V-11",
        study_a["track_f_changed"] is False
        and study_a["c2_preserved"] is True
        and study_a["c2_success_criterion"] == "SUCCESS-B"
        and study_a["contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
        and study_a["ei1_requestable"] is False
        and study_a["hi4f_t_r3_requestable"] is False,
        "Study A historical status preserved",
    )
    check(
        "OP2-V-12",
        all(
            value == 0
            for key, value in runtime.items()
            if key.startswith("N_") and key.endswith("INVOCATIONS")
        )
        and runtime["TRACK_O_FULL_RUNTIME_EXECUTED"] is False,
        "no reconstruction or comparison runtime",
    )
    stack_match = all(
        (repo / row["path"]).is_file() and sha(repo / row["path"]) == row["sha256"]
        for row in stack["rows"]
    )
    check(
        "OP2-V-13",
        stack["materializer_stack_frozen"] is True
        and stack["freeze_decision"] == "FROZEN"
        and stack_match,
        "frozen materializer stack hashes match",
    )

    return {
        "work_order": WORK_ORDER,
        "verifier_independent": True,
        "issuer_module_imported": False,
        "independent_materializer_reimplementation": True,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(row["status"] == "PASS" for row in checks),
        "n_fail": sum(row["status"] == "FAIL" for row in checks),
        "status": "MATCH" if all(row["status"] == "PASS" for row in checks) else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    report = args.report.resolve() if args.report else out / "independent_verifier_report.json"
    result = verify(repo, out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
