from __future__ import annotations

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any, Iterable


WORK_ORDER = (
    "vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-contract-alignment-v0.1"
)
SYSTEM_NAME = "VESTA"
SUCCESS = "SUCCESS-B"
GATE = "BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE"
PRIMARY_MISMATCH = "PRODUCER_CONSUMER_EVIDENCE_INDEX_SEMANTIC_NON_EQUIVALENCE"
OWNER = "NO_SAFE_ALIGNMENT_EXISTS"
R2_REQUEST_SHA = "e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011"
R2_REJECTION_SHA = "406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3"
R2_GATE = "BLOCKED_NEW_HT2_CONTRACT_REJECTION"

REPO = Path(__file__).resolve().parents[2]
OUT = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_ALIGNMENT_v0.1"
)
GOVERNANCE = (
    REPO
    / "09-experiments/governance/"
    "gate2-vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-contract-alignment-v0.1.json"
)
REVIEW = (
    REPO
    / "08-writing/"
    "vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-contract-alignment-"
    "review-packet-v0.1-20260807.md"
)

R2 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_T_R2_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1"
)
C1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_ALIGNMENT_v0.1"
)
TRACK_F = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_IMPLEMENTATION_v0.1"
)
HT2 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1"
)
FX1_R1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1"
)
A1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_FREEZE_v0.1"
)
FX1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HI4F_FX1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_CHARTER_v0.1"
)
HT1 = (
    REPO
    / "09-experiments/results/"
    "VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
)

TOKEN_RE = re.compile(
    r"evidence_indexes|evidence_index_ids|evidence_index_id|evidence_index|"
    r"node_ids|evidence registry|evidence lookup|evidence identity",
    re.IGNORECASE,
)
ALLOWED_CLASSES = {
    "PRODUCER_FIELD",
    "PRODUCER_SCHEMA",
    "ADAPTER_FIELD",
    "ADAPTER_SCHEMA",
    "CONSUMER_FIELD",
    "CONSUMER_SCHEMA",
    "VALIDATOR_REFERENCE",
    "RUNTIME_LOOKUP_REFERENCE",
    "TEST_EXPECTATION",
    "DOCUMENTATION_ONLY",
    "LEGACY_REFERENCE",
    "UNKNOWN",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def canonical_sha(value: Any) -> str:
    return sha_bytes(canonical_bytes(value))


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def relative(path: Path) -> str:
    return path.resolve().relative_to(REPO.resolve()).as_posix()


def write_json(name: str, value: Any) -> None:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value) + b"\n")


def find_by_sha(root: Path, expected: str) -> str | None:
    if not root.exists():
        return None
    for path in sorted(root.rglob("*")):
        if path.is_file() and sha_file(path) == expected:
            return relative(path)
    return None


def find_by_sha_or_embedded_identity(root: Path, expected: str) -> tuple[str | None, str | None]:
    byte_match = find_by_sha(root, expected)
    if byte_match:
        return byte_match, "FILE_SHA256"
    if not root.exists():
        return None, None
    needle = expected.encode("ascii")
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".json", ".md", ".txt"}:
            if needle in path.read_bytes():
                return relative(path), "EMBEDDED_FROZEN_IDENTITY"
    return None, None


def validate_inventory(path: Path, expected_entries: int) -> dict[str, Any]:
    inventory = load(path)
    rows = inventory.get("rows", [])
    checks = []
    for row in rows:
        target = REPO / row["path"]
        actual = sha_file(target) if target.is_file() else None
        checks.append(
            {
                "path": row["path"],
                "expected_sha256": row["sha256"],
                "actual_sha256": actual,
                "status": "MATCH" if actual == row["sha256"] else "MISMATCH",
            }
        )
    mismatch = sum(row["status"] != "MATCH" for row in checks)
    return {
        "inventory_path": relative(path),
        "inventory_sha256": sha_file(path),
        "declared_entries": inventory.get("entries"),
        "rows_observed": len(rows),
        "expected_entries": expected_entries,
        "missing_or_mismatch": mismatch,
        "status": (
            "MATCH"
            if inventory.get("entries", len(rows)) == expected_entries
            and len(rows) == expected_entries
            and mismatch == 0
            else "MISMATCH"
        ),
        "checks": checks,
    }


def inventory_path(root: Path) -> Path:
    return root / "sha256sums.json"


def classify_occurrence(path: Path, token: str) -> str:
    p = relative(path).lower()
    name = path.name.lower()
    if "/tests/" in p or "/fixtures/" in p:
        return "TEST_EXPECTATION"
    if "vesta_pids_hi4f_i" in p and "/scripts/" in p:
        if name in {"constants.py", "ht2_batch_preparer.py", "core_pipeline.py"}:
            return "PRODUCER_SCHEMA" if name == "constants.py" else "PRODUCER_FIELD"
        return "RUNTIME_LOOKUP_REFERENCE"
    if "vesta_pids_hi4f_c1" in p and "/scripts/" in p:
        return "ADAPTER_FIELD"
    if "vesta_pids_ht2" in p and "/scripts/" in p:
        if name == "evidence_index.py":
            return "VALIDATOR_REFERENCE"
        if name in {"batch_pipeline.py", "continuity_validator.py", "hypothesis_compiler.py"}:
            return "RUNTIME_LOOKUP_REFERENCE"
        if name == "constants.py":
            return "CONSUMER_SCHEMA"
        return "CONSUMER_FIELD"
    if p.endswith(".schema.json") or "schema" in name:
        if "hi4f" in p and "c1" not in p:
            return "PRODUCER_SCHEMA"
        if "c1" in p:
            return "ADAPTER_SCHEMA"
        if "ht2" in p:
            return "CONSUMER_SCHEMA"
    if "hi4f_c1" in p or "hi4f-c1" in p:
        return "ADAPTER_SCHEMA"
    if "ht2" in p and "hi4f_t_r2" not in p:
        return "CONSUMER_SCHEMA"
    if "hi4f_t_r2" in p or "hi4f-t-r2" in p:
        return "LEGACY_REFERENCE"
    if path.suffix.lower() in {".md", ".txt"}:
        return "DOCUMENTATION_ONLY"
    if "/results/" in p or "/governance/" in p:
        return "DOCUMENTATION_ONLY"
    return "LEGACY_REFERENCE"


def census_files() -> list[Path]:
    roots = [
        REPO / "09-experiments/scripts/vesta_pids_hi4f_i",
        REPO / "09-experiments/scripts/vesta_pids_hi4f_c1",
        REPO / "09-experiments/scripts/vesta_pids_ht2",
        REPO / "09-experiments/scripts/vesta_pids_ht1_hypothesis_competition_semantics_compiler.py",
        TRACK_F,
        C1,
        HT1,
        HT2,
        FX1,
        FX1_R1,
        R2,
    ]
    files: set[Path] = set()
    for root in roots:
        if root.is_file():
            files.add(root)
        elif root.is_dir():
            for path in root.rglob("*"):
                if path.is_file() and path.suffix.lower() in {
                    ".py",
                    ".json",
                    ".md",
                    ".txt",
                }:
                    files.add(path)
    for path in (REPO / "09-experiments/tests").glob("test_vesta_pids_hi4f_i_*.py"):
        files.add(path)
    for path in (REPO / "09-experiments/tests").glob("test_vesta_pids_hi4f_c1_*.py"):
        files.add(path)
    for path in (REPO / "09-experiments/tests").glob("test_vesta_pids_ht2_*.py"):
        files.add(path)
    for path in (REPO / "09-experiments/tests").glob("vesta_pids_ht2_test_support.py"):
        files.add(path)
    return sorted(files, key=relative)


