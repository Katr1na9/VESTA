from .canonical_json import canonical_sha256
from .field_authority import unresolved_critical_fields
from .recipe_validator import validate_recipe
from .result_types import MaterializationResult


def materialize_fixture(fixture_contract: dict, *, materialization_recipe: dict, field_authority_registry: dict, synthetic_namespace_contract: dict, placeholder_registry: dict, frozen_contract_bundle: dict) -> dict:
    fixture_id = fixture_contract.get("fixture_id", "UNKNOWN")
    ambiguities = unresolved_critical_fields(field_authority_registry)
    errors = validate_recipe(materialization_recipe)
    if ambiguities or errors:
        result = MaterializationResult(
            materialization_status="BLOCKED_AMBIGUOUS",
            fixture_id=fixture_id,
            source_contract_sha256=frozen_contract_bundle.get("source_contract_sha256"),
            recipe_sha256=None,
            diagnostics=tuple(sorted({*("AMBIGUOUS_MATERIALIZATION_CRITICAL" for _ in ambiguities), *errors})),
        )
        return result.as_dict()
    raw = materialization_recipe.get("preregistered_raw_track_f_input")
    if not isinstance(raw, dict):
        return MaterializationResult(materialization_status="BLOCKED_AMBIGUOUS", fixture_id=fixture_id, diagnostics=("missing_preregistered_raw_input",)).as_dict()
    result = MaterializationResult(
        materialization_status="MATERIALIZED_EXECUTABLE",
        fixture_id=fixture_id,
        source_contract_sha256=frozen_contract_bundle.get("source_contract_sha256"),
        recipe_sha256=canonical_sha256(materialization_recipe),
        executable_raw_input=raw,
        executable_raw_input_sha256=canonical_sha256(raw),
        diagnostics=(),
    )
    return result.as_dict()


def materialize_fixture_bundle(fixture_specs: list[dict], *, materialization_contract_bundle: dict) -> dict:
    global_ambiguities = unresolved_critical_fields(materialization_contract_bundle.get("field_authority_registry", {}))
    if global_ambiguities:
        return {
            "status": "BLOCKED_AMBIGUOUS_NO_PARTIAL_FREEZE",
            "materialized": 0,
            "required": len(fixture_specs),
            "diagnostics": global_ambiguities,
        }
    results = [materialize_fixture(spec["contract"], materialization_recipe=spec["recipe"], field_authority_registry=spec["field_authority_registry"], synthetic_namespace_contract=materialization_contract_bundle["synthetic_namespace_contract"], placeholder_registry=materialization_contract_bundle["placeholder_registry"], frozen_contract_bundle=spec["frozen_contract_bundle"]) for spec in fixture_specs]
    return {"status": "MATERIALIZED" if all(r["materialization_status"] == "MATERIALIZED_EXECUTABLE" for r in results) else "BLOCKED", "materialized": sum(r["materialization_status"] == "MATERIALIZED_EXECUTABLE" for r in results), "required": len(results), "results": results}
