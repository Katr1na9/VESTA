from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class MaterializationResult:
    materialization_status: str
    fixture_id: str
    source_contract_sha256: str | None = None
    recipe_sha256: str | None = None
    executable_raw_input: dict[str, Any] | None = None
    executable_raw_input_sha256: str | None = None
    semantic_manifest: dict[str, Any] | None = None
    lineage: dict[str, Any] | None = None
    action_contract_reference: dict[str, Any] | None = None
    diagnostics: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        return {
            "materialization_status": self.materialization_status,
            "fixture_id": self.fixture_id,
            "source_contract_sha256": self.source_contract_sha256,
            "recipe_sha256": self.recipe_sha256,
            "executable_raw_input": self.executable_raw_input,
            "executable_raw_input_sha256": self.executable_raw_input_sha256,
            "semantic_manifest": self.semantic_manifest,
            "lineage": self.lineage,
            "action_contract_reference": self.action_contract_reference,
            "diagnostics": list(self.diagnostics),
        }
