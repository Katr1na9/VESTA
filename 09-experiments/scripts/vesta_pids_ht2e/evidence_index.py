from __future__ import annotations

from typing import Any

from .result_types import HT2ContractError

REQUIRED_EVIDENCE_INDEX_FIELDS = (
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
)


def validate_evidence_index(index: dict[str, Any]) -> dict[str, Any]:
    missing = [field for field in REQUIRED_EVIDENCE_INDEX_FIELDS if field not in index]
    if missing:
        raise HT2ContractError("INVALID_EVIDENCE_INDEX", f"$.evidence_index.{missing[0]}")
    if index["synthetic_or_contract_only"] is not True:
        raise HT2ContractError("NATURAL_DATA_PROVENANCE_FORBIDDEN", "$.evidence_index.synthetic_or_contract_only")
    for field in ("node_ids", "edge_ids", "event_ids"):
        if not isinstance(index[field], list):
            raise HT2ContractError("INVALID_EVIDENCE_INDEX", f"$.evidence_index.{field}")
    if not isinstance(index["identity_alias_map"], dict):
        raise HT2ContractError("INVALID_EVIDENCE_INDEX", "$.evidence_index.identity_alias_map")
    return index


def resolve_identity(identity: Any, index: dict[str, Any]) -> tuple[Any, bool]:
    aliases = index.get("identity_alias_map", {})
    if identity in aliases:
        return aliases[identity], True
    return identity, False


def identity_exists(identity: Any, index: dict[str, Any]) -> bool:
    resolved, _ = resolve_identity(identity, index)
    universe = set(index.get("node_ids", [])) | set(index.get("edge_ids", [])) | set(index.get("event_ids", []))
    return resolved in universe
