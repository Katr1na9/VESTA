from __future__ import annotations

import hashlib
import json
import tarfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = (
    "vesta-pids-to1-track-o-cadets-e3-natural-runtime-executable-"
    "qualification-v0.1"
)
SYSTEM_ID = "VESTA-ORACLE-ASSISTED"
UNIT_ID = "NB1-CADETS-E3-OFFICIAL-TEST-SPLIT-01"
CAPTURE_ID = "CADETS_E3"
EXPECTED_PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
NATURAL_SOURCE_CLASS = "NATURAL_PINNED_BENCHMARK"

# Frozen NB1 UTC windows, represented as [start, end) nanoseconds since epoch.
PARTITION_WINDOWS = {
    "graph_6": (1522972800000000000, 1523059200000000000),
    "graph_11": (1523404800000000000, 1523491200000000000),
    "graph_12": (1523491200000000000, 1523577600000000000),
    "graph_13": (1523577600000000000, 1523664000000000000),
}

OP1_ITEM_IDS = tuple(f"GT_VISIBILITY_ITEM_{index:02d}" for index in range(1, 6))


@dataclass(frozen=True)
class TO1ContractError(ValueError):
    code: str
    path: str = "$"

    def __str__(self) -> str:
        return f"{self.code}: {self.path}"


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_value(value: Any) -> str:
    return sha256_bytes(canonical_bytes(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_unit_membership(partitions: Iterable[str]) -> list[str]:
    observed = list(partitions)
    if observed != list(EXPECTED_PARTITIONS):
        raise TO1ContractError("UNIT_MEMBERSHIP_MISMATCH", "$.member_graph_partitions")
    return observed


def validate_runtime_fences(
    *,
    nv2_status: str,
    track_n_comparison_invocations: int,
    paired_evaluator_invocations: int,
) -> dict[str, Any]:
    if (
        nv2_status != "PAUSED"
        or track_n_comparison_invocations != 0
        or paired_evaluator_invocations != 0
    ):
        raise TO1ContractError("NV2_PAUSE_OR_COMPARISON_FENCE_VIOLATED")
    return {
        "nv2_status": "PAUSED",
        "track_n_comparison_invocations": 0,
        "paired_evaluator_invocations": 0,
        "comparative_scores_published": False,
        "n_vs_o_runtime_authorized_by_this_result": False,
        "superiority_authorized": False,
        "status": "PASS",
    }


def validate_gt_consumption(item_ids: Iterable[str]) -> dict[str, Any]:
    consumed = list(item_ids)
    # The outcome-blind TO1 charter freezes zero GT consumption. Availability is
    # retained exactly; this mechanism neither strips nor expands the OP1 set.
    if consumed:
        raise TO1ContractError("GT_CONSUMPTION_NOT_FROZEN", "$.op1_gt_items_consumed")
    return {
        "n_items_available": 5,
        "available_item_ids": list(OP1_ITEM_IDS),
        "n_items_consumed": 0,
        "consumed_item_ids": [],
        "earlier_or_extra_gt": False,
        "op1_visibility_contract_unchanged": True,
        "availability_and_consumption_separate": True,
        "status": "PASS_ZERO_CONSUMPTION_WITH_EXACT_AVAILABILITY",
    }


def _normalize_uuid(value: Any) -> str | None:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped.lower() if stripped else None
    if isinstance(value, dict):
        if not value:
            return None
        if len(value) == 1:
            return _normalize_uuid(next(iter(value.values())))
        for key in sorted(value):
            candidate = _normalize_uuid(value[key])
            if candidate:
                return candidate
    return None


def _record_type_and_payload(record: Any) -> tuple[str, dict[str, Any]] | None:
    if not isinstance(record, dict):
        return None
    datum = record.get("datum")
    if not isinstance(datum, dict) or len(datum) != 1:
        return None
    record_type, payload = next(iter(datum.items()))
    if not isinstance(record_type, str) or not isinstance(payload, dict):
        return None
    return record_type.rsplit(".", 1)[-1], payload


def _event_from_record(record: Any) -> dict[str, Any] | None:
    typed = _record_type_and_payload(record)
    if typed is None or typed[0] != "Event":
        return None
    payload = typed[1]
    timestamp = payload.get("timestampNanos")
    if isinstance(timestamp, dict) and len(timestamp) == 1:
        timestamp = next(iter(timestamp.values()))
    if not isinstance(timestamp, int):
        timestamp = None
    event = {
        "event_uuid": _normalize_uuid(payload.get("uuid")),
        "timestamp_nanos": timestamp,
        "event_type": payload.get("type") if isinstance(payload.get("type"), str) else None,
        "subject_uuid": _normalize_uuid(payload.get("subject")),
        "object_uuid": _normalize_uuid(payload.get("predicateObject")),
    }
    event["eligible"] = all(event[field] not in (None, "") for field in (
        "event_uuid",
        "timestamp_nanos",
        "event_type",
        "subject_uuid",
        "object_uuid",
    ))
    event["canonical_record_sha256"] = sha256_value(
        {key: value for key, value in event.items() if key != "eligible"}
    )
    return event


def _partition_for_timestamp(timestamp_nanos: int | None) -> str | None:
    if timestamp_nanos is None:
        return None
    for partition in EXPECTED_PARTITIONS:
        start, end = PARTITION_WINDOWS[partition]
        if start <= timestamp_nanos < end:
            return partition
    return None


def _candidate_key(event: dict[str, Any]) -> tuple[int, str, str]:
    return (
        int(event["timestamp_nanos"]),
        str(event["event_uuid"]),
        str(event["canonical_record_sha256"]),
    )


def parse_natural_archives(
    archive_paths: Iterable[Path],
    *,
    source_class: str,
) -> dict[str, Any]:
    if source_class != NATURAL_SOURCE_CLASS:
        raise TO1ContractError("SYNTHETIC_INPUT_FORBIDDEN", "$.source_class")
    paths = [Path(path) for path in archive_paths]
    if len(paths) != 3:
        raise TO1ContractError("SHARED_RAW_ARCHIVE_SET_MISMATCH", "$.archive_paths")
    if len({path.resolve() for path in paths}) != 3:
        raise TO1ContractError("DUPLICATE_SHARED_RAW_ARCHIVE", "$.archive_paths")

    counts = {partition: 0 for partition in EXPECTED_PARTITIONS}
    minima: dict[str, dict[str, Any]] = {}
    record_type_counts: dict[str, int] = {}
    archive_rows: list[dict[str, Any]] = []
    natural_records_parsed = 0
    event_records_parsed = 0
    events_outside_registered_windows = 0
    member_count = 0

    for archive_path in paths:
        if not archive_path.is_file():
            raise TO1ContractError("NATURAL_ARCHIVE_MISSING", str(archive_path))
        archive_member_count = 0
        archive_records = 0
        with tarfile.open(archive_path, "r:gz") as archive:
            for member in archive:
                if not member.isfile():
                    continue
                member_count += 1
                archive_member_count += 1
                extracted = archive.extractfile(member)
                if extracted is None:
                    raise TO1ContractError("NATURAL_MEMBER_UNREADABLE", member.name)
                for line_number, raw_line in enumerate(extracted, start=1):
                    if not raw_line.strip():
                        continue
                    try:
                        record = json.loads(raw_line)
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise TO1ContractError(
                            "MALFORMED_NATURAL_JSON",
                            f"{archive_path.name}:{member.name}:{line_number}",
                        ) from exc
                    natural_records_parsed += 1
                    archive_records += 1
                    typed = _record_type_and_payload(record)
                    record_type = typed[0] if typed is not None else "UNRECOGNIZED"
                    record_type_counts[record_type] = record_type_counts.get(record_type, 0) + 1
                    event = _event_from_record(record)
                    if event is None:
                        continue
                    event_records_parsed += 1
                    partition = _partition_for_timestamp(event["timestamp_nanos"])
                    if partition is None:
                        events_outside_registered_windows += 1
                        continue
                    if not event["eligible"]:
                        continue
                    counts[partition] += 1
                    incumbent = minima.get(partition)
                    if incumbent is None or _candidate_key(event) < _candidate_key(incumbent):
                        minima[partition] = event
        archive_rows.append(
            {
                "archive_path": archive_path.as_posix(),
                "member_count": archive_member_count,
                "natural_records_parsed": archive_records,
            }
        )

    missing = [partition for partition in EXPECTED_PARTITIONS if counts[partition] == 0]
    if missing:
        raise TO1ContractError(
            "NO_ELIGIBLE_EVENT_IN_REGISTERED_PARTITION", f"$.{missing[0]}"
        )
    return {
        "source_class": source_class,
        "unit_id": UNIT_ID,
        "capture_id": CAPTURE_ID,
        "member_graph_partitions": list(EXPECTED_PARTITIONS),
        "archive_count": len(paths),
        "member_count": member_count,
        "natural_records_parsed": natural_records_parsed,
        "event_records_parsed": event_records_parsed,
        "events_outside_registered_windows": events_outside_registered_windows,
        "record_type_counts": dict(sorted(record_type_counts.items())),
        "eligible_event_count_by_partition": counts,
        "canonical_events_by_partition": {
            partition: minima[partition] for partition in EXPECTED_PARTITIONS
        },
        "archive_rows": archive_rows,
        "full_registered_unit_streamed": True,
        "subset_shopping": False,
        "status": "PASS_NATURAL_RECORDS_PARSED",
    }


def build_reconstruction_outputs(parsed: dict[str, Any]) -> dict[str, Any]:
    validate_unit_membership(parsed.get("member_graph_partitions", []))
    if parsed.get("natural_records_parsed", 0) <= 0:
        raise TO1ContractError("NO_NATURAL_RECORDS_PARSED")
    events = parsed.get("canonical_events_by_partition")
    if not isinstance(events, dict):
        raise TO1ContractError("CANONICAL_EVENT_SET_MISSING")
    partition_outputs: dict[str, dict[str, Any]] = {}
    for partition in EXPECTED_PARTITIONS:
        event = events.get(partition)
        if not isinstance(event, dict) or not event.get("eligible"):
            raise TO1ContractError("CANONICAL_EVENT_MISSING", f"$.{partition}")
        edge = {
            "event_uuid": event["event_uuid"],
            "subject_uuid": event["subject_uuid"],
            "object_uuid": event["object_uuid"],
            "event_type": event["event_type"],
            "timestamp_nanos": event["timestamp_nanos"],
        }
        body = {
            "unit_id": UNIT_ID,
            "capture_id": CAPTURE_ID,
            "member_graph_partition": partition,
            "canonical_entity_uuid": event["subject_uuid"],
            "canonical_event_uuid": event["event_uuid"],
            "selected_subgraph": {
                "nodes": [event["subject_uuid"], event["object_uuid"]],
                "edges": [edge],
            },
            "entry_claims": [
                {"identity": event["subject_uuid"], "basis": "DIRECT_EVENT_SUBJECT"}
            ],
            "impact_claims": [
                {"identity": event["object_uuid"], "basis": "DIRECT_EVENT_OBJECT"}
            ],
            "ordered_trace_steps": [
                {
                    "step_index": 0,
                    "source_identity": event["subject_uuid"],
                    "target_identity": event["object_uuid"],
                    "event_identity": event["event_uuid"],
                    "event_type": event["event_type"],
                    "timestamp_nanos": event["timestamp_nanos"],
                }
            ],
            "track_o_status": "NATURAL_DIRECT_DEPENDENCY_RECONSTRUCTED",
        }
        row = dict(body)
        row["output_seal"] = sha256_value(body)
        partition_outputs[partition] = row
    semantic = {
        "work_order": WORK_ORDER,
        "system_id": SYSTEM_ID,
        "unit_id": UNIT_ID,
        "capture_id": CAPTURE_ID,
        "member_graph_partitions": list(EXPECTED_PARTITIONS),
        "natural_records_parsed": parsed["natural_records_parsed"],
        "event_records_parsed": parsed["event_records_parsed"],
        "eligible_event_count_by_partition": parsed["eligible_event_count_by_partition"],
        "partition_outputs": partition_outputs,
        "op1_gt_items_consumed": [],
        "track_o_natural_runtime_executable": True,
        "track_o_natural_e2e_qualified": True,
        "status": "SEALED_FULL_NB1_UNIT",
    }
    result = dict(semantic)
    result["semantic_output_sha256"] = sha256_value(semantic)
    return result

