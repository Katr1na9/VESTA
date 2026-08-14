from __future__ import annotations

from .canonical_json import canonical_sha256


def _compiled_object_refs(ht2_execution: dict) -> dict:
    """Return deterministic identities for whatever HT2 actually produced."""
    output = ht2_execution.get("output")
    if output is None:
        return {
            "status": "ABSENT_NO_HT2_OUTPUT",
            "output_sha256": None,
            "compiled_object_ids": [],
            "compiled_object_hashes": [],
        }

    objects: list[dict] = []
    for key in (
        "compiled_slots",
        "compiled_hypotheses",
        "pairwise_relations",
        "competition_sets",
    ):
        value = output.get(key, []) if isinstance(output, dict) else []
        if isinstance(value, list):
            objects.extend(row for row in value if isinstance(row, dict))

    object_ids = []
    for row in objects:
        identity = next(
            (
                row.get(key)
                for key in (
                    "object_id",
                    "slot_id",
                    "hypothesis_id",
                    "relation_id",
                    "competition_set_id",
                )
                if row.get(key) is not None
            ),
            None,
        )
        object_ids.append(identity)

    return {
        "status": "PRESENT",
        "output_sha256": canonical_sha256(output),
        "compiled_object_ids": object_ids,
        "compiled_object_hashes": [canonical_sha256(row) for row in objects],
    }


def build_lineage(execution: dict) -> dict:
    """Build an explicit, exact raw-to-HT2 lineage without fuzzy matching.

    A rejected HT2 invocation is still a complete lineage to the rejection
    boundary. It must not be represented by fabricated compiled objects.
    """
    ht2_execution = execution["ht2_execution"]
    special = execution.get("special_action_execution") or {}
    c1 = execution.get("c1_execution") or {}
    track_f = execution.get("track_f_execution") or {}
    compiled = _compiled_object_refs(ht2_execution)

    chain = {
        "fixture_input_sha256": execution["fixture_input_sha256"],
        "track_f_stage_hashes": execution.get("track_f_stage_hashes")
        or track_f.get("r2_stage_hashes", {}),
        "original_f6_batch_sha256": execution["original_f6_batch_sha256"],
        "c1_alignment_identity": {
            "alignment_status": c1.get("alignment_status"),
            "source_f6_batch_sha256": c1.get("source_f6_batch_sha256"),
            "derived_batch_sha256": c1.get("derived_batch_sha256"),
        },
        "derived_canonical_ht2_request_sha256": execution[
            "derived_canonical_ht2_request_sha256"
        ],
        "special_mutant_sha256": special.get("mutant_sha256"),
        "ht2_invocation_identity": {
            "invocation_status": ht2_execution.get("invocation_status"),
            "input_sha256": ht2_execution.get("input_sha256")
            or execution["derived_canonical_ht2_request_sha256"],
            "result_sha256": ht2_execution.get("result_sha256")
            or canonical_sha256(ht2_execution),
            "error_code": ht2_execution.get("error_code"),
            "field_path": ht2_execution.get("field_path"),
        },
        "compiled_objects": compiled,
        "fixture_level_f7_record": {
            "status": "PENDING_POST_VALIDATION"
            if ht2_execution.get("invocation_status") == "OUTPUT"
            else "ABSENT_HT2_REJECTED",
            "sha256": None,
        },
    }

    required = (
        chain["fixture_input_sha256"],
        chain["original_f6_batch_sha256"],
        chain["derived_canonical_ht2_request_sha256"],
        chain["ht2_invocation_identity"]["input_sha256"],
        chain["ht2_invocation_identity"]["result_sha256"],
    )
    complete = all(isinstance(value, str) and value for value in required)
    if ht2_execution.get("invocation_status") not in {"OUTPUT", "REJECTED"}:
        complete = False

    return {
        "status": "COMPLETE" if complete else "INCOMPLETE",
        "raw_to_compiled_lineage_complete": complete,
        "fuzzy_identity_resolution": False,
        "identity_method": "EXACT_HASH_AND_REGISTERED_OBJECT_ID",
        "chain": chain,
        "lineage_sha256": canonical_sha256(chain),
    }
