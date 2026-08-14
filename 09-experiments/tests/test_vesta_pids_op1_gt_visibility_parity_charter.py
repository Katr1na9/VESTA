from __future__ import annotations

import importlib.util
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
MODULE_PATH = (
    REPO / "09-experiments/scripts/vesta_pids_op1_gt_visibility_charter.py"
)
SPEC = importlib.util.spec_from_file_location("vesta_pids_op1", MODULE_PATH)
assert SPEC and SPEC.loader
op1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(op1)


def test_entry_pins_and_inventories_match() -> None:
    result = op1.validate_entry_pins(REPO)
    assert result["all_match"] is True
    assert result["status"] == "MATCH"


def test_static_census_complete_and_refines_e1_e3() -> None:
    result = op1.static_census(REPO)
    assert result["n_unclassified"] == 0
    assert result["status"] == "COMPLETE"
    assert set(result["hi4_seed_evidence"]) == {"E1", "E2", "E3"}
    assert "GT_NOT_PASSED_TO_DEPIMPACT_RUN" in result["hi4_refinement"]["E3"]


def test_visibility_items_have_exact_required_fields() -> None:
    items = op1.visibility_items()
    assert len(items) == 5
    for item in items:
        assert item["object_id"]
        assert item["exact_fields_objects"]
        assert item["first_available_stage"]
        assert item["orthrus_consumers"]
        assert item["exposure_class"] in {
            "RAW_GT",
            "DERIVED_GT_LABEL",
            "GT_SELECTED_IDENTITY",
            "OTHER_EXPLICITLY_NAMED",
        }


def test_track_o_parity_is_strict_set_equality() -> None:
    items = op1.visibility_items()
    contract = op1.parity_contract(items)
    assert contract["set_equality"] is True
    assert contract["no_more"] is True
    assert contract["no_less"] is True
    assert contract["orthrus_visibility_set_digest"] == (
        contract["track_o_visibility_set_digest"]
    )


def test_parity_rejects_extra_object() -> None:
    items = op1.visibility_items()
    exposures = [dict(row) for row in items]
    exposures.append(
        {
            "object_id": "FORBIDDEN_EXTRA",
            "exact_fields_objects": ["gt_attack_truth"],
            "first_available_stage": "S0_EARLY",
            "exposure_class": "RAW_GT",
        }
    )
    assert sorted(op1.parity_key(row) for row in items) != sorted(
        op1.parity_key(row) for row in exposures
    )


def test_all_registered_visibility_is_not_traversal_control() -> None:
    items = op1.visibility_items()
    assert all(item["traversal_control"] is False for item in items)
    e3 = next(
        item
        for item in items
        if item["object_id"] == "IN_RECONSTRUCTION_RAW_GT_NODE_ID_SET"
    )
    assert "not included" in e3["traversal_control_reason"]


def test_track_identities_are_distinct() -> None:
    assert len({op1.TRACK_N, op1.TRACK_F, op1.TRACK_O}) == 3
    assert op1.TRACK_O == "VESTA-ORACLE-ASSISTED"


def test_core_build_has_study_a_and_runtime_fences(tmp_path: Path) -> None:
    op1.build_core(REPO, tmp_path)
    import json

    ledger = json.loads(
        (tmp_path / "study_ledger_bifurcation_freeze.json").read_text("utf-8")
    )
    runtime = json.loads(
        (tmp_path / "runtime_absence_report.json").read_text("utf-8")
    )
    assert ledger["TRACK_F_CHANGED"] is False
    assert ledger["C2_PRESERVED"] is True
    assert ledger["STUDY_A_GT_BLIND"]["EI1_REQUESTABLE"] is False
    assert runtime["N_ORTHRUS_RUNTIME_INVOCATIONS"] == 0
    assert runtime["N_TRACK_O_RUNTIME_INVOCATIONS"] == 0


def test_core_build_is_deterministic(tmp_path: Path) -> None:
    a = op1.build_core(REPO, tmp_path / "a")
    b = op1.build_core(REPO, tmp_path / "b")
    assert a["core_bundle_digest"] == b["core_bundle_digest"]

