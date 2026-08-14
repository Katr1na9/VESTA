from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = ROOT / "09-experiments" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import vesta_pids_ht2 as ht2  # noqa: E402
from vesta_pids_ht2 import compile_contract_batch  # noqa: E402
from vesta_pids_ht2.canonical_json import CanonicalizationError, canonical_bytes, sha256_value, strict_json_loads  # noqa: E402
from vesta_pids_ht2.result_types import HT2ContractError, HT2PathFenceError  # noqa: E402
from vesta_pids_ht2_compile_contract_batch import assert_input_path_allowed  # noqa: E402
from vesta_pids_ht2_test_support import evidence_index, question_registry, raw_hypothesis, raw_slot, visibility_contract  # noqa: E402


def batch_and_manifest() -> tuple[dict, dict]:
    manifest = {"entry_count": 0, "rows": [], "schema_version": "synthetic-manifest"}
    batch = {
        "batch_id": "HT2-CONTRACT-BATCH",
        "contract_version": "v0.1",
        "ht1_semantics_manifest_hash": sha256_value(manifest),
        "question_registry": question_registry(),
        "authority_registry": {},
        "visibility_contract": visibility_contract(),
        "evidence_indexes": [evidence_index("actor-A", "actor-B")],
        "raw_slots": [raw_slot()],
        "raw_hypotheses": [raw_hypothesis("H1", "actor-A"), raw_hypothesis("H2", "actor-B")],
        "requested_operations": ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"],
        "input_provenance": {"fixture_registry_id": "SYNTHETIC-HT2", "synthetic_or_contract_only": True, "natural_data": False},
    }
    return batch, manifest


def test_t01_entry_pin_mismatch_fails_closed() -> None:
    batch, manifest = batch_and_manifest(); batch["ht1_semantics_manifest_hash"] = "0" * 64
    with pytest.raises(HT2ContractError, match="ENTRY_PIN_MISMATCH"):
        compile_contract_batch(batch, ht1_semantics_manifest=manifest)


def test_t03_fixture_expectation_mutation_changes_hash() -> None:
    expected_path = ROOT / "09-experiments" / "fixtures" / "VESTA_PIDS_HT1_SEMANTICS_v0.1" / "F1_exclusive_artifact_creator" / "expected.json"
    original = expected_path.read_bytes()
    mutated = json.dumps({"mutated": True}, sort_keys=True).encode()
    assert original != mutated
    assert sha256_value(original.hex()) != sha256_value(mutated.hex())


def test_batch_fields_are_fully_accounted() -> None:
    batch, manifest = batch_and_manifest(); output = compile_contract_batch(batch, ht1_semantics_manifest=manifest)
    assert output["field_accounting"]["accounted_pct"] == 100
    assert output["field_accounting"]["silent_field_drops"] == 0
    assert output["field_accounting"]["silent_defaults"] == 0


def test_unknown_batch_field_rejected() -> None:
    batch, manifest = batch_and_manifest(); batch["unknown"] = 1
    with pytest.raises(HT2ContractError, match="REJECT_UNKNOWN_INPUT_FIELD"):
        compile_contract_batch(batch, ht1_semantics_manifest=manifest)


def test_t34_cadets_e3_path_rejected_before_open() -> None:
    with pytest.raises(HT2PathFenceError):
        assert_input_path_allowed(ROOT / "datasets" / "CADETS_E3" / "batch.json")


def test_t35_u5_path_rejected_before_open() -> None:
    with pytest.raises(HT2PathFenceError):
        assert_input_path_allowed(ROOT / "09-experiments" / "results" / "VESTA_SDS3_U5_NATURAL" / "batch.json")


def test_orthrus_native_output_path_rejected_before_open() -> None:
    with pytest.raises(HT2PathFenceError):
        assert_input_path_allowed(ROOT / "09-experiments" / "external" / "ORTHRUS_NATIVE" / "batch.json")


def test_t36_to_t39_forbidden_implementation_surfaces_absent() -> None:
    exported = set(dir(ht2))
    forbidden = {"graph_search", "graph_traversal", "generate_candidates", "track_f_reconstruct", "vesta_policy", "ha1_action_catalog", "hm1_mechanism"}
    assert not exported & forbidden


def test_t40_no_natural_competition_claim_in_output() -> None:
    batch, manifest = batch_and_manifest(); output = compile_contract_batch(batch, ht1_semantics_manifest=manifest)
    assert output["operation_summary"]["natural_competition_sets_formed"] == 0


def test_t43_canonical_batch_replay_is_byte_exact() -> None:
    batch, manifest = batch_and_manifest()
    first = canonical_bytes(compile_contract_batch(batch, ht1_semantics_manifest=manifest))
    second = canonical_bytes(compile_contract_batch(batch, ht1_semantics_manifest=manifest))
    assert first == second


def test_t48_no_automatic_downstream_authorization_surface() -> None:
    batch, manifest = batch_and_manifest(); output = compile_contract_batch(batch, ht1_semantics_manifest=manifest)
    assert not any("AUTHORIZED_BY_THIS_RESULT" in key for key in output)


def test_canonical_json_rejects_nan_and_duplicate_keys() -> None:
    with pytest.raises(CanonicalizationError):
        canonical_bytes({"x": float("nan")})
    with pytest.raises(CanonicalizationError):
        strict_json_loads('{"x":1,"x":2}')
