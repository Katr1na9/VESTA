from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable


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

SHARED_STAGE = "S0_SHARED_RECONSTRUCTION_SURFACE"
STAGE_RANK = {
    SHARED_STAGE: 0,
    "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION": 1,
    "S2_IN_RECONSTRUCTION_DEPIMPACT_MAIN_ENTRY": 2,
    "S3_POST_TRACE_OUTPUT_GENERATION": 3,
}

OP1_GT_ITEM_AUTHORITY = {
    "GT_VISIBILITY_ITEM_01": {
        "stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
        "fields": {
            "ground_truth_nids",
            "ground_truth_paths",
            "uuid_to_node_id",
        },
    },
    "GT_VISIBILITY_ITEM_02": {
        "stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
        "fields": {"t_to_node", "tw_to_malicious_nodes"},
    },
    "GT_VISIBILITY_ITEM_03": {
        "stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
        "fields": {"result_y_true", "evaluation_results_y_true"},
    },
    "GT_VISIBILITY_ITEM_04": {
        "stage": "S2_IN_RECONSTRUCTION_DEPIMPACT_MAIN_ENTRY",
        "fields": {"ground_truth_nids"},
    },
    "GT_VISIBILITY_ITEM_05": {
        "stage": "S3_POST_TRACE_OUTPUT_GENERATION",
        "fields": {
            "poi_tp_or_fp",
            "traced_node_tps",
            "traced_node_fps",
            "visualization_node_gt_label",
            "post_trace_classifier_metrics",
        },
    },
}

FORBIDDEN_SOURCE_KEYS = {
    "expected_result",
    "expected_results",
    "evaluator_output",
    "future_ht2_output",
    "study_a_expectation_registry",
}


@dataclass(frozen=True)
class OP2ContractError(ValueError):
    code: str
    path: str

    def __str__(self) -> str:
        return f"{self.code}: {self.path}"


