from __future__ import annotations

import copy
from pathlib import Path

from vesta_pids_hi4f_i import run_track_f_core

from .canonical_json import canonical_sha256, load_json
from .constants import HI4F_CHARTER_SHA256, HT1_SEMANTICS_SHA256
from .result_types import R2ContractError


def _root() -> Path:
    return Path(__file__).resolve().parents[3]


def _authority(profile: str) -> dict:
    if profile == "UNKNOWN":
        return {}
    cardinality = "MULTI_ALLOWED" if profile == "MULTI_CAUSAL_ROUTE" else "EXACTLY_ONE"
    material = {"profile": profile, "question_type": "CAUSAL_ROUTE", "cardinality_statement": cardinality, "source": "FROZEN_FX1_R1_MATERIALIZATION_RECIPE"}
    return {
        "CAUSAL_ROUTE": {
            "authority_reference": f"VESTA-HI4F-T-R2:{profile}",
            "authority_hash": canonical_sha256(material),
            "authority_type": "FROZEN_SCENARIO_CHARTER",
            "scope_of_authority": "SYNTHETIC_FIXTURE_ONLY",
            "cardinality_statement": cardinality,
            "result_blind": True,
            "ground_truth_independent": True,
        }
    }


def _charter_bundle(profile: str) -> dict:
    question_registry = load_json(_root() / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1/investigation_question_type_registry.json")
    question_registry["question_types"] = [row["question_type"] for row in question_registry["entries"]]
    return {
        "ht1_semantics_manifest_hash": HT1_SEMANTICS_SHA256,
        "question_registry": question_registry,
        "authority_registry": _authority(profile),
        "hi4f_charter_hash": HI4F_CHARTER_SHA256,
    }


def run_track_f(fixture_spec: dict) -> dict:
    raw = fixture_spec["fixture_input"]
    before = copy.deepcopy(raw)
    try:
        result = run_track_f_core(raw, charter_bundle=_charter_bundle(fixture_spec.get("authority_profile", "UNKNOWN")))
    except Exception as exc:
        raise R2ContractError("BLOCKED_TRACK_F_RUNTIME_ON_FROZEN_FIXTURE", detail=repr(exc)) from exc
    if raw != before:
        raise R2ContractError("FAIL_UPSTREAM_STACK_DRIFT", detail="Track F mutated fixture input")
    result["r2_stage_hashes"] = {
        "F0": canonical_sha256(result.get("validated_input_summary")),
        "F1": canonical_sha256(result.get("focal_triggers")),
        "F2": canonical_sha256(result.get("raw_slots")),
        "F3": canonical_sha256(result.get("trace_proposals")),
        "F4": canonical_sha256(result.get("selected_subgraph")),
        "F5": canonical_sha256(result.get("raw_hypotheses")),
    }
    return result