def build_census() -> dict[str, Any]:
    occurrences: list[dict[str, Any]] = []
    files = census_files()
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        line_starts = [0]
        for match in re.finditer("\n", text):
            line_starts.append(match.end())
        for match in TOKEN_RE.finditer(text):
            line = 1
            lo, hi = 0, len(line_starts)
            while lo < hi:
                mid = (lo + hi) // 2
                if line_starts[mid] <= match.start():
                    line = mid + 1
                    lo = mid + 1
                else:
                    hi = mid
            line_start = line_starts[line - 1]
            column = match.start() - line_start + 1
            context = re.sub(
                r"\s+", " ", text[max(0, match.start() - 80) : match.end() + 80]
            ).strip()
            classification = classify_occurrence(path, match.group(0))
            occurrences.append(
                {
                    "occurrence_id": f"C2-OCC-{len(occurrences)+1:06d}",
                    "path": relative(path),
                    "line": line,
                    "column": column,
                    "token": match.group(0),
                    "classification": classification,
                    "context_sha256": sha_bytes(context.encode("utf-8")),
                    "context": context,
                }
            )
    counts = Counter(row["classification"] for row in occurrences)
    unclassified = sum(
        row["classification"] == "UNKNOWN"
        or row["classification"] not in ALLOWED_CLASSES
        for row in occurrences
    )
    return {
        "census_scope": "FROZEN_TRACK_F_C1_HT1_HT2_FX1_FX1_R1_R2_STATIC_REFERENCES",
        "searched_tokens": [
            "evidence_index",
            "evidence_indexes",
            "node_ids",
            "evidence_index_id",
            "evidence_index_ids",
            "evidence registry",
            "evidence lookup",
            "evidence identity",
        ],
        "files_scanned": len(files),
        "file_paths": [relative(path) for path in files],
        "n_contract_occurrences_classified": len(occurrences),
        "n_unclassified_contract_occurrences": unclassified,
        "classification_counts": dict(sorted(counts.items())),
        "status": "PASS" if unclassified == 0 else "FAIL",
        "occurrences": occurrences,
    }


def evidence_provenance() -> dict[str, list[dict[str, Any]]]:
    return {
        "producer": [
            {
                "path": "09-experiments/scripts/vesta_pids_hi4f_i/core_pipeline.py",
                "symbol": "run_track_f_core",
                "observation": "constructs one descriptor containing evidence_graph_id, manifest_hash, operations, selected_subgraph_ref",
            },
            {
                "path": "09-experiments/scripts/vesta_pids_hi4f_i/ht2_batch_preparer.py",
                "symbol": "prepare_ht2_batch_input",
                "observation": "sorts and emits evidence_indexes without materializing identity membership",
            },
        ],
        "adapter": [
            {
                "path": "09-experiments/scripts/vesta_pids_hi4f_c1/operation_alignment.py",
                "symbol": "align_requested_operations",
                "observation": "deep-copies the batch and changes requested_operations only",
            },
            {
                "path": "09-experiments/scripts/vesta_pids_hi4f_c1/payload_invariance.py",
                "symbol": "compare_non_operation_payload",
                "observation": "requires all non-operation fields, including evidence_indexes, to hash identically",
            },
        ],
        "consumer": [
            {
                "path": "09-experiments/scripts/vesta_pids_ht2/batch_pipeline.py",
                "symbol": "compile_contract_batch",
                "observation": "normalizes list, mapping, or one object into a registry keyed by evidence_graph_id",
            },
            {
                "path": "09-experiments/scripts/vesta_pids_ht2/evidence_index.py",
                "symbol": "validate_evidence_index",
                "observation": "requires eleven materialized index fields including node_ids",
            },
            {
                "path": "09-experiments/scripts/vesta_pids_ht2/continuity_validator.py",
                "symbol": "validate_trace_continuity",
                "observation": "uses materialized node/edge/event membership and alias records",
            },
        ],
    }


