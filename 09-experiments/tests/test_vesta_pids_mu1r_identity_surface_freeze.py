from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).parents[1] / "scripts" / "vesta_pids_mu1r_identity_surface_freeze.py"
SPEC = importlib.util.spec_from_file_location("mu1r", SCRIPT)
assert SPEC and SPEC.loader
MU1R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MU1R)


def test_registered_source_is_exactly_three_identity_tables() -> None:
    assert MU1R.TABLES == ("file_node_table", "netflow_node_table", "subject_node_table")
    assert all(sql.startswith("SELECT index_id, node_uuid FROM ") for sql in MU1R.SQL_BY_TABLE.values())
    assert all("y_true" not in sql and "path" not in sql and "cmd" not in sql for sql in MU1R.SQL_BY_TABLE.values())


def test_binding_normalization_is_deterministic_and_identity_only() -> None:
    rows = [
        ("subject_node_table", "2", "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
        ("file_node_table", 1, "AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA"),
        ("file_node_table", 1, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
    ]
    normalized, report = MU1R.normalize_rows(rows)
    assert normalized == [
        {"index_id": 1, "canonical_entity_uuid": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"},
        {"index_id": 2, "canonical_entity_uuid": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"},
    ]
    assert set(normalized[0]) == {"index_id", "canonical_entity_uuid"}
    assert report["function_pass"] is True
    assert report["n_duplicate_identical_pairs"] == 1


def test_conflict_and_invalid_uuid_fail_closed() -> None:
    rows = [
        ("file_node_table", 7, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
        ("subject_node_table", 7, "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"),
        ("netflow_node_table", 8, "not-a-uuid"),
    ]
    _, report = MU1R.normalize_rows(rows)
    assert report["function_pass"] is False
    assert report["n_conflicting_index_ids"] == 1
    assert report["n_invalid_uuid_or_index"] == 1


def test_noncanonical_uuid_text_is_rejected_except_case_fold() -> None:
    assert MU1R.normalize_uuid("AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA") == "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    with pytest.raises(ValueError):
        MU1R.normalize_uuid("{aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa}")


def test_binding_bytes_are_canonical_and_order_sensitive() -> None:
    rows = [
        {"index_id": 1, "canonical_entity_uuid": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"},
        {"index_id": 2, "canonical_entity_uuid": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"},
    ]
    data = MU1R.binding_bytes(rows)
    assert data == (
        b'{"canonical_entity_uuid":"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa","index_id":1}\n'
        b'{"canonical_entity_uuid":"bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb","index_id":2}\n'
    )


def test_phase0_precedes_extraction_contract() -> None:
    source = SCRIPT.read_text(encoding="utf-8")
    extract_body = source[source.index("def extract("):source.index("def main(")]
    assert "_phase0_valid(result)" in extract_body
    assert "PHASE0_NOT_FROZEN_OR_CHANGED" in extract_body

def test_coverage_helper_never_loads_detector_artifact() -> None:
    helper = (SCRIPT.parent / "vesta_pids_mu1r_graph_coverage_helper.py").read_text(encoding="utf-8")
    assert 'view["detector_artifact"]' not in helper
    assert '"detector_artifact_loaded": False' in helper
    assert '"gt_read": False' in helper


def test_independent_verifier_uses_third_read_only_snapshot() -> None:
    verifier = (SCRIPT.parent / "vesta_pids_mu1r_independent_verifier.py").read_text(encoding="utf-8")
    assert "REPEATABLE READ READ ONLY" in verifier
    assert '"verification_run": 3' in verifier
    assert "y_true" not in verifier

def test_graph_node_decimal_string_semantics_is_explicit() -> None:
    helper = (SCRIPT.parent / "vesta_pids_mu1r_graph_coverage_helper.py").read_text(encoding="utf-8")
    assert "node.isascii() and node.isdecimal() and str(int(node)) == node" in helper
    assert "required.add(int(node))" in helper