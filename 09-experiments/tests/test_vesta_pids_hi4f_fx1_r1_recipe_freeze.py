import pytest

from vesta_pids_hi4f_fx1_r1.recipe_freezer import RecipeFreezer
from vesta_pids_hi4f_fx1_r1.recipe_validator import validate_recipe
from vesta_pids_hi4f_fx1_r1_test_support import minimal_recipe


def test_t23_recipe_must_precede_input():
    freezer = RecipeFreezer()
    with pytest.raises(ValueError):
        freezer.assert_frozen_before_input("J02_exclusive_competitors")


def test_t24_frozen_recipe_cannot_change():
    freezer = RecipeFreezer()
    recipe = minimal_recipe("J02_exclusive_competitors")
    freezer.freeze(recipe)
    changed = dict(recipe, recipe_version="v2")
    with pytest.raises(ValueError):
        freezer.assert_unchanged(changed)


def test_t25_critical_ambiguity_rejected():
    recipe = minimal_recipe("J02_exclusive_competitors")
    recipe["field_authority_map"]["$.x"] = "AMBIGUOUS_MATERIALIZATION_CRITICAL"
    with pytest.raises(ValueError):
        validate_recipe(recipe)


@pytest.mark.parametrize("bad", ["FUZZY_ALIAS", "AD_HOC_PLACEHOLDER", "GROUND_TRUTH_CORRECT"])
def test_t26_t28_forbidden_recipe_markers(bad):
    recipe = minimal_recipe("J02_exclusive_competitors")
    recipe["identity_recipe"] = bad
    with pytest.raises(ValueError):
        validate_recipe(recipe)


def test_t56_valid_recipe_freezes():
    freezer = RecipeFreezer()
    recipe = minimal_recipe("J02_exclusive_competitors")
    assert freezer.freeze(recipe)["status"] == "FROZEN"