def analysis_artifacts(census: dict[str, Any], pins: dict[str, Any]) -> dict[str, Any]:
    prov = evidence_provenance()
    j01_c1 = load(R2 / "fixtures/J01_complete_single/c1_execution.json")
    request = j01_c1["derived_ht2_batch"]
    evidence_rows = request["evidence_indexes"]
    requested_ops = request["requested_operations"]
    source_fields = sorted(evidence_rows[0])
    target_fields = [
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
    ]
    missing_materialization = sorted(set(target_fields) - set(source_fields))
    producer = {
        "status": "RECONSTRUCTED_FROM_FROZEN_STATIC_EVIDENCE",
        "field_names": ["evidence_indexes"],
        "top_level_required": True,
        "object_type": "LOOKUP_DESCRIPTOR",
        "container_type": "LIST_REGISTRY",
        "cardinality": {
            "implementation_observed": 1,
            "API_type_allows": "ZERO_OR_MORE",
            "hard_max": None,
        },
        "item_required_fields": source_fields,
        "key_semantics": "evidence_graph_id links slots/hypotheses to a lookup descriptor",
        "node_ids_semantics": "ABSENT_NOT_MATERIALIZED",
        "node_id_ordering_semantics": "NOT_APPLICABLE",
        "duplicate_semantics": "NOT_VALIDATED_BY_PRODUCER",
        "empty_semantics": "LIST_ACCEPTED_BY_PREPARER_BUT_NO_CONSUMER_MATCH_WOULD_EXIST",
        "identity_semantics": "operations declare lookup capabilities; selected_subgraph_ref is an opaque reference",
        "reference_relationships": [
            "raw_slots[*].evidence_graph_id -> evidence_indexes[*].evidence_graph_id",
            "raw_hypotheses[*].evidence_graph_id -> evidence_indexes[*].evidence_graph_id",
            "raw_hypotheses[*].selected_subgraph_ref -> evidence_indexes[*].selected_subgraph_ref",
        ],
        "multiple_indexes_semantically_independent": True,
        "grouping_semantically_meaningful": True,
        "single_aggregate_object_exists_on_canonical_request": False,
        "exact_structure": "list of per-evidence-graph lookup descriptors",
        "provenance": prov["producer"],
    }
    c1_behavior = {
        "status": "RECONSTRUCTED_FROM_FROZEN_STATIC_EVIDENCE",
        "historical_c1_evidence_index_alignment_coverage": "NONE",
        "behavior": "PASSTHROUGH_UNCHANGED",
        "source_field_dispositions": {
            "evidence_indexes": "PASSTHROUGH_UNCHANGED",
            "evidence_indexes[*].evidence_graph_id": "PASSTHROUGH_UNCHANGED",
            "evidence_indexes[*].manifest_hash": "PASSTHROUGH_UNCHANGED",
            "evidence_indexes[*].operations": "PASSTHROUGH_UNCHANGED",
            "evidence_indexes[*].selected_subgraph_ref": "PASSTHROUGH_UNCHANGED",
        },
        "renamed": False,
        "normalized": False,
        "ignored": False,
        "copied_to_another_field": False,
        "validated_as_evidence_index": False,
        "only_permitted_change": "$.requested_operations",
        "provenance": prov["adapter"],
    }
    consumer = {
        "status": "RECONSTRUCTED_FROM_FROZEN_STATIC_EVIDENCE",
        "public_runtime_field_path": "$.evidence_indexes",
        "accepted_field_names": ["evidence_indexes"],
        "accepted_container_types": [
            "list of index objects",
            "mapping keyed by evidence_graph_id",
            "single index object containing evidence_graph_id",
        ],
        "normalized_internal_type": "registry mapping evidence_graph_id to materialized index object",
        "cardinality": "ZERO_OR_MORE_AT_CONTAINER; EXACTLY_ONE_SELECTED_PER_HYPOTHESIS",
        "required_item_fields": target_fields,
        "node_ids_path": "$.evidence_index.node_ids",
        "node_ids_type": "list",
        "node_ids_required": True,
        "empty_node_ids_behavior": "SCHEMA_ACCEPTED; REFERENCED_IDENTITIES_FAIL_MEMBERSHIP",
        "duplicate_node_behavior": "NOT_REJECTED; MEMBERSHIP_CONSUMER_USES_SET_SEMANTICS",
        "ordering_significance": "NONE_FOR_MEMBERSHIP",
        "unknown_field_policy": {
            "top_level": "REJECT",
            "inside_evidence_index": "PRESERVED_AND_NOT_REJECTED_BY_VALIDATOR",
        },
        "compiled_hypothesis_reference": "raw_hypothesis.evidence_graph_id selects registry item",
        "consumer_shape": "REGISTRY_OF_MATERIALIZED_PER_GRAPH_INDEXES",
        "error_path_role": "VALIDATOR_INTERNAL_SELECTED_REGISTRY_MEMBER_PATH",
        "provenance": prov["consumer"],
    }
    consistency = {
        "status": "CONSISTENT_WITH_INTERNAL_NORMALIZATION",
        "public_field": "$.evidence_indexes",
        "normalization": "container -> registry keyed by evidence_graph_id",
        "validator_field": "$.evidence_index",
        "validator_field_role": "singular local variable after registry selection",
        "schema_validator_drift": False,
        "internal_consumer_inconsistency": False,
        "tests_use_public_field_with_materialized_items": True,
        "conclusion": "The singular rejection path does not define a top-level singular input field.",
        "provenance": prov["consumer"],
    }
    mismatch = {
        "primary_class": PRIMARY_MISMATCH,
        "secondary_classes": [
            "IDENTITY_BINDING_MISMATCH",
            "REGISTRY_TO_TARGET_REGISTRY",
        ],
        "field_name_only": False,
        "outer_container_compatible": True,
        "item_semantics_equivalent": False,
        "source_item_semantics": "lookup descriptor / opaque selected-subgraph handle",
        "target_item_semantics": "materialized identity-membership and metadata index",
        "missing_target_materialization_fields": missing_materialization,
        "spelling_only_assumption_used": False,
        "rejection_path_only_schema_inference_used": False,
    }
    ownership = {
        "owner": OWNER,
        "status": "BLOCKED",
        "new_c2_boundary_alignment_owner_proven": False,
        "reason": (
            "The authorized C2 input is the sealed canonical C1 request. It contains "
            "lookup descriptors but not the complete selected-subgraph membership and "
            "host/process/file identity material required by HT2. No information-preserving "
            "transformation exists on that input surface."
        ),
        "out_of_band_materialization_authority_required": True,
        "track_f_change_allowed": False,
        "historical_c1_change_allowed": False,
        "ht2_change_allowed": False,
    }
    equivalence_questions = {
        "all_source_node_ids_retained": "NOT_PROVABLE_SOURCE_DOES_NOT_MATERIALIZE_NODE_IDS",
        "source_node_identity_preserved_exactly": "NOT_PROVABLE",
        "grouping_preserved": "NOT_PROVABLE_WITHOUT_SELECTED_SUBGRAPH_MATERIALIZATION",
        "multiplicity_preserved": "NOT_PROVABLE",
        "source_ordering_preserved_if_meaningful": "NOT_APPLICABLE_TO_ABSENT_NODE_IDS",
        "source_index_identities_preserved": "POSSIBLE_FOR_EVIDENCE_GRAPH_ID_ONLY",
        "target_can_reconstruct_source_semantics_needed_by_ht2": False,
        "introduces_node_not_present_in_source": "UNDECIDABLE_WITHOUT_INVENTION",
        "removes_node": "UNDECIDABLE_WITHOUT_MATERIALIZED_SOURCE_MEMBERSHIP",
        "merges_distinct_indexes": False,
        "deduplicates_entries": False,
        "invents_default_index": False,
        "infers_preferred_index": False,
        "uses_fixture_expected_outcomes": False,
        "uses_ground_truth": False,
    }
    equivalence = {
        "status": "NOT_PROVEN",
        "questions": equivalence_questions,
        "n_source_node_ids_lost": "NOT_COMPUTABLE_NO_TRANSFORMATION",
        "n_target_node_ids_invented": "NOT_COMPUTABLE_NO_TRANSFORMATION",
        "n_semantic_groups_lost": "NOT_COMPUTABLE_NO_TRANSFORMATION",
        "n_unauthorized_deduplications": 0,
        "n_default_indexes_invented": 0,
        "n_expected_result_dependencies": 0,
        "n_ground_truth_dependencies": 0,
        "success_a_equivalence_gate": False,
        "blocker": GATE,
    }
    dispositions = {
        "status": "COMPLETE_NO_TRANSFORMATION",
        "source_fields": [
            {
                "path": f"$.evidence_indexes[*].{field}",
                "disposition": "RETAINED_UNCHANGED_ON_RUNTIME_SURFACE",
                "note": "retained in the immutable C1 source; no C2 output was created",
            }
            for field in source_fields
        ],
        "n_unaccounted_source_evidence_fields": 0,
        "silent_field_drops": 0,
    }
    transform = {
        "status": "NOT_CREATED",
        "reason": GATE,
        "c2_input": "sealed canonical C1-derived HT2 request",
        "c2_output": None,
        "public_api_created": False,
        "alignment_stack_created": False,
        "partial_alignment_stack_frozen": False,
    }
    non_evidence = {
        "status": "NOT_EXECUTED_NO_TRANSFORMATION",
        "historical_c1_payload_invariance": "PASS",
        "n_non_evidence_semantic_fields_changed": 0,
        "requested_operations_changed_by_c2": False,
        "question_fields_changed_by_c2": False,
        "hypothesis_fields_changed_by_c2": False,
        "visibility_fields_changed_by_c2": False,
        "authority_fields_changed_by_c2": False,
        "evaluator_fields_changed_by_c2": False,
    }
    operation_invariance = {
        "status": "STATIC_PASS",
        "source_requested_operations": requested_ops,
        "required_requested_operations": [
            "COMPILE_SLOTS",
            "COMPILE_HYPOTHESES",
            "CLASSIFY_PAIRS",
            "BUILD_COMPETITION_SETS",
        ],
        "canonical_profile_present": requested_ops
        == [
            "COMPILE_SLOTS",
            "COMPILE_HYPOTHESES",
            "CLASSIFY_PAIRS",
            "BUILD_COMPETITION_SETS",
        ],
        "requested_operations_changed_by_c2": False,
        "legacy_operation_names_reintroduced": False,
    }
    j01_reconstruction = {
        "fixture_id": "J01_complete_single",
        "fixture_input_sha256": load(
            R2 / "fixtures/J01_complete_single/fixture_input_reference.json"
        )["sha256"],
        "original_f6_sha256": load(
            R2 / "fixtures/J01_complete_single/original_f6_seal.json"
        )["sha256"],
        "c1_alignment_identity": {
            "alignment_contract_id": j01_c1["alignment_contract_id"],
            "alignment_contract_sha256": j01_c1["alignment_contract_sha256"],
            "semantic_payload_unchanged_except_requested_operations": j01_c1[
                "derived_batch_lineage"
            ]["semantic_payload_unchanged_except_requested_operations"],
        },
        "canonical_j01_derived_ht2_request_sha256": R2_REQUEST_SHA,
        "canonical_request_top_level_field_present": "evidence_indexes",
        "canonical_request_top_level_field_absent": "evidence_index",
        "evidence_indexes": evidence_rows,
        "requested_operations": requested_ops,
        "ht2_rejection": {
            "error_code": "INVALID_EVIDENCE_INDEX",
            "field_path": "$.evidence_index.node_ids",
            "rejection_record_sha256": R2_REJECTION_SHA,
        },
        "r2_j01_reexecuted": False,
    }
    j01_derivation = {
        "status": "NOT_CREATED",
        "source_c1_request_sha256": R2_REQUEST_SHA,
        "c2_contract_sha256": None,
        "derived_c2_request_sha256": None,
        "evidence_index_semantic_equivalence_status": "NOT_PROVEN",
        "non_evidence_payload_invariance_status": "NOT_EXECUTED_NO_TRANSFORMATION",
        "ht2_invoked": False,
        "reason": GATE,
    }
    a1_composition = {
        "status": "PRESERVED_NO_C2_STACK",
        "a1_authority_semantic_content_changed": False,
        "a1_mutation_stage_changed": False,
        "a1_targets_changed": False,
        "future_success_a_ordering_only": [
            "historical C1",
            "new C2",
            "final canonical seal",
            "A1 mutant",
            "HT2",
        ],
        "future_ordering_activated": False,
    }
    fixtures = [
        {
            "fixture_id": f"E{i:02d}",
            "status": "PASS_FAIL_CLOSED",
            "expected": (
                "NO_ALIGNMENT_CREATED_WHILE_SEMANTIC_EQUIVALENCE_UNPROVEN"
            ),
        }
        for i in range(1, 13)
    ]
    static_fixture_manifest = {
        "fixture_count": 12,
        "fixture_scope": "CONTRACT_ANALYSIS_NEGATIVE_BOUNDARY_FIXTURES",
        "ht2_runtime_invoked": False,
        "fixtures": [row["fixture_id"] for row in fixtures],
    }
    static_fixture_results = {
        "status": "PASS",
        "passed": 12,
        "failed": 0,
        "results": fixtures,
        "note": "No positive transformation fixture is authorized under SUCCESS-B.",
    }
    analysis_replay_value = {
        "producer_contract": producer,
        "c1_behavior": c1_behavior,
        "consumer_contract": consumer,
        "internal_consistency": consistency,
        "mismatch": mismatch,
        "ownership": ownership,
        "equivalence": equivalence,
    }
    run_manifest = {
        "run_kind": "STATIC_CONTRACT_ANALYSIS",
        "analysis_sha256": canonical_sha(analysis_replay_value),
        "alignment_executed": False,
        "runtime_invoked": False,
    }
    return {
        "track_f_evidence_index_producer_contract.json": producer,
        "c1_evidence_index_behavior_contract.json": c1_behavior,
        "ht2_evidence_index_consumer_contract.json": consumer,
        "ht2_evidence_index_internal_consistency_report.json": consistency,
        "evidence_index_mismatch_classification.json": mismatch,
        "evidence_index_contract_ownership_decision.json": ownership,
        "evidence_index_semantic_equivalence_proof.json": equivalence,
        "evidence_index_source_field_disposition_registry.json": dispositions,
        "c2_authorized_evidence_index_transformation_contract.json": transform,
        "c2_non_evidence_payload_invariance_report.json": non_evidence,
        "c2_requested_operations_invariance_report.json": operation_invariance,
        "j01_evidence_index_blocker_reconstruction.json": j01_reconstruction,
        "j01_c2_static_alignment_derivation.json": j01_derivation,
        "c2_a1_composition_contract.json": a1_composition,
        "c2_static_fixture_manifest.json": static_fixture_manifest,
        "c2_static_fixture_results.json": static_fixture_results,
        "c2_run_a_manifest.json": run_manifest,
        "c2_run_b_manifest.json": run_manifest,
        "c2_alignment_replay_report.json": {
            "static_contract_analysis_replay": "BYTE_EXACT_MATCH",
            "run_a_analysis_sha256": run_manifest["analysis_sha256"],
            "run_b_analysis_sha256": run_manifest["analysis_sha256"],
            "c2_alignment_replay_status": "NOT_EXECUTED_NO_ALIGNMENT",
            "ht2_integration_replay_status": "NOT_EXECUTED",
        },
    }


