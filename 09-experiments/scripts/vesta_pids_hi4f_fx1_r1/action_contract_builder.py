from __future__ import annotations

import copy

from .authority_composition import compose_special_action
from .canonical_json import canonical_sha256


def build_j16_action() -> dict:
    return compose_special_action("J16_ht2_batch_rejection")


def build_j17_action() -> dict:
    return compose_special_action("J17_unknown_boundary_field")


def build_j18_action() -> dict:
    return {
        "fixture_id": "J18_post_ht2_mutation_rejected",
        "source_authority": "FROZEN_FX1_TEST_T42_T43",
        "source_path": "09-experiments/tests/test_vesta_pids_hi4f_fx1_action_contracts.py",
        "stage": "POST_HT2",
        "target": "$.compiled",
        "mutation": {"op": "replace"},
        "raw_input_mutated": False,
        "executed": False,
    }


def _semantic_canonical(value: dict) -> dict:
    out = copy.deepcopy(value)
    for field in ("nodes", "edges", "events"):
        out["evidence_graph"][field] = sorted(out["evidence_graph"][field], key=lambda row: row["identity"])
    return out


def build_permutation_contract(a: dict, b: dict) -> dict:
    equal = _semantic_canonical(a) == _semantic_canonical(b)
    return {
        "fixture_id": "J19_permuted_order",
        "declared_permutation": "REVERSE_EVIDENCE_GRAPH_NODE_ORDER_ONLY",
        "PERMUTATION_ONLY_DIFFERENCE": equal and a != b,
        "canonical_semantic_sha256_a": canonical_sha256(_semantic_canonical(a)),
        "canonical_semantic_sha256_b": canonical_sha256(_semantic_canonical(b)),
    }


def build_j20_traceability() -> dict:
    return {
        "fixture_id": "J20_mixed_diagnostic_batch",
        "rows": [
            {"category": "UNKNOWN_AUTHORITY_PROFILE", "historical_path": "integration_fixture_registry.json#/rows/19/authority_profile"},
            {"category": "DETERMINISTIC_FULL_DIAGNOSTIC_MATRIX", "historical_path": "integration_fixture_registry.json#/rows/19/expected"},
        ],
        "N_UNREGISTERED_J20_CATEGORIES": 0,
        "runtime_diagnostics_observed": False,
    }

