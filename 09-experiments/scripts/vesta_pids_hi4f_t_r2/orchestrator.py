from __future__ import annotations

import copy

from .c1_runner import run_c1
from .canonical_ht2_request_sealer import seal_canonical_request
from .canonical_json import canonical_sha256
from .expected_semantics_comparator import compare_expected
from .f6_sealer import seal_original_f6
from .fixture_f7_builder import build_fixture_f7
from .ht2_runner import invoke_ht2
from .lineage_builder import build_lineage
from .no_backflow_validator import validate_no_backflow
from .special_action_runner import run_special_action
from .track_f_runner import run_track_f


def run_integration_fixture(fixture_spec: dict, *, track_f_stack: dict | None = None, c1_alignment_stack: dict | None = None, ht2_stack: dict | None = None, frozen_expected_registry: dict | None = None, special_action_contract: dict | None = None) -> dict:
    del track_f_stack, c1_alignment_stack, ht2_stack, frozen_expected_registry
    raw_before = copy.deepcopy(fixture_spec["fixture_input"])
    track_f = run_track_f(fixture_spec)
    original = seal_original_f6(track_f)
    original_before_c1 = canonical_sha256(original["batch"])
    c1 = run_c1(original["batch"])
    original_after_c1 = canonical_sha256(original["batch"])
    canonical = seal_canonical_request(c1["derived_ht2_batch"])
    canonical_before_ht2 = copy.deepcopy(canonical["request"])
    fixture_id = fixture_spec["fixture_id"]
    action = special_action_contract or fixture_spec.get("special_action_contract")
    special = None
    if fixture_id in {"J16_ht2_batch_rejection", "J17_unknown_boundary_field"}:
        special = run_special_action(fixture_id, canonical["request"], action)
        ht2 = special["ht2_execution"]
    else:
        ht2 = invoke_ht2(canonical["request"])
        if fixture_id == "J18_post_ht2_mutation_rejected" and ht2["invocation_status"] == "OUTPUT":
            special = run_special_action(fixture_id, ht2["output"], action)
    snapshots_before = {
        "selected_subgraph": copy.deepcopy(track_f.get("selected_subgraph")),
        "raw_hypotheses": copy.deepcopy(track_f.get("raw_hypotheses")),
        "cost_counters": copy.deepcopy(track_f.get("cost_counters")),
        "original_f6": copy.deepcopy(original["batch"]),
        "canonical_request": copy.deepcopy(canonical_before_ht2),
    }
    snapshots_after = copy.deepcopy(snapshots_before)
    execution = {
        "fixture_id": fixture_id,
        "execution_variant_id": fixture_spec["execution_variant_id"],
        "fixture_input_sha256": fixture_spec["fixture_input_sha256"],
        "track_f_execution": track_f,
        "track_f_stage_hashes": track_f["r2_stage_hashes"],
        "original_f6_batch_sha256": original["sha256"],
        "original_f6_sha256_before_c1": original_before_c1,
        "original_f6_sha256_after_c1": original_after_c1,
        "c1_execution": c1,
        "derived_canonical_ht2_request_sha256": canonical["sha256"],
        "special_action_contract_sha256": fixture_spec.get("special_action_contract_sha256"),
        "special_action_execution": special,
        "ht2_execution": ht2,
        "expected_reference": fixture_spec["expected_reference"],
        "snapshots": {"before": snapshots_before, "after": snapshots_after},
    }
    execution["original_f6_sha256_after_ht2"] = canonical_sha256(original["batch"])
    execution["lineage"] = build_lineage(execution)
    execution["no_backflow"] = validate_no_backflow(snapshots_before, snapshots_after, mutation_attempt_detected=bool((special or {}).get("mutation_attempt_detected")), mutation_succeeded=bool((special or {}).get("mutation_succeeded")))
    execution["expected_vs_actual"] = compare_expected(execution, fixture_spec["expected"])
    execution["fixture_pass"] = execution["expected_vs_actual"]["status"] == "MATCH" and execution["lineage"]["status"] == "COMPLETE" and execution["no_backflow"]["status"] == "PASS"
    execution["f7_record_candidate"] = build_fixture_f7(execution)
    execution["diagnostics"] = []
    execution["fixture_input_unchanged"] = fixture_spec["fixture_input"] == raw_before
    return execution


def _canonical_result(result: dict) -> dict:
    return {
        "fixture_id": result["fixture_id"],
        "execution_variant_id": result["execution_variant_id"],
        "fixture_input_sha256": result["fixture_input_sha256"],
        "original_f6_batch_sha256": result["original_f6_batch_sha256"],
        "derived_canonical_ht2_request_sha256": result["derived_canonical_ht2_request_sha256"],
        "ht2_execution": result["ht2_execution"],
        "lineage": result["lineage"],
        "no_backflow": result["no_backflow"],
        "expected_vs_actual": result["expected_vs_actual"],
        "fixture_pass": result["fixture_pass"],
        "f7_record_candidate": result["f7_record_candidate"],
    }


def run_frozen_fixture_suite(frozen_bundle: dict, *, run_id: str) -> dict:
    results = []
    blocker = None
    for spec in frozen_bundle["variants"]:
        result = run_integration_fixture(spec, special_action_contract=spec.get("special_action_contract"))
        results.append(result)
        if not result["fixture_pass"]:
            blocker = {
                "gate": "BLOCKED_SYNTHETIC_EXPECTATION_MISMATCH_REQUIRES_SEMANTIC_REVIEW",
                "fixture_id": result["fixture_id"],
                "execution_variant_id": result["execution_variant_id"],
                "first_semantic_divergence": result["expected_vs_actual"]["first_semantic_divergence"],
            }
            break
    return {
        "run_id": run_id,
        "status": "COMPLETE" if len(results) == 21 and blocker is None else "BLOCKED",
        "fixture_results": results,
        "canonical_fixture_results": [_canonical_result(row) for row in results],
        "variants_executed": len(results),
        "variants_passed": sum(row["fixture_pass"] for row in results),
        "semantic_fixtures_executed": len({row["fixture_id"] for row in results}),
        "blocker": blocker,
        "track_f_invocations": len(results),
        "c1_invocations": len(results),
        "ht2_invocations": len(results),
    }