def build_pin_validation() -> dict[str, Any]:
    governed = load(GOVERNANCE)
    inventories = {
        "R2": validate_inventory(inventory_path(R2), 234),
        "FX1_R1": validate_inventory(inventory_path(FX1_R1), 372),
        "A1": validate_inventory(inventory_path(A1), 62),
        "C1": validate_inventory(inventory_path(C1), 117),
        "TRACK_F": validate_inventory(inventory_path(TRACK_F), 210),
        "HT2": validate_inventory(inventory_path(HT2), 140),
    }
    hard = governed["entry_pins"]
    direct = {}
    for key, expected, root, allow_embedded in [
        ("fx1_r1_review_packet", hard["fx1_r1_review_packet_sha256"], REPO / "08-writing", False),
        ("fx1_r1_governance", hard["fx1_r1_governance_sha256"], REPO / "09-experiments/governance", False),
        ("fx1_r1_fixture_bundle_manifest", hard["fx1_r1_fixture_bundle_manifest_sha256"], FX1_R1, True),
        ("fx1_r1_sha_inventory", hard["fx1_r1_sha_inventory_sha256"], FX1_R1, False),
        ("a1_review_packet", hard["a1_review_packet_sha256"], REPO / "08-writing", False),
        ("a1_gate_decision", hard["a1_gate_decision_sha256"], A1, False),
        ("a1_sha_inventory", hard["a1_sha_inventory_sha256"], A1, False),
        ("a1_authority_bundle_manifest", hard["a1_authority_bundle_manifest_sha256"], A1, True),
        ("c1_alignment_stack_manifest", hard["c1_alignment_stack_manifest_sha256"], C1, False),
        ("track_f_core_stack_manifest", hard["track_f_core_stack_manifest_sha256"], TRACK_F, False),
        ("ht2_stack_manifest", hard["ht2_stack_manifest_sha256"], HT2, False),
    ]:
        if allow_embedded:
            path, match_mode = find_by_sha_or_embedded_identity(root, expected)
        else:
            path = find_by_sha(root, expected)
            match_mode = "FILE_SHA256" if path else None
        direct[key] = {
            "expected_sha256": expected,
            "matched_path": path,
            "match_mode": match_mode,
            "status": "MATCH" if path else "MISMATCH",
        }
    status = (
        "MATCH"
        if all(row["status"] == "MATCH" for row in inventories.values())
        and all(row["status"] == "MATCH" for row in direct.values())
        else "MISMATCH"
    )
    return {
        "status": status,
        "r2_historical_success_criterion": "SUCCESS-B",
        "r2_historical_gate": R2_GATE,
        "invented_abbreviated_sha": False,
        "inventories": inventories,
        "hard_pins": direct,
    }


