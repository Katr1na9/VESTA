"""Standalone CDM18 archive parser and bounded alternative enumerator."""
from __future__ import annotations

import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def value_sha256(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def scalar(value: Any) -> Any:
    current = value
    while isinstance(current, dict) and len(current) == 1:
        current = next(iter(current.values()))
    return current


def uuid_text(value: Any) -> str | None:
    current = scalar(value)
    if not isinstance(current, str) or not current.strip():
        return None
    return current.strip().upper()


def _invalid_cells(units: list[dict[str, Any]], label: str, reason: str) -> list[dict[str, Any]]:
    return [
        {"unit_id": unit["unit_id"], "alternative_id": alt, "label": label,
         "label_ceiling": "EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY", "reason": reason,
         "canonical_witness": None, "exhaustive_receipt": None}
        for unit in units for alt in unit["definition"]["alternative_family"]
    ]


def _event_order(edge: dict[str, Any]) -> tuple[int, str]:
    return int(edge["timestamp_nanos"]), str(edge["event_uuid"])


def evaluate_archive(archive: Path, units: list[dict[str, Any]], required_members: list[str],
                     time_start: int, time_end: int, expected_sha256: str | None) -> dict[str, Any]:
    """Exhaustively evaluate the two frozen predicates over one raw archive."""
    counters: Counter[str] = Counter()
    members_seen: list[str] = []
    member_receipts: list[dict[str, Any]] = []
    seeds = {str(u["definition"]["seed_entity_uuid"]).upper() for u in units}
    terminals = {str(u["definition"]["terminal_entity_uuid"]).upper() for u in units}
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    incoming: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_events: dict[str, tuple[Any, ...]] = {}
    fatal: str | None = None
    actual_sha = file_sha256(archive)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        fatal = "ARCHIVE_SHA256_MISMATCH"
    if fatal is None:
        try:
            with tarfile.open(archive, mode="r|gz") as bundle:
                for member in bundle:
                    if not member.isfile():
                        continue
                    members_seen.append(member.name)
                    source = bundle.extractfile(member)
                    if source is None:
                        fatal = f"MEMBER_UNREADABLE:{member.name}"; break
                    member_offset = 0
                    member_records = 0
                    for line_number, raw in enumerate(source, start=1):
                        start_offset = member_offset
                        member_offset += len(raw)
                        if not raw.strip():
                            counters["blank_records"] += 1
                            continue
                        counters["raw_records_seen"] += 1
                        member_records += 1
                        try:
                            payload = json.loads(raw.rstrip().rstrip(b","))
                            datum = payload["datum"]
                            if not isinstance(datum, dict) or len(datum) != 1:
                                raise ValueError("DATUM_NOT_SINGLETON")
                            record_name, record = next(iter(datum.items()))
                        except Exception as exc:
                            fatal = f"RECORD_PARSE_OR_DATUM_ERROR:{member.name}:{line_number}:{type(exc).__name__}"; break
                        if record_name.split(".")[-1] != "Event":
                            counters["non_event_records"] += 1
                            continue
                        counters["event_records"] += 1
                        try:
                            event_uuid = uuid_text(record.get("uuid"))
                            event_type = scalar(record.get("type"))
                            timestamp_nanos = int(scalar(record.get("timestampNanos")))
                            if event_uuid is None or not isinstance(event_type, str) or not event_type.strip():
                                raise ValueError("REQUIRED_EVENT_FIELD_INVALID")
                        except Exception as exc:
                            fatal = f"EVENT_REQUIRED_FIELD_ERROR:{member.name}:{line_number}:{type(exc).__name__}"; break
                        if not time_start <= timestamp_nanos <= time_end:
                            counters["events_outside_window"] += 1
                            continue
                        counters["events_inside_window"] += 1
                        source_uuid = uuid_text(record.get("subject"))
                        destination_uuid = uuid_text(record.get("predicateObject"))
                        if source_uuid is None or destination_uuid is None:
                            counters["predicate_ineligible_missing_endpoint"] += 1
                            continue
                        locator = {"archive_member": member.name, "member_line_number": line_number,
                                   "member_byte_offset": start_offset}
                        edge = {"event_uuid": event_uuid, "source_entity_uuid": source_uuid,
                                "destination_entity_uuid": destination_uuid, "event_type": event_type.strip(),
                                "timestamp_nanos": timestamp_nanos, "raw_locator": locator}
                        fingerprint = (source_uuid, destination_uuid, event_type.strip(), timestamp_nanos)
                        if event_uuid in seen_events:
                            if seen_events[event_uuid] != fingerprint:
                                fatal = f"CONFLICTING_DUPLICATE_EVENT_UUID:{event_uuid}"; break
                            counters["exact_duplicate_event"] += 1
                            continue
                        seen_events[event_uuid] = fingerprint
                        if source_uuid in seeds:
                            outgoing[source_uuid].append(edge)
                        if destination_uuid in terminals:
                            incoming[destination_uuid].append(edge)
                    member_receipts.append({"archive_member": member.name, "uncompressed_bytes_read": member_offset,
                                            "nonblank_records_read": member_records, "member_completed": fatal is None})
                    if fatal is not None:
                        break
        except Exception as exc:
            fatal = f"ARCHIVE_STREAM_ERROR:{type(exc).__name__}:{exc}"
    if fatal is None and members_seen != required_members:
        fatal = "REQUIRED_MEMBER_SEQUENCE_MISMATCH"
    ledger = {"archive_sha256": actual_sha, "required_members": required_members,
              "members_seen": members_seen, "member_receipts": member_receipts,
              "counters": dict(sorted(counters.items())), "scan_complete": fatal is None,
              "fatal_error": fatal, "dropped_record_count": 0,
              "predicate_ineligible_records_are_not_dropped": True}
    if fatal is not None:
        return {"cells": _invalid_cells(units, "INVALID", fatal), "ledger": ledger}
    for edges in list(outgoing.values()) + list(incoming.values()):
        edges.sort(key=lambda row: (_event_order(row), row["source_entity_uuid"], row["destination_entity_uuid"]))
    cells = []
    for unit in units:
        definition = unit["definition"]
        seed = str(definition["seed_entity_uuid"]).upper()
        terminal = str(definition["terminal_entity_uuid"]).upper()
        anchor = str(definition["anchor_event_uuid"]).upper()
        direct = sorted((edge for edge in outgoing.get(seed, [])
                         if edge["destination_entity_uuid"] == terminal and edge["event_uuid"] != anchor),
                        key=lambda row: row["event_uuid"])
        incoming_by_source: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for edge in incoming.get(terminal, []):
            incoming_by_source[edge["source_entity_uuid"]].append(edge)
        paths = []
        for first in outgoing.get(seed, []):
            mediator = first["destination_entity_uuid"]
            if mediator in {seed, terminal}:
                continue
            for second in incoming_by_source.get(mediator, []):
                if first["event_uuid"] == second["event_uuid"] or _event_order(first) > _event_order(second):
                    continue
                paths.append({"mediator_entity_uuid": mediator, "first_event": first, "second_event": second})
        paths.sort(key=lambda row: (row["mediator_entity_uuid"], row["first_event"]["event_uuid"], row["second_event"]["event_uuid"]))
        values = {"ALT_OTHER_DIRECT_EVENT": direct, "ALT_VIA_ONE_INTERMEDIATE": paths}
        for alt in definition["alternative_family"]:
            witnesses = values[alt]
            witness = witnesses[0] if witnesses else None
            if alt == "ALT_OTHER_DIRECT_EVENT" and witness is not None:
                canonical = {"event_uuid": witness["event_uuid"], "source_entity_uuid": seed,
                             "terminal_entity_uuid": terminal, "event_type": witness["event_type"],
                             "timestamp_nanos": witness["timestamp_nanos"], "raw_locator": witness["raw_locator"]}
            elif alt == "ALT_VIA_ONE_INTERMEDIATE" and witness is not None:
                canonical = {"mediator_entity_uuid": witness["mediator_entity_uuid"],
                             "first_event": witness["first_event"], "second_event": witness["second_event"]}
            else:
                canonical = None
            receipt = None if canonical is not None else {
                "closure": "EXHAUSTIVE_NO_CANONICAL_WITNESS_IN_REGISTERED_WORLD",
                "archive_sha256": actual_sha, "query_definition_sha256": unit.get("definition_sha256"),
                "members_complete": True, "scan_complete": True,
                "outgoing_from_seed_count": len(outgoing.get(seed, [])),
                "incoming_to_terminal_count": len(incoming.get(terminal, [])),
                "candidate_witness_count": 0,
                "frontier_closure_sha256": value_sha256({
                    "outgoing": [(x["event_uuid"], x["destination_entity_uuid"], x["timestamp_nanos"]) for x in outgoing.get(seed, [])],
                    "incoming": [(x["event_uuid"], x["source_entity_uuid"], x["timestamp_nanos"]) for x in incoming.get(terminal, [])],
                    "alternative": alt})}
            cells.append({"unit_id": unit["unit_id"], "alternative_id": alt,
                          "label": "SAT" if canonical is not None else "UNSAT",
                          "label_ceiling": "EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY",
                          "canonical_witness_count": len(witnesses), "canonical_witness": canonical,
                          "exhaustive_receipt": receipt})
    return {"cells": cells, "ledger": ledger}