def _require_mapping(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise OP2ContractError("INVALID_SHARED_OBSERVABLE", path)
    return value


def _require_list(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise OP2ContractError("INVALID_SHARED_OBSERVABLE", path)
    return value


def _require_present(mapping: dict[str, Any], key: str, path: str) -> Any:
    if key not in mapping:
        raise OP2ContractError("MISSING_SHARED_OBSERVABLE_FIELD", f"{path}.{key}")
    return mapping[key]


def _identity(row: dict[str, Any], path: str) -> str:
    value = _require_present(row, "identity", path)
    if not isinstance(value, str) or not value:
        raise OP2ContractError("INVALID_IDENTITY", f"{path}.identity")
    return value


def _unique_rows(rows: Iterable[Any], path: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw in enumerate(rows):
        row = _require_mapping(raw, f"{path}[{index}]")
        identity = _identity(row, f"{path}[{index}]")
        if identity in seen:
            raise OP2ContractError("DUPLICATE_IDENTITY", f"{path}[{index}].identity")
        seen.add(identity)
        normalized.append(row)
    return sorted(normalized, key=lambda item: item["identity"])


def validate_gt_bindings(
    bindings: list[dict[str, Any]] | None,
    *,
    materialization_stage: str = SHARED_STAGE,
) -> list[dict[str, Any]]:
    """Validate optional OP1-parity bindings without reading their values.

    OP2's sealed J01 materialization passes an empty list.  This validator exists
    to freeze fail-closed stage/parity behavior for future Track O bundles.
    """

    if materialization_stage not in STAGE_RANK:
        raise OP2ContractError("UNKNOWN_MATERIALIZATION_STAGE", "$.materialization_stage")
    normalized: list[dict[str, Any]] = []
    for index, raw in enumerate(bindings or []):
        binding = _require_mapping(raw, f"$.op1_gt_bindings[{index}]")
        item_id = _require_present(binding, "item_id", f"$.op1_gt_bindings[{index}]")
        field = _require_present(binding, "field", f"$.op1_gt_bindings[{index}]")
        if item_id not in OP1_GT_ITEM_AUTHORITY:
            raise OP2ContractError("GT_PARITY_EXCESS_ITEM", f"$.op1_gt_bindings[{index}].item_id")
        authority = OP1_GT_ITEM_AUTHORITY[item_id]
        if field not in authority["fields"]:
            raise OP2ContractError("GT_PARITY_EXCESS_FIELD", f"$.op1_gt_bindings[{index}].field")
        if STAGE_RANK[materialization_stage] < STAGE_RANK[authority["stage"]]:
            raise OP2ContractError("GT_STAGE_EARLY_EXPOSURE", f"$.op1_gt_bindings[{index}]")
        normalized.append(
            {
                "item_id": item_id,
                "field": field,
                "first_legal_stage": authority["stage"],
                "bound_at_stage": materialization_stage,
            }
        )
    return sorted(normalized, key=lambda row: (row["item_id"], row["field"]))


def _set_record(target: dict[str, Any], identity: str, value: Any, path: str) -> None:
    if identity in target and target[identity] != value:
        raise OP2ContractError("CONFLICTING_IDENTITY_RECORD", path)
    target[identity] = value


def materialize_evidence_index(
    shared_input: dict[str, Any],
    *,
    op1_gt_bindings: list[dict[str, Any]] | None = None,
    materialization_stage: str = SHARED_STAGE,
) -> dict[str, Any]:
    """Materialize HT2's 11-field index from sealed shared observables only."""

    root = _require_mapping(shared_input, "$")
    forbidden = sorted(FORBIDDEN_SOURCE_KEYS.intersection(root))
    if forbidden:
        raise OP2ContractError("FORBIDDEN_SOURCE_PRESENT", f"$.{forbidden[0]}")

    # The evidence index is a pre-trace object.  No OP1 GT item is legally or
    # scientifically required for the J01 construction.
    validated_bindings = validate_gt_bindings(
        op1_gt_bindings, materialization_stage=materialization_stage
    )
    if validated_bindings:
        raise OP2ContractError("GT_BINDING_NOT_REQUIRED_FOR_EVIDENCE_INDEX", "$.op1_gt_bindings")

    provenance = _require_mapping(
        _require_present(root, "input_provenance", "$"), "$.input_provenance"
    )
    if provenance.get("source_type") != "SYNTHETIC":
        raise OP2ContractError("NON_SYNTHETIC_SOURCE_FORBIDDEN", "$.input_provenance.source_type")
    if provenance.get("natural_data") is not False:
        raise OP2ContractError("NATURAL_DATA_PROVENANCE_FORBIDDEN", "$.input_provenance.natural_data")
    if provenance.get("ground_truth") is not False:
        raise OP2ContractError("GT_IN_SHARED_OBSERVABLE_FORBIDDEN", "$.input_provenance.ground_truth")

    graph = _require_mapping(
        _require_present(root, "evidence_graph", "$"), "$.evidence_graph"
    )
    visibility = _require_mapping(
        _require_present(root, "visibility_contract", "$"), "$.visibility_contract"
    )
    nodes = _unique_rows(
        _require_list(_require_present(graph, "nodes", "$.evidence_graph"), "$.evidence_graph.nodes"),
        "$.evidence_graph.nodes",
    )
    edges = _unique_rows(
        _require_list(_require_present(graph, "edges", "$.evidence_graph"), "$.evidence_graph.edges"),
        "$.evidence_graph.edges",
    )
    events = _unique_rows(
        _require_list(_require_present(graph, "events", "$.evidence_graph"), "$.evidence_graph.events"),
        "$.evidence_graph.events",
    )

    node_ids = [row["identity"] for row in nodes]
    edge_ids = [row["identity"] for row in edges]
    event_ids = {row["identity"] for row in events}
    node_universe = set(node_ids)

    timestamps: dict[str, Any] = {}
    event_types: dict[str, Any] = {}
    identity_records: dict[str, Any] = {}

    for index, row in enumerate(nodes):
        identity = row["identity"]
        timestamp = _require_present(row, "timestamp", f"$.evidence_graph.nodes[{index}]")
        _set_record(timestamps, identity, timestamp, f"$.evidence_graph.nodes[{index}].timestamp")
        identity_records[identity] = {
            "host_id": row.get("host_id"),
            "object_type": row.get("object_type"),
            "process_id": row.get("process_id"),
        }

    for index, row in enumerate(edges):
        identity = row["identity"]
        source = _require_present(row, "source", f"$.evidence_graph.edges[{index}]")
        target = _require_present(row, "target", f"$.evidence_graph.edges[{index}]")
        if source not in node_universe or target not in node_universe:
            raise OP2ContractError("EDGE_ENDPOINT_NOT_MATERIALIZED", f"$.evidence_graph.edges[{index}]")
        event_id = _require_present(row, "event_id", f"$.evidence_graph.edges[{index}]")
        if not isinstance(event_id, str) or not event_id:
            raise OP2ContractError("INVALID_IDENTITY", f"$.evidence_graph.edges[{index}].event_id")
        event_ids.add(event_id)
        timestamp = _require_present(row, "timestamp", f"$.evidence_graph.edges[{index}]")
        event_type = _require_present(row, "event_type", f"$.evidence_graph.edges[{index}]")
        _set_record(timestamps, identity, timestamp, f"$.evidence_graph.edges[{index}].timestamp")
        _set_record(event_types, identity, event_type, f"$.evidence_graph.edges[{index}].event_type")
        identity_records[identity] = {
            "host_id": row.get("host_id"),
            "object_type": "EDGE",
            "process_id": row.get("process_id"),
            "source_id": source,
            "target_id": target,
        }

    for index, row in enumerate(events):
        identity = row["identity"]
        timestamp = _require_present(row, "timestamp", f"$.evidence_graph.events[{index}]")
        event_type = _require_present(row, "event_type", f"$.evidence_graph.events[{index}]")
        _set_record(timestamps, identity, timestamp, f"$.evidence_graph.events[{index}].timestamp")
        _set_record(event_types, identity, event_type, f"$.evidence_graph.events[{index}].event_type")

    aliases = _require_mapping(
        _require_present(graph, "identity_alias_map", "$.evidence_graph"),
        "$.evidence_graph.identity_alias_map",
    )
    evidence_graph_id = _require_present(graph, "evidence_graph_id", "$.evidence_graph")
    manifest_hash = _require_present(graph, "manifest_hash", "$.evidence_graph")
    visibility_contract_id = _require_present(
        visibility, "visibility_contract_id", "$.visibility_contract"
    )

    return {
        "evidence_graph_id": evidence_graph_id,
        "node_ids": sorted(node_ids),
        "edge_ids": sorted(edge_ids),
        "event_ids": sorted(event_ids),
        "identity_alias_map": {key: aliases[key] for key in sorted(aliases)},
        "timestamp_records": {key: timestamps[key] for key in sorted(timestamps)},
        "edge_event_types": {key: event_types[key] for key in sorted(event_types)},
        "host_process_file_identity_records": {
            key: identity_records[key] for key in sorted(identity_records)
        },
        "visibility_contract_id": visibility_contract_id,
        "manifest_hash": manifest_hash,
        "synthetic_or_contract_only": True,
    }