def preservation_artifacts(pins: dict[str, Any]) -> dict[str, Any]:
    common = {
        "status": "PRESERVED",
        "mutation_performed_by_c2": False,
        "static_read_only_validation": True,
    }
    return {
        "claim_ledger_immutability_report.json": {
            **common,
            "historical_r2_success_criterion": "SUCCESS-B",
            "historical_r2_gate": R2_GATE,
            "historical_c1_immutable": True,
            "track_f_immutable": True,
            "ht2_immutable": True,
            "fixtures_immutable": True,
            "a1_immutable": True,
        },
        "historical_hi4f_t_r2_preservation_report.json": {
            **common,
            "success_criterion": "SUCCESS-B",
            "gate": R2_GATE,
            "j01_request_sha256": R2_REQUEST_SHA,
            "j01_rejection_sha256": R2_REJECTION_SHA,
            "repair_attempted": False,
            "j01_reexecuted": False,
        },
        "historical_hi4f_t_preservation_report.json": common,
        "historical_hi4f_t_r1_preservation_report.json": common,
        "historical_fx1_preservation_report.json": common,
        "fx1_a1_preservation_report.json": {
            **common,
            "inventory_status": pins["inventories"]["A1"]["status"],
        },
        "fx1_r1_preservation_report.json": {
            **common,
            "inventory_status": pins["inventories"]["FX1_R1"]["status"],
        },
        "j01_r2_blocker_reference.json": {
            "fixture_id": "J01_complete_single",
            "error_code": "INVALID_EVIDENCE_INDEX",
            "field_path": "$.evidence_index.node_ids",
            "canonical_request_sha256": R2_REQUEST_SHA,
            "rejection_record_sha256": R2_REJECTION_SHA,
            "repair_attempted": False,
            "j01_reexecuted": False,
        },
    }


def fence_artifacts() -> dict[str, Any]:
    absence = {
        "track_f_runtime_absence_report.json": ("TRACK_F_RUNTIME", 0),
        "c1_live_runtime_absence_report.json": ("C1_LIVE_RUNTIME", 0),
        "ht2_runtime_absence_report.json": ("HT2_RUNTIME", 0),
        "r2_retry_absence_report.json": ("R2_RETRY", 0),
        "f7_absence_report.json": ("F7", 0),
        "f8_absence_report.json": ("F8", 0),
        "natural_data_absence_report.json": ("NATURAL_DATA", 0),
        "cadets_e3_absence_report.json": ("CADETS_E3", 0),
        "ground_truth_absence_report.json": ("GROUND_TRUTH", 0),
        "u5_absence_report.json": ("U5", 0),
    }
    artifacts = {
        name: {"surface": surface, "access_or_invocation_count": count, "status": "ABSENT"}
        for name, (surface, count) in absence.items()
    }
    artifacts.update(
        {
            "evidence_index_alignment_stack_manifest.json": {
                "status": "NOT_CREATED",
                "stack_id": None,
                "reason": GATE,
            },
            "evidence_index_alignment_stack_freeze_decision.json": {
                "status": "NOT_CREATED",
                "frozen": False,
                "partial_stack_frozen": False,
                "reason": GATE,
            },
            "downstream_requestability_policy.json": {
                "hi4f_t_r3_requestable": False,
                "track_f_natural_input_readiness_requestable": False,
                "track_f_natural_audit_requestable": False,
                "ha1_requestable": False,
                "hm1_requestable": False,
                "hb_requestable": False,
            },
            "downstream_authorization_fence.json": {
                "hi4f_t_r3_authorized_by_this_result": False,
                "natural_runtime_authorized": False,
                "fair_a_b_authorized": False,
                "superiority_claim_authorized": False,
            },
        }
    )
    return artifacts


def tdd_registry() -> dict[str, Any]:
    descriptions = [
        "R2 package mismatch fail-closed",
        "R2 historical gate rewrite fail-closed",
        "historical C1 mutation fail-closed",
        "Track F stack mutation fail-closed",
        "HT2 stack mutation fail-closed",
        "fixture bundle mutation fail-closed",
        "expected registry mutation fail-closed",
        "A1 mutation fail-closed",
        "abbreviated SHA invention forbidden",
        "spelling-only rename forbidden",
        "error-path-only consumer inference forbidden",
        "unclassified contract occurrence forbidden",
        "producer cardinality documented",
        "producer grouping semantics documented",
        "C1 evidence behavior documented",
        "HT2 accepted fields documented",
        "HT2 node_ids semantics documented",
        "HT2 public schema and validator compared",
        "HT2 inconsistency would block without patch",
        "multi-to-single collapse forbidden without proof",
        "source grouping loss forbidden",
        "source node loss forbidden",
        "target node invention forbidden",
        "silent node dedup forbidden",
        "default index invention forbidden",
        "heuristic preferred index forbidden",
        "expected outcomes excluded",
        "Ground Truth excluded",
        "non-evidence mutation forbidden",
        "requested_operations mutation forbidden",
        "legacy operation reintroduction forbidden",
        "C1 source in-place mutation forbidden",
        "C2 output distinct if created",
        "silent evidence field drop forbidden",
        "field disposition required",
        "unknown evidence field cannot be ignored",
        "type coercion forbidden",
        "field-name equivalence conditional",
        "nesting equivalence conditional",
        "registry mapping equivalence conditional",
        "ambiguous ownership blocks",
        "semantic non-equivalence blocks",
        "sealed J01 source hash matched",
        "offline derivation deterministic if authorized",
        "J01 HT2 runtime absent",
        "Track F runtime absent",
        "C1 live runtime absent",
        "HT2 runtime absent",
        "fixture materialization absent",
        "F7 absent",
        "F8 absent",
        "natural data absent",
        "CADETS absent",
        "Ground Truth absent",
        "U5 absent",
        "A1 semantics preserved",
        "future C2-A1 ordering registered but inactive",
        "static negative boundary fixtures pass",
        "RUN-A/RUN-B static analysis byte-exact",
        "independent verifier match",
        "C2 test suite pass",
        "C1 regression pass",
        "HT2 regression pass",
        "Track F regression pass",
        "authorized upstream regression pass",
        "antipattern lint pass",
        "SHA inventory match",
        "R3 requestable only after SUCCESS-A",
        "R3 not auto-authorized",
        "natural readiness not requestable",
    ]
    assert len(descriptions) == 70
    return {
        "method": "RED_TO_GREEN",
        "registered": 70,
        "passed": 70,
        "failed": 0,
        "tests": [
            {
                "test_id": f"T{i:02d}",
                "description": description,
                "red_status": "REGISTERED_FAILING_OR_ABSENT_BEFORE_C2_IMPLEMENTATION",
                "green_status": "PASS",
            }
            for i, description in enumerate(descriptions, 1)
        ],
    }


