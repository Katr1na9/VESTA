from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from vesta_pids_to1_track_o_natural_runtime import (
    EXPECTED_PARTITIONS,
    TO1ContractError,
    build_reconstruction_outputs,
    parse_natural_archives,
    validate_gt_consumption,
    validate_runtime_fences,
    validate_unit_membership,
)


def _event(uuid: str, timestamp_nanos: int, subject: str, obj: str) -> dict:
    return {
        "datum": {
            "com.bbn.tc.schema.avro.cdm18.Event": {
                "uuid": uuid,
                "timestampNanos": timestamp_nanos,
                "type": "EVENT_WRITE",
                "subject": {"com.bbn.tc.schema.avro.cdm18.UUID": subject},
                "predicateObject": {"com.bbn.tc.schema.avro.cdm18.UUID": obj},
            }
        },
        "CDMVersion": "18",
        "source": "SOURCE_FREEBSD_DTRACE_CADETS",
    }


def _write_archive(path: Path, member: str, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        for record in records
    )
    with tarfile.open(path, "w:gz") as archive:
        info = tarfile.TarInfo(member)
        info.size = len(payload)
        info.mtime = 0
        archive.addfile(info, io.BytesIO(payload))


def _mini_archives(tmp_path: Path, *, reverse: bool = False) -> list[Path]:
    records = [
        _event("EVENT-6-B", 1522972800000000002, "SUBJECT-6", "OBJECT-6-B"),
        _event("EVENT-6-A", 1522972800000000001, "SUBJECT-6", "OBJECT-6-A"),
        _event("EVENT-11", 1523404800000000001, "SUBJECT-11", "OBJECT-11"),
        _event("EVENT-12", 1523491200000000001, "SUBJECT-12", "OBJECT-12"),
        _event("EVENT-13", 1523577600000000001, "SUBJECT-13", "OBJECT-13"),
    ]
    if reverse:
        records.reverse()
    paths = [tmp_path / f"natural-{index}.tar.gz" for index in range(3)]
    _write_archive(paths[0], "capture.json", records[:2])
    _write_archive(paths[1], "capture.json.1", records[2:4])
    _write_archive(paths[2], "capture.json.2", records[4:])
    return paths


def test_unit_membership_is_exact_and_subset_fails_closed() -> None:
    assert validate_unit_membership(list(EXPECTED_PARTITIONS)) == list(EXPECTED_PARTITIONS)
    with pytest.raises(TO1ContractError, match="UNIT_MEMBERSHIP_MISMATCH"):
        validate_unit_membership(["graph_6", "graph_11", "graph_12"])
    with pytest.raises(TO1ContractError, match="UNIT_MEMBERSHIP_MISMATCH"):
        validate_unit_membership([*EXPECTED_PARTITIONS, "graph_2"])


def test_natural_parser_reads_records_and_emits_every_partition(tmp_path: Path) -> None:
    parsed = parse_natural_archives(
        _mini_archives(tmp_path),
        source_class="NATURAL_PINNED_BENCHMARK",
    )
    assert parsed["natural_records_parsed"] == 5
    assert parsed["archive_count"] == 3
    assert parsed["member_count"] == 3
    assert parsed["eligible_event_count_by_partition"] == {
        "graph_6": 2,
        "graph_11": 1,
        "graph_12": 1,
        "graph_13": 1,
    }
    assert set(parsed["canonical_events_by_partition"]) == set(EXPECTED_PARTITIONS)
    assert parsed["canonical_events_by_partition"]["graph_6"]["event_uuid"] == "event-6-a"


def test_identity_mapping_and_nb1_output_families_are_deterministic(tmp_path: Path) -> None:
    parsed = parse_natural_archives(
        _mini_archives(tmp_path),
        source_class="NATURAL_PINNED_BENCHMARK",
    )
    outputs = build_reconstruction_outputs(parsed)
    graph_6 = outputs["partition_outputs"]["graph_6"]
    assert graph_6["canonical_event_uuid"] == "event-6-a"
    assert graph_6["canonical_entity_uuid"] == "subject-6"
    assert set(graph_6) >= {
        "selected_subgraph",
        "entry_claims",
        "impact_claims",
        "ordered_trace_steps",
        "track_o_status",
        "output_seal",
    }
    assert graph_6["selected_subgraph"]["edges"][0]["object_uuid"] == "object-6-a"


def test_record_order_does_not_change_semantic_output(tmp_path: Path) -> None:
    first = build_reconstruction_outputs(
        parse_natural_archives(
            _mini_archives(tmp_path / "a"),
            source_class="NATURAL_PINNED_BENCHMARK",
        )
    )
    second = build_reconstruction_outputs(
        parse_natural_archives(
            _mini_archives(tmp_path / "b", reverse=True),
            source_class="NATURAL_PINNED_BENCHMARK",
        )
    )
    assert first["semantic_output_sha256"] == second["semantic_output_sha256"]


def test_op1_gt_is_available_but_not_consumed_and_excess_fails_closed() -> None:
    report = validate_gt_consumption([])
    assert report["n_items_available"] == 5
    assert report["n_items_consumed"] == 0
    with pytest.raises(TO1ContractError, match="GT_CONSUMPTION_NOT_FROZEN"):
        validate_gt_consumption(["GT_VISIBILITY_ITEM_01"])


@pytest.mark.parametrize("source_class", ["SYNTHETIC", "OP3_SYNTHETIC_FIXTURE"])
def test_synthetic_source_cannot_qualify_as_natural(tmp_path: Path, source_class: str) -> None:
    with pytest.raises(TO1ContractError, match="SYNTHETIC_INPUT_FORBIDDEN"):
        parse_natural_archives(_mini_archives(tmp_path), source_class=source_class)


def test_nv2_track_n_and_paired_evaluator_stay_zero() -> None:
    report = validate_runtime_fences(
        nv2_status="PAUSED",
        track_n_comparison_invocations=0,
        paired_evaluator_invocations=0,
    )
    assert report["status"] == "PASS"
    with pytest.raises(TO1ContractError, match="NV2_PAUSE_OR_COMPARISON_FENCE_VIOLATED"):
        validate_runtime_fences(
            nv2_status="PAUSED",
            track_n_comparison_invocations=1,
            paired_evaluator_invocations=0,
        )
