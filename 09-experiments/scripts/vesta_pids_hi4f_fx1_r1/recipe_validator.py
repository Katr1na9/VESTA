from __future__ import annotations

from .field_authority import validate_field_authority_map
from .recipe_schema import REQUIRED_RECIPE_FIELDS


FORBIDDEN_MARKERS = ("FUZZY_ALIAS", "AD_HOC_PLACEHOLDER", "GROUND_TRUTH_CORRECT")


def validate_recipe(recipe: dict) -> dict:
    missing = REQUIRED_RECIPE_FIELDS - set(recipe)
    if missing:
        raise ValueError(f"missing recipe fields: {sorted(missing)}")
    validate_field_authority_map(recipe["field_authority_map"])
    flat = str(recipe)
    if any(marker in flat for marker in FORBIDDEN_MARKERS):
        raise ValueError("forbidden recipe marker")
    if not recipe["synthetic_namespace_rule"].startswith("synthetic://vesta/hi4f-fx1-r1/"):
        raise ValueError("invalid synthetic namespace")
    return {"status": "VALID", "fixture_id": recipe["source_fixture_id"]}