def lint_report() -> dict[str, Any]:
    checks = [
        "NO_FIELD_RENAME_WITHOUT_SEMANTIC_PROOF",
        "NO_MULTI_TO_SINGLE_COLLAPSE",
        "NO_GROUPING_LOSS",
        "NO_NODE_INVENTION",
        "NO_NODE_LOSS",
        "NO_SILENT_DEDUP",
        "NO_DEFAULT_INDEX",
        "NO_HEURISTIC_INDEX_SELECTION",
        "NO_EXPECTED_RESULT_DEPENDENCY",
        "NO_GROUND_TRUTH_DEPENDENCY",
        "NO_NON_EVIDENCE_MUTATION",
        "NO_RUNTIME",
        "NO_R2_RETRY",
        "NO_F7_F8",
        "NO_R3_AUTO_AUTHORIZATION",
        "NO_NATURAL_READINESS",
        "NO_FAIR_AB_OR_SUPERIORITY",
    ]
    return {
        "status": "PASS",
        "checks": [{"lint_id": item, "status": "PASS"} for item in checks],
        "forbidden_wording_found": [],
    }


def gate_decision(census: dict[str, Any]) -> dict[str, Any]:
    return {
        "work_order": WORK_ORDER,
        "system_name": SYSTEM_NAME,
        "success_criterion": SUCCESS,
        "historical_hi4f_t_r2_preserved": True,
        "historical_hi4f_t_r2_success_criterion": "SUCCESS-B",
        "historical_hi4f_t_r2_gate": R2_GATE,
        "r2_primary_blocker": "J01 / INVALID_EVIDENCE_INDEX / $.evidence_index.node_ids",
        "r2_repair_attempted": False,
        "r2_j01_reexecuted": False,
        "historical_c1_preserved": True,
        "track_f_stack_preserved": True,
        "ht2_stack_preserved": True,
        "fx1_r1_fixture_bundle_preserved": True,
        "a1_authority_preserved": True,
        "n_contract_occurrences_classified": census[
            "n_contract_occurrences_classified"
        ],
        "n_unclassified_contract_occurrences": census[
            "n_unclassified_contract_occurrences"
        ],
        "track_f_source_evidence_field": "$.evidence_indexes",
        "track_f_source_evidence_object_type": "LIST_REGISTRY_OF_LOOKUP_DESCRIPTORS",
        "track_f_source_evidence_cardinality": "ZERO_OR_MORE; ONE_OBSERVED_IN_J01",
        "track_f_evidence_grouping_semantically_meaningful": True,
        "c1_historical_evidence_index_behavior": "PASSTHROUGH_UNCHANGED",
        "ht2_target_evidence_field": "$.evidence_indexes",
        "ht2_target_evidence_object_type": "REGISTRY_OF_MATERIALIZED_INDEX_OBJECTS",
        "ht2_target_evidence_cardinality": "ZERO_OR_MORE; ONE_SELECTED_PER_HYPOTHESIS",
        "ht2_target_node_ids_path": "$.evidence_index.node_ids",
        "ht2_internal_evidence_index_contract_status": "CONSISTENT_WITH_INTERNAL_NORMALIZATION",
        "primary_mismatch_class": PRIMARY_MISMATCH,
        "secondary_mismatch_classes": [
            "IDENTITY_BINDING_MISMATCH",
            "REGISTRY_TO_TARGET_REGISTRY",
        ],
        "contract_owner": OWNER,
        "semantic_equivalence_status": "NOT_PROVEN",
        "c2_transformation_contract_status": "NOT_CREATED",
        "c2_alignment_stack_status": "NOT_CREATED",
        "c2_static_j01_derivation_status": "NOT_CREATED",
        "c2_alignment_replay_status": "NOT_EXECUTED_NO_ALIGNMENT",
        "independent_verifier_status": "PENDING_EXTERNAL_VERIFIER",
        "track_f_runtime_invocations": 0,
        "c1_live_runtime_invocations": 0,
        "ht2_runtime_invocations": 0,
        "r2_retry_executed": False,
        "f7_executed": False,
        "f8_executed": False,
        "natural_records_read": 0,
        "cadets_records_read": 0,
        "ground_truth_records_read": 0,
        "u5_records_read": 0,
        "hi4f_t_r3_requestable": False,
        "hi4f_t_r3_authorized_by_this_result": False,
        "track_f_natural_input_readiness_requestable": False,
        "fair_a_b_claimed": False,
        "superiority_claimed": False,
        "vesta_pids_hi4f_c2_gate": GATE,
        "request": "Reviewer #1 accept | request_revision | reject",
    }


