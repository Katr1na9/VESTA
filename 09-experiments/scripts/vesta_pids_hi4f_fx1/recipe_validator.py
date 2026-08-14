from .constants import FORBIDDEN_RUNTIME_KEYS
from .field_authority import unresolved_critical_fields
from .recipe_schema import REQUIRED_RECIPE_FIELDS


def validate_recipe(recipe: dict) -> list[str]:
    errors = [f"missing:{key}" for key in sorted(REQUIRED_RECIPE_FIELDS - recipe.keys())]
    if unresolved_critical_fields({"rows": list(recipe.get("field_authority_map", []))}):
        errors.append("ambiguous_materialization_critical")
    lowered = {str(k).lower() for k in recipe}
    if lowered & FORBIDDEN_RUNTIME_KEYS:
        errors.append("expected_result_on_runtime_surface")
    return errors
