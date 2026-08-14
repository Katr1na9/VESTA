from __future__ import annotations

from .canonical_json import canonical_sha256
from .error_codes import ContractError


def instantiate_focal_triggers(validated_input: dict, *, trigger_rules: dict) -> list[dict]:
    if validated_input.get("status") != "INPUT_VALIDATED" or not validated_input.get("sealed_input"):
        raise ContractError("INVALID_VISIBILITY_INPUT")
    sealed = validated_input["sealed_input"]
    detector = sealed["detector_artifacts"]
    shared = sealed["shared_reconstruction_input"]
    sources = []
    for source_kind, records in (("FROZEN_SEED", detector["frozen_seeds"]), ("FROZEN_POI", detector["frozen_POIs"])):
        for record in records:
            sources.append((source_kind, record))
    triggers = []
    for source_kind, record in sorted(sources, key=lambda pair: (str(pair[1].get("identity", "")), str(pair[1].get("source_artifact_id", "")), pair[0])):
        if "identity" not in record or "source_artifact_id" not in record:
            raise ContractError("MISSING_FOCAL_IDENTITY")
        question_types = sorted(set(record.get("question_types", ["CAUSAL_ROUTE"])))
        trigger = {
            "trigger_id": f"trigger-{canonical_sha256([source_kind, record['source_artifact_id'], record['identity']])[:16]}",
            "trigger_type": "FROZEN_SEED_OR_POI",
            "source_artifact_id": record["source_artifact_id"],
            "focal_object_type": record.get("object_type", "EXPLICIT_GRAPH_IDENTITY"),
            "focal_object_id": record["identity"],
            "focal_event_id": record.get("event_id"),
            "scope_id": shared["scope_id"],
            "time_scope": shared["time_scope"],
            "boundary_scope": shared["boundary_scope"],
            "visibility_contract_id": sealed["visibility_contract"]["visibility_contract_id"],
            "source_identity_lineage": {"source_identity": record["identity"], "mapping_status": "UNRESOLVED_UNTIL_GRAPH_INDEX", "recomputable": True},
            "question_types": question_types,
        }
        trigger["canonical_trigger_hash"] = canonical_sha256(trigger)
        triggers.append(trigger)
    return sorted(triggers, key=lambda row: (row["focal_object_id"], row["source_artifact_id"], row["canonical_trigger_hash"]))