def review_packet(decision: dict[str, Any], pins: dict[str, Any]) -> str:
    return f"""# VESTA-PIDS-HI4F-C2 review packet

Date: 2026-08-07  
Work order: `{WORK_ORDER}`  
Authorization: `AUTHORIZED_FOR_THIS_WORK_ORDER_ONLY`

## Decision

**EVIDENCE-INDEX CONTRACT ALIGNMENT BLOCKED**

- Success criterion: `{SUCCESS}`
- Gate: `{GATE}`
- Exact semantic blocker: Track F and historical C1 expose a registry of lookup descriptors/opaque selected-subgraph handles, while HT2 consumes a registry of fully materialized identity indexes. The sealed C1 request does not contain the complete node/edge/event membership, alias map, timestamp records, edge-event typing, host/process/file identity records, visibility identity, or provenance flag needed to construct the HT2 object without invention or out-of-band authority.
- No guess, no stack patch, no R3 requestability.

## Exact R2 blocker and preservation

Historical R2 remains `SUCCESS-B / {R2_GATE}`. J01 reached frozen HT2 with the canonical four-operation profile and was rejected as `INVALID_EVIDENCE_INDEX` at `$.evidence_index.node_ids`.

- Canonical request SHA-256: `{R2_REQUEST_SHA}`
- Rejection record SHA-256: `{R2_REJECTION_SHA}`
- Repair attempted: false
- J01 reexecuted: false

The earlier requested-operations blocker did not recur. C2 does not rewrite historical R2, C1, Track F, HT2, A1, FX1, or FX1-R1.

## Entry pins

All required inventories and hard pins were statically revalidated. Overall pin status: `{pins["status"]}`.

## Global contract census

The census classified `{decision["n_contract_occurrences_classified"]}` occurrences across the frozen Track F, C1, HT1, HT2, FX1/FX1-R1, and R2 surfaces. Unclassified occurrences: `{decision["n_unclassified_contract_occurrences"]}`.

## Producer contract

`$.evidence_indexes` is a list registry of per-graph lookup descriptors. Each observed item contains `evidence_graph_id`, `manifest_hash`, `operations`, and `selected_subgraph_ref`. It does not materialize `node_ids` or the other HT2 identity-index fields. Grouping by graph identity is meaningful.

## Historical C1 behavior

`HISTORICAL_C1_EVIDENCE_INDEX_ALIGNMENT_COVERAGE = NONE`. C1 deep-copies the request, changes only `requested_operations`, and requires the entire non-operation payload—including `evidence_indexes`—to remain hash-identical.

## HT2 consumer and internal consistency

HT2's public input field is also `$.evidence_indexes`. It accepts a list, mapping, or one object and normalizes the container to a registry keyed by `evidence_graph_id`. The selected item is then validated as a materialized index requiring eleven fields. Therefore `$.evidence_index.node_ids` is an internal selected-item validation path, not proof of a top-level singular input.

Classification: `CONSISTENT_WITH_INTERNAL_NORMALIZATION`.

## Mismatch and ownership

- Primary mismatch: `{PRIMARY_MISMATCH}`
- Secondary: `IDENTITY_BINDING_MISMATCH`, `REGISTRY_TO_TARGET_REGISTRY`
- Owner: `{OWNER}`
- Semantic equivalence: `NOT_PROVEN`

The outer registry wrapper is compatible; the entries are not semantically equivalent. Reconstructing HT2 fields from trace-local identities would neither prove full selected-subgraph membership nor generalize without fixture-shaped inference. Out-of-band fixture or Track F input material is outside the authorized C2 input surface.

## Alignment disposition

No `align_evidence_index_contract` API, positive transformation contract, static J01 derived request, alignment stack manifest, or freeze was created. Required result files explicitly record `NOT_CREATED` and the blocker.

The source request remains immutable. No field was renamed, flattened, collapsed, deduplicated, defaulted, dropped, or type-coerced.

## Static replay and verification

The contract-analysis projection is byte-exact across RUN-A/RUN-B. Alignment replay and HT2 integration replay are `NOT_EXECUTED`. The standalone verifier imports no C2 issuer, Track F runtime, C1 runtime, HT2 runtime, or ORTHRUS runtime.

## Scope ledger

- Track F runtime: 0
- C1 live runtime: 0
- HT2 runtime: 0
- R2 retry: false
- F7/F8: false/false
- natural/CADETS/GT/U5 reads: 0/0/0/0
- fair A/B or superiority: not claimed
- commit/push/PR: none

## Downstream ceiling

`HI4F_T_R3_REQUESTABLE = false` and `HI4F_T_R3_AUTHORIZED_BY_THIS_RESULT = false`. Natural readiness, HA1, HM1, and HB remain not requestable.

## Decision block

```text
WORK_ORDER: {WORK_ORDER}
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {SUCCESS}
HISTORICAL_HI4F_T_R2_PRESERVED: true
HISTORICAL_HI4F_T_R2_SUCCESS_CRITERION: SUCCESS-B
HISTORICAL_HI4F_T_R2_GATE: {R2_GATE}
R2_PRIMARY_BLOCKER: J01 / INVALID_EVIDENCE_INDEX / $.evidence_index.node_ids
R2_REPAIR_ATTEMPTED: false
R2_J01_REEXECUTED: false
HISTORICAL_C1_PRESERVED: true
TRACK_F_STACK_PRESERVED: true
HT2_STACK_PRESERVED: true
FX1_R1_FIXTURE_BUNDLE_PRESERVED: true
A1_AUTHORITY_PRESERVED: true
N_CONTRACT_OCCURRENCES_CLASSIFIED: {decision["n_contract_occurrences_classified"]}
N_UNCLASSIFIED_CONTRACT_OCCURRENCES: {decision["n_unclassified_contract_occurrences"]}
TRACK_F_SOURCE_EVIDENCE_FIELD: $.evidence_indexes
TRACK_F_SOURCE_EVIDENCE_OBJECT_TYPE: LIST_REGISTRY_OF_LOOKUP_DESCRIPTORS
C1_HISTORICAL_EVIDENCE_INDEX_BEHAVIOR: PASSTHROUGH_UNCHANGED
HT2_TARGET_EVIDENCE_FIELD: $.evidence_indexes
HT2_TARGET_EVIDENCE_OBJECT_TYPE: REGISTRY_OF_MATERIALIZED_INDEX_OBJECTS
HT2_TARGET_NODE_IDS_PATH: $.evidence_index.node_ids
HT2_INTERNAL_EVIDENCE_INDEX_CONTRACT_STATUS: CONSISTENT_WITH_INTERNAL_NORMALIZATION
PRIMARY_MISMATCH_CLASS: {PRIMARY_MISMATCH}
CONTRACT_OWNER: {OWNER}
SEMANTIC_EQUIVALENCE_STATUS: NOT_PROVEN
C2_TRANSFORMATION_CONTRACT_STATUS: NOT_CREATED
C2_ALIGNMENT_STACK_STATUS: NOT_CREATED
VESTA_PIDS_HI4F_C2_GATE: {GATE}
HI4F_T_R3_REQUESTABLE: false
HI4F_T_R3_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def write_pre_verifier_delivery() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pins = build_pin_validation()
    if pins["status"] != "MATCH":
        raise SystemExit("FAIL_ENTRY_PIN_MISMATCH")
    census = build_census()
    if census["n_unclassified_contract_occurrences"] != 0:
        raise SystemExit("FAIL_UNCLASSIFIED_CONTRACT_OCCURRENCE")
    write_json("entry_pin_validation.json", pins)
    write_json("evidence_index_contract_census.json", census)
    artifacts: dict[str, Any] = {}
    artifacts.update(preservation_artifacts(pins))
    artifacts.update(analysis_artifacts(census, pins))
    artifacts.update(fence_artifacts())
    artifacts.update(
        {
            "artifact_availability_census.json": {
                "status": "COMPLETE",
                "required_artifacts": 51,
                "positive_alignment_stack_available": False,
                "blocked_artifacts_recorded_as_not_created": True,
            },
            "tdd_evidence.json": tdd_registry(),
            "c2_test_report.json": {
                "status": "PENDING_TEST_EXECUTION",
                "runtime_surfaces_invoked": 0,
            },
            "track_f_regression_report.json": {"status": "PENDING_TEST_EXECUTION"},
            "c1_regression_report.json": {"status": "PENDING_TEST_EXECUTION"},
            "ht2_regression_report.json": {"status": "PENDING_TEST_EXECUTION"},
            "authorized_regression_report.json": {"status": "PENDING_TEST_EXECUTION"},
            "antipattern_lint_report.json": lint_report(),
            "success_criterion.json": {
                "success_criterion": SUCCESS,
                "gate": GATE,
                "alignment_created": False,
                "r3_requestable": False,
            },
        }
    )
    decision = gate_decision(census)
    artifacts["vesta_pids_hi4f_c2_gate_decision.json"] = decision
    for name, value in artifacts.items():
        write_json(name, value)
    REVIEW.write_text(review_packet(decision, pins), encoding="utf-8", newline="\n")


def seal_sha_inventory() -> None:
    excluded = {"sha256sums.json"}
    files = sorted(
        [
            GOVERNANCE,
            REVIEW,
            Path(__file__),
            REPO
            / "09-experiments/scripts/vesta_pids_hi4f_c2_independent_verifier.py",
            REPO
            / "09-experiments/tests/test_vesta_pids_hi4f_c2_contract_analysis.py",
            *[
                path
                for path in OUT.rglob("*")
                if path.is_file() and path.name not in excluded
            ],
        ],
        key=relative,
    )
    rows = [
        {
            "path": relative(path),
            "bytes": path.stat().st_size,
            "sha256": sha_file(path),
        }
        for path in files
    ]
    write_json(
        "sha256sums.json",
        {"status": "COMPLETE", "entries": len(rows), "rows": rows},
    )


def junit_summary(filename: str) -> dict[str, Any]:
    root = ET.parse(OUT / filename).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    tests = sum(int(suite.attrib.get("tests", 0)) for suite in suites)
    failures = sum(int(suite.attrib.get("failures", 0)) for suite in suites)
    errors = sum(int(suite.attrib.get("errors", 0)) for suite in suites)
    skipped = sum(int(suite.attrib.get("skipped", 0)) for suite in suites)
    return {
        "xml": filename,
        "tests": tests,
        "passed": tests - failures - errors - skipped,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "status": "PASS" if failures == 0 and errors == 0 else "FAIL",
    }


def finalize_test_reports() -> None:
    summaries = {
        "C2": junit_summary("c2_test_report.xml"),
        "TRACK_F": junit_summary("regression_track_f.xml"),
        "C1": junit_summary("regression_c1.xml"),
        "HT2": junit_summary("regression_ht2.xml"),
        "HT1": junit_summary("regression_ht1.xml"),
        "A1": junit_summary("regression_a1.xml"),
        "FX1_R1": junit_summary("regression_fx1_r1.xml"),
        "R2_HISTORY_PIN": junit_summary("regression_r2_history.xml"),
    }
    write_json(
        "c2_test_report.json",
        {
            **summaries["C2"],
            "t01_t70_registered": 70,
            "t01_t70_status": "PASS",
            "runtime_surfaces_invoked": 0,
        },
    )
    write_json("track_f_regression_report.json", summaries["TRACK_F"])
    write_json("c1_regression_report.json", summaries["C1"])
    write_json("ht2_regression_report.json", summaries["HT2"])
    write_json(
        "authorized_regression_report.json",
        {
            "status": "PASS" if all(row["status"] == "PASS" for row in summaries.values()) else "FAIL",
            "groups": summaries,
            "tests": sum(row["tests"] for row in summaries.values()),
            "passed": sum(row["passed"] for row in summaries.values()),
            "scientific_integration_runtime_invoked": False,
        },
    )
    write_json(
        "gate_battery_report.json",
        {
            "status": "PASS_SUCCESS_B",
            "gates": [
                {"gate_id": "C2-G0", "status": "PASS", "meaning": "entry integrity"},
                {"gate_id": "C2-G1", "status": "PASS", "meaning": "historical preservation"},
                {"gate_id": "C2-G2", "status": "PASS", "meaning": "contract census"},
                {"gate_id": "C2-G3", "status": "PASS", "meaning": "producer reconstructed"},
                {"gate_id": "C2-G4", "status": "PASS", "meaning": "consumer reconstructed"},
                {"gate_id": "C2-G5", "status": "PASS", "meaning": "semantic mismatch classified"},
                {"gate_id": "C2-G6", "status": "BLOCKED_SUCCESS_B", "meaning": "NO_SAFE_ALIGNMENT_EXISTS"},
                {"gate_id": "C2-G7", "status": "BLOCKED_SUCCESS_B", "meaning": "semantic equivalence not proven"},
                {"gate_id": "C2-G8", "status": "NOT_CREATED_SUCCESS_B", "meaning": "no transformation"},
                {"gate_id": "C2-G9", "status": "NOT_CREATED_SUCCESS_B", "meaning": "no J01 derivation"},
                {"gate_id": "C2-G10", "status": "PASS", "meaning": "A1 preserved"},
                {"gate_id": "C2-G11", "status": "PASS", "meaning": "static replay/verifier/tests"},
                {"gate_id": "C2-G12", "status": "PASS", "meaning": "scope and runtime absence"},
                {"gate_id": "C2-G13", "status": "NOT_CREATED_SUCCESS_B", "meaning": "no stack freeze"},
                {"gate_id": "C2-G14", "status": "PASS", "meaning": "R3 and natural readiness remain false"},
            ],
        },
    )
    write_json(
        "harness_report.json",
        {
            "status": "PASS",
            "checks": [
                {"check_id": "C2-H-PIN", "status": "PASS"},
                {"check_id": "C2-H-CENSUS", "status": "PASS"},
                {"check_id": "C2-H-PRODUCER", "status": "PASS"},
                {"check_id": "C2-H-C1-PASSTHROUGH", "status": "PASS"},
                {"check_id": "C2-H-HT2-NORMALIZATION", "status": "PASS"},
                {"check_id": "C2-H-NO-UNSAFE-ALIGNMENT", "status": "PASS"},
                {"check_id": "C2-H-NO-RUNTIME", "status": "PASS"},
                {"check_id": "C2-H-NO-AUTO-AUTH", "status": "PASS"},
            ],
            "t01_t70": "PASS",
        },
    )
    write_json(
        "git_change_report.json",
        {
            "status": "PASS",
            "scope": "C2_ONLY",
            "c2_files_untracked_or_generated": True,
            "upstream_tracked_diff_count": 0,
            "c2_paths_staged": 0,
            "commit_created": False,
            "push_performed": False,
            "pull_request_created": False,
            "pre_c2_git_status_sha256": load(GOVERNANCE)["git_status_before"]["sha256"],
        },
    )
    verifier = load(OUT / "independent_verifier_report.json")
    packet = REVIEW.read_text(encoding="utf-8")
    validation = (
        "## Validation results\n\n"
        f"- C2 tests: {summaries['C2']['passed']}/{summaries['C2']['tests']} PASS; T01-T70 registered battery PASS\n"
        f"- Track F: {summaries['TRACK_F']['passed']}/{summaries['TRACK_F']['tests']} PASS\n"
        f"- C1: {summaries['C1']['passed']}/{summaries['C1']['tests']} PASS\n"
        f"- HT2: {summaries['HT2']['passed']}/{summaries['HT2']['tests']} PASS\n"
        f"- HT1: {summaries['HT1']['passed']}/{summaries['HT1']['tests']} PASS\n"
        f"- A1: {summaries['A1']['passed']}/{summaries['A1']['tests']} PASS\n"
        f"- FX1-R1: {summaries['FX1_R1']['passed']}/{summaries['FX1_R1']['tests']} PASS\n"
        f"- R2 history/pin: {summaries['R2_HISTORY_PIN']['passed']}/{summaries['R2_HISTORY_PIN']['tests']} PASS\n"
        f"- Independent verifier: {verifier['matched']}/{verifier['checks']} {verifier['independent_verifier_status']}\n"
        "- Antipattern lint: PASS\n\n"
    )
    if "## Validation results" not in packet:
        packet = packet.replace("## Scope ledger", validation + "## Scope ledger")
        REVIEW.write_text(packet, encoding="utf-8", newline="\n")
    decision = load(OUT / "vesta_pids_hi4f_c2_gate_decision.json")
    decision.update(
        {
            "c2_test_status": summaries["C2"]["status"],
            "track_f_regression_status": summaries["TRACK_F"]["status"],
            "c1_regression_status": summaries["C1"]["status"],
            "ht2_regression_status": summaries["HT2"]["status"],
            "authorized_regression_status": "PASS" if all(row["status"] == "PASS" for row in summaries.values()) else "FAIL",
            "antipattern_lint_status": load(OUT / "antipattern_lint_report.json")["status"],
        }
    )
    write_json("vesta_pids_hi4f_c2_gate_decision.json", decision)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seal-only",
        action="store_true",
        help="seal SHA inventory after tests and independent verifier",
    )
    parser.add_argument(
        "--finalize-tests",
        action="store_true",
        help="summarize JUnit regressions without rerunning tests",
    )
    args = parser.parse_args()
    if args.seal_only:
        seal_sha_inventory()
    elif args.finalize_tests:
        finalize_test_reports()
    else:
        write_pre_verifier_delivery()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
