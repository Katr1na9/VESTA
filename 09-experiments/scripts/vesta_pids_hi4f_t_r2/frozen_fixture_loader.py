from __future__ import annotations

import copy
from pathlib import Path

from .canonical_json import file_sha256, load_json
from .constants import FIXTURE_IDS
from .result_types import R2ContractError


BUNDLE_REL = Path("09-experiments/fixtures/VESTA_PIDS_HI4F_T_R2_EXECUTABLE_SYNTHETIC_FIXTURES_v0.1")
FX1_R1_REL = Path("09-experiments/results/VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_MATERIALIZATION_RETRY_v0.1")
HISTORICAL_FIXTURE_REL = Path("09-experiments/fixtures/VESTA_PIDS_HI4F_T_SYNTHETIC_INTEGRATION_v0.1")
HISTORICAL_R1_REL = Path("09-experiments/results/VESTA_PIDS_HI4F_T_R1_TRACK_F_C1_HT2_SYNTHETIC_INTEGRATION_REPLAY_v0.1")


def _semantic_manifest(directory: Path, suffix: str = "") -> dict:
    name = f"semantic_manifest{suffix}.json"
    return load_json(directory / name)


def _authority_profile(directory: Path, suffix: str = "") -> str:
    return str(_semantic_manifest(directory, suffix).get("authority_profile", "UNKNOWN"))


def load_frozen_bundle(root: Path, *, selected_fixture_ids: list[str] | None = None) -> dict:
    if selected_fixture_ids is not None and tuple(selected_fixture_ids) != FIXTURE_IDS:
        raise R2ContractError("FAIL_FAVORABLE_SUBSET_SELECTION")
    manifest_path = root / FX1_R1_REL / "r2_executable_fixture_bundle_manifest.json"
    manifest = load_json(manifest_path)
    expected_rows = {row["fixture_id"]: row for row in load_json(root / HISTORICAL_R1_REL / "j01_j20_fixture_registry.json")["rows"]}
    fixtures: list[dict] = []
    variants: list[dict] = []
    for fixture_id in FIXTURE_IDS:
        if fixture_id == "J01_complete_single":
            input_path = root / HISTORICAL_FIXTURE_REL / fixture_id / "fixture.json"
            spec = {
                "fixture_id": fixture_id,
                "execution_variant_id": "J01",
                "fixture_input_path": input_path.relative_to(root).as_posix(),
                "fixture_input_sha256": file_sha256(input_path),
                "fixture_input": load_json(input_path),
                "authority_profile": "EXCLUSIVE_CAUSAL_ROUTE",
                "expected": expected_rows[fixture_id]["expected"],
                "expected_reference": expected_rows[fixture_id]["path"],
                "special_action_contract": None,
            }
            fixtures.append({"fixture_id": fixture_id, "variant_ids": ["J01"]})
            variants.append(spec)
            continue
        directory = root / BUNDLE_REL / fixture_id
        suffixes = ["_a", "_b"] if fixture_id == "J19_permuted_order" else [""]
        fixture_variants: list[str] = []
        for suffix in suffixes:
            variant_id = "J19-A" if suffix == "_a" else "J19-B" if suffix == "_b" else fixture_id.split("_")[0]
            input_path = directory / f"fixture_input{suffix}.json"
            action_path = directory / ("mutation_action_contract.json" if fixture_id == "J18_post_ht2_mutation_rejected" else "action_contract.json")
            action = load_json(action_path) if action_path.is_file() else None
            spec = {
                "fixture_id": fixture_id,
                "execution_variant_id": variant_id,
                "fixture_input_path": input_path.relative_to(root).as_posix(),
                "fixture_input_sha256": file_sha256(input_path),
                "fixture_input": load_json(input_path),
                "authority_profile": _authority_profile(directory, suffix),
                "semantic_manifest": _semantic_manifest(directory, suffix),
                "materialization_recipe": load_json(directory / "materialization_recipe.json"),
                "expected": expected_rows[fixture_id]["expected"],
                "expected_reference": expected_rows[fixture_id]["path"],
                "special_action_contract": action,
                "special_action_contract_sha256": file_sha256(action_path) if action_path.is_file() else None,
            }
            fixture_variants.append(variant_id)
            variants.append(spec)
        fixtures.append({"fixture_id": fixture_id, "variant_ids": fixture_variants})
    return {"manifest": copy.deepcopy(manifest), "fixtures": fixtures, "variants": variants}

