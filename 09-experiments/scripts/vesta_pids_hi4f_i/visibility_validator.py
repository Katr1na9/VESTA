from __future__ import annotations

import copy

from .canonical_json import canonical_sha256
from .constants import HI4F_CHARTER_PACKAGE_SHA256, HT2_STACK_MANIFEST_SHA256, INPUT_TOP_LEVEL_FIELDS, SYSTEM_ID
from .error_codes import ContractError
from .graph_contract import validate_graph


FORBIDDEN_KEY_TOKENS = ("ground_truth", "attack_label", "known_attack", "evaluator", "track_n", "u5_record", "favorable_path", "y_true", "malicious", "benign")
EXPLICIT_FALSE_VISIBILITY_KEYS = {"ground_truth_visible", "evaluator_output_visible", "track_n_private_state_visible"}
DETECTOR_REQUIRED = ("batch_id", "model_id", "artifact_id", "anomaly_scores", "frozen_seeds", "frozen_POIs")


def _scan_forbidden(value, path="$", *, top_level=False):
    if isinstance(value, dict):
        for key, child in value.items():
            token = str(key).lower().replace(" ", "_")
            if any(forbidden in token for forbidden in FORBIDDEN_KEY_TOKENS):
                if token in EXPLICIT_FALSE_VISIBILITY_KEYS and child is False:
                    continue
                raise ContractError("FORBIDDEN_INPUT_FIELD", f"{path}.{key}")
            _scan_forbidden(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _scan_forbidden(child, f"{path}[{index}]")


def validate_track_f_input(raw_input: dict, *, visibility_contract: dict, allowed_input_registry: dict, forbidden_input_registry: dict) -> dict:
    if not isinstance(raw_input, dict):
        raise ContractError("INVALID_INPUT_OBJECT")
    missing = INPUT_TOP_LEVEL_FIELDS - set(raw_input)
    unknown = set(raw_input) - INPUT_TOP_LEVEL_FIELDS
    if missing:
        raise ContractError("MISSING_REQUIRED_INPUT_FIELD", detail=",".join(sorted(missing)))
    if unknown:
        raise ContractError("REJECT_UNKNOWN_INPUT_FIELD", detail=",".join(sorted(unknown)))
    if raw_input["system_id"] != SYSTEM_ID:
        raise ContractError("INVALID_SYSTEM_ID", "$.system_id")
    provenance = raw_input["input_provenance"]
    if provenance.get("source_type") not in {"SYNTHETIC", "SOURCE_CONTRACT_FIXTURE"} or any(provenance.get(key) is not False for key in ("natural_data", "cadets_e3", "ground_truth", "u5")):
        raise ContractError("INVALID_INPUT_PROVENANCE", "$.input_provenance")
    visible = raw_input["visibility_contract"]
    if visible != visibility_contract or any(visible.get(key) is not False for key in ("ground_truth_visible", "evaluator_output_visible", "track_n_private_state_visible")):
        raise ContractError("INVALID_VISIBILITY_CONTRACT", "$.visibility_contract")
    hashes = raw_input["charter_hashes"]
    if hashes.get("hi4f_charter_package_hash") != HI4F_CHARTER_PACKAGE_SHA256 or hashes.get("ht2_stack_manifest_hash") != HT2_STACK_MANIFEST_SHA256:
        raise ContractError("CHARTER_HASH_MISMATCH", "$.charter_hashes")
    _scan_forbidden({k: v for k, v in raw_input.items() if k != "input_provenance"})
    validate_graph(raw_input["evidence_graph"])
    detector = raw_input["detector_artifacts"]
    absent = [field for field in DETECTOR_REQUIRED if field not in detector]
    if absent:
        return {"status": "INPUT_BLOCKED_MISSING_REQUIRED_SHARED_INPUT", "missing_shared_input_fields": absent, "sealed_input": None, "validated_input_sha256": None}
    sealed = copy.deepcopy(raw_input)
    for name in ("nodes", "edges", "events"):
        sealed["evidence_graph"][name] = sorted(sealed["evidence_graph"][name], key=lambda row: str(row["identity"]))
    sealed["evidence_graph"]["identity_alias_map"] = dict(sorted(sealed["evidence_graph"]["identity_alias_map"].items()))
    for name in ("anomaly_scores", "frozen_seeds", "frozen_POIs"):
        sealed["detector_artifacts"][name] = sorted(sealed["detector_artifacts"][name], key=lambda row: (str(row.get("identity", "")), str(row.get("source_artifact_id", ""))))
    return {"status": "INPUT_VALIDATED", "missing_shared_input_fields": [], "sealed_input": sealed, "validated_input_sha256": canonical_sha256(sealed), "allowed_input_registry": allowed_input_registry, "forbidden_input_registry": forbidden_input_registry}

