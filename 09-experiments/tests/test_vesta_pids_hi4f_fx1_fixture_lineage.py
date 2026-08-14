import pytest

from vesta_pids_hi4f_fx1.fixture_lineage import build_lineage
from vesta_pids_hi4f_fx1.synthetic_namespace import is_synthetic_identity, synthetic_identity


@pytest.mark.parametrize("case_id", ["T46", "T48", "T49"])
def test_lineage_and_surface(case_id):
    if case_id == "T46":
        assert not is_synthetic_identity("undeclared-category")
    elif case_id == "T48":
        assert is_synthetic_identity(synthetic_identity("J02", "node"))
    else:
        assert all(token not in synthetic_identity("J02", "node").lower() for token in ("cadets", "ground_truth", "/u5/"))


def test_lineage_complete_when_all_hashes_exist():
    row = build_lineage("J02", "a", "b", "c", "d")
    assert row["derived_executable_input_sha256"] == "c"
