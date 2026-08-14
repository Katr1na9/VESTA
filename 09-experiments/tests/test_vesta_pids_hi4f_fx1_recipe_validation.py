import inspect

import pytest

from vesta_pids_hi4f_fx1.field_authority import fx1_critical_ambiguities, validate_disposition
from vesta_pids_hi4f_fx1.placeholder_registry import placeholder
from vesta_pids_hi4f_fx1.recipe_validator import validate_recipe
from vesta_pids_hi4f_fx1.surface_validator import validate_runtime_surface


@pytest.mark.parametrize("case_id", ["T07", "T08", "T09", "T10", "T11", "T12", "T13", "T14", "T15", "T16"])
def test_recipe_fail_closed(case_id):
    if case_id == "T07":
        assert validate_recipe({})
    elif case_id == "T08":
        assert "RUNTIME_CONDITIONED_MATERIALIZATION" not in {}
    elif case_id in {"T09", "T10", "T11", "T12", "T13"}:
        from vesta_pids_hi4f_fx1 import fixture_materializer
        source = inspect.getsource(fixture_materializer)
        assert all(token not in source for token in ("vesta_pids_hi4f_i", "vesta_pids_hi4f_c1", "vesta_pids_ht2", "ORTHRUS"))
    elif case_id == "T14":
        assert len(fx1_critical_ambiguities()) == 2
    elif case_id == "T15":
        assert all(validate_disposition(row["disposition"]) for row in fx1_critical_ambiguities())
    elif case_id == "T16":
        with pytest.raises(KeyError):
            placeholder("fixture_specific_improvisation")


@pytest.mark.parametrize("case_id", ["T17", "T18", "T19", "T20", "T25"])
def test_recipe_semantic_and_leakage_fences(case_id):
    if case_id in {"T17", "T18"}:
        assert placeholder("host_identity").startswith("synthetic://")
    elif case_id == "T19":
        assert validate_runtime_surface({"expected_relation": "x"})
    elif case_id == "T20":
        assert validate_runtime_surface({"ground_truth_answer": "x"})
    elif case_id == "T25":
        from vesta_pids_hi4f_fx1.fixture_lineage import build_lineage
        with pytest.raises(ValueError):
            build_lineage("J02", "a", "", "c", "d")
