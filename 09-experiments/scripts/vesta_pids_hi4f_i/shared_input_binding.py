from .error_codes import ContractError


REQUIRED_FIELDS = ("batch_id", "model_id", "artifact_id", "anomaly_scores", "frozen_seeds", "frozen_POIs")


def bind_shared_detector_artifacts(detector_artifacts: dict) -> dict:
    missing = [field for field in REQUIRED_FIELDS if field not in detector_artifacts]
    if missing:
        raise ContractError("BLOCKED_MISSING_REQUIRED_SHARED_INPUT", "$.detector_artifacts", ",".join(missing))
    return {
        "dependency_id": "D4",
        "official_gt_dependent_value": "stats['mcc'] / best_model_epoch",
        "track_f_shared_input_field": "DetectorArtifacts",
        "source_object_identity": detector_artifacts["artifact_id"],
        "mapping_rule_id": "HI4F-D4-SEALED-DETECTOR-ARTIFACT-EXACT",
        "mapping_status": "EXACT",
        "visibility_contract_id": "track-f-gt-blind-v0.1",
        "bound_fields": {field: detector_artifacts[field] for field in REQUIRED_FIELDS},
        "fallback_used": False,
    }

