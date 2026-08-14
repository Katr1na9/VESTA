from __future__ import annotations

from .canonical_json import canonical_sha256
from .recipe_validator import validate_recipe


class RecipeFreezer:
    def __init__(self):
        self._hashes: dict[str, str] = {}

    def freeze(self, recipe: dict) -> dict:
        validate_recipe(recipe)
        fixture_id = recipe["source_fixture_id"]
        digest = canonical_sha256(recipe)
        if fixture_id in self._hashes and self._hashes[fixture_id] != digest:
            raise ValueError("recipe changed after freeze")
        self._hashes[fixture_id] = digest
        return {"fixture_id": fixture_id, "recipe_sha256": digest, "status": "FROZEN"}

    def assert_frozen_before_input(self, fixture_id: str) -> None:
        if fixture_id not in self._hashes:
            raise ValueError("recipe not frozen before input generation")

    def assert_unchanged(self, recipe: dict) -> None:
        fixture_id = recipe["source_fixture_id"]
        self.assert_frozen_before_input(fixture_id)
        if canonical_sha256(recipe) != self._hashes[fixture_id]:
            raise ValueError("recipe changed after input generation")

    @property
    def hashes(self) -> dict[str, str]:
        return dict(self._hashes)

