from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_VA2R_QS1_EXACT_IDENTITY_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_AFTER_QR1_v0.1"
QR1 = ROOT / "09-experiments/results/VESTA_PIDS_QR1_PROSPECTIVE_PROVENANCE_AWARE_ROUTE_SURFACE_QUESTION_TYPE_REGISTRATION_EXTENSION_v0.1"
HT1 = ROOT / "09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1"
MU1R = ROOT / "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1/index_id_to_entity_uuid_binding_table.jsonl"
QTYPE = "PROVENANCE_AWARE_ROUTE_SURFACE"
STACK_ID = "VESTA-HT2E-QUESTION-REGISTRY-EXTENSION-v0.1"
VISIBILITY_ID = "MU1_GT_BLIND_NATURAL_RECONSTRUCTION_v0.1"
sys.path.insert(0, str(ROOT / "09-experiments/scripts"))
import vesta_pids_ht2 as historical_ht2
import vesta_pids_ht2e as ht2e
from vesta_pids_ht2e.constants import HT2_STACK_ID
from vesta_pids_qr1_entrypoint import compile_exact_qr1_slot


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_binding() -> dict[int, str]:
    result = {}
    with MU1R.open("r", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            result[int(row["index_id"])] = row["canonical_entity_uuid"]
    return result


def main() -> None:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "MATCH" if condition else "MISMATCH", "observed": observed})

    run_a = load(OUT / "activation_run_a.json")
    run_b = load(OUT / "activation_run_b.json")
    registry = load(QR1 / "qr1_investigation_question_type_registry.json")
    old_registry = load(HT1 / "investigation_question_type_registry.json")
    visibility = {"visibility_contract_id": VISIBILITY_ID, "ground_truth_visible": False, "evaluator_output_visible": False}
    check("VA2R-IV-01-generator-not-imported", "vesta_pids_va2r" not in sys.modules, "vesta_pids_va2r" in sys.modules)
    check("VA2R-IV-02-dual-byte-match", (OUT / "activation_run_a.json").read_bytes() == (OUT / "activation_run_b.json").read_bytes(), sha(OUT / "activation_run_a.json"))
    check("VA2R-IV-03-stack-id", HT2_STACK_ID == STACK_ID == run_a["activation_stack_id"], HT2_STACK_ID)
    check("VA2R-IV-04-registry-pin", sha(QR1 / "qr1_investigation_question_type_registry.json") == "e30bfc3b83ac2c57cef8e6abab5964d258753aab58d5285d38a268814ba4e4a8", sha(QR1 / "qr1_investigation_question_type_registry.json"))
    check("VA2R-IV-05-surface-6-12", run_a["qs1_surface"]["declaration_nodes"] == 6 and run_a["qs1_surface"]["declaration_events"] == 12 and run_a["qs1_surface"]["status"] == "MATCH", run_a["qs1_surface"])
    check("VA2R-IV-06-partition-set", set(run_a["partitions"]) == {"graph_6", "graph_11", "graph_12", "graph_13"}, sorted(run_a["partitions"]))

    recomputed_counts = {"n_slots": 0, "n_trace_hypotheses": 0, "n_pairwise": 0, "n_competition_sets": 0, "n_resolutions": 0, "n_final_outputs": 0}
    identity_ok = True
    old_reject_ok = True
    binding = load_binding()
    projection_ok = True
    for partition_name in sorted(run_a["partitions"]):
        partition = run_a["partitions"][partition_name]
        raw_slot = partition["raw_slot"]
        compiled_slot = compile_exact_qr1_slot(raw_slot, declared_mechanism_question_type=QTYPE,
            question_registry=registry, visibility_contract=visibility, authority_registry={})
        check(f"VA2R-IV-slot-{partition_name}", compiled_slot == partition["compiled_slot"], compiled_slot["slot_status"])
        old = historical_ht2.compile_investigation_slot(raw_slot, question_registry=old_registry,
            visibility_contract=visibility, authority_registry={})
        old_reject_ok = old_reject_ok and old["slot_status"] == "INVALID_SLOT" and [d["diagnostic_code"] for d in old["diagnostics"]] == ["UNREGISTERED_QUESTION_TYPE"]
        hypotheses = [ht2e.compile_trace_hypothesis(raw, compiled_slot=compiled_slot,
            evidence_index=partition["evidence_index"], question_registry=registry, visibility_contract=visibility)
            for raw in partition["raw_hypotheses"]]
        check(f"VA2R-IV-hypotheses-{partition_name}", hypotheses == partition["hypotheses"] and all(h["completeness_status"] == "COMPLETE" for h in hypotheses), [h["completeness_status"] for h in hypotheses])
        slot_registry = {compiled_slot["investigation_slot_id"]: compiled_slot, compiled_slot["slot_key"]: compiled_slot}
        relations = [ht2e.classify_hypothesis_pair(hypotheses[i], hypotheses[j], compiled_slot_registry=slot_registry)
                     for i in range(len(hypotheses)) for j in range(i + 1, len(hypotheses))]
        check(f"VA2R-IV-relations-{partition_name}", relations == partition["relations"] and all(r["primary_relation"] == "COMPETING_EXCLUSIVE" for r in relations), len(relations))
        competition = ht2e.build_natural_competition_sets(hypotheses, relations, compiled_slot_registry=slot_registry)
        check(f"VA2R-IV-competition-{partition_name}", competition["competition_sets"] == partition["competition_sets"] and len(competition["formed_sets"]) == 1, competition["competition_sets"][0]["formation_status"])
        members = [h for h in hypotheses if h["hypothesis_id"] in set(competition["formed_sets"][0]["member_hypothesis_ids"])]
        resolved = min(members, key=lambda h: (h["ordered_trace_steps"][0]["timestamp_or_interval"], h["canonical_hypothesis_hash"]))
        check(f"VA2R-IV-resolution-{partition_name}", resolved["hypothesis_id"] == partition["resolved_hypothesis_id"], resolved["hypothesis_id"])
        projected = run_a["projected_outputs"][partition_name]
        step = resolved["ordered_trace_steps"][0]
        projection_ok = projection_ok and projected["source_canonical_entity_uuid"] == binding[int(step["subject_id"])] and projected["focal_canonical_entity_uuid"] == binding[int(step["object_id"])] and projected["projection_stage"] == "POST_HT2E_RESOLUTION"
        objects = [compiled_slot] + hypotheses + competition["competition_sets"] + [projected]
        identity_ok = identity_ok and all(obj.get("question_type") == QTYPE for obj in objects)
        recomputed_counts["n_slots"] += 1
        recomputed_counts["n_trace_hypotheses"] += len(hypotheses)
        recomputed_counts["n_pairwise"] += len(relations)
        recomputed_counts["n_competition_sets"] += len(competition["competition_sets"])
        recomputed_counts["n_resolutions"] += 1
        recomputed_counts["n_final_outputs"] += 1
    check("VA2R-IV-27-historical-rejection", old_reject_ok, old_reject_ok)
    check("VA2R-IV-28-exact-identity", identity_ok, identity_ok)
    check("VA2R-IV-29-projection-after-resolution", projection_ok and run_a["fences"]["mu1r_loaded_after_all_resolutions"], projection_ok)
    check("VA2R-IV-30-participation", recomputed_counts == run_a["participation"] == {"n_slots": 4, "n_trace_hypotheses": 12, "n_pairwise": 13, "n_competition_sets": 4, "n_resolutions": 4, "n_final_outputs": 4}, recomputed_counts)
    invocation = run_a["invocation"]
    check("VA2R-IV-31-full-invocation", all(invocation[key] for key in ("qs1_mechanism_actually_invoked", "ht2e_actually_invoked", "evidencegraph_invoked", "investigationslot_invoked", "tracehypothesis_invoked", "pairwise_invoked", "competition_invoked", "resolution_invoked", "final_projection_invoked", "exact_identity_preserved_through_path")) and not invocation["historical_ht2_v01_activation"] and not invocation["natural_path_direct_dependency_only"], invocation)
    fences = run_a["fences"]
    check("VA2R-IV-32-forbidden-paths-zero", all(fences[key] in (0, False) for key in ("identity_laundering", "causal_route_fallback", "other_declared_mapping", "reasoning_gt_reads", "fate_reads", "score_tuning_reads", "paired_evaluator_executed", "mb3_executed", "orthrus_comparison_executed", "poi_expansions", "detection_rerun", "qs1_rules_edited", "qr1_rules_edited", "at_most_one_rewritten")), fences)
    phase0 = load(OUT / "phase0_freeze_manifest.json")
    check("VA2R-IV-33-phase0-before-runtime", phase0["status"] == "FROZEN_PASS" and not phase0["runtime_outputs_present_at_freeze"], phase0["status"])
    preserved = load(OUT / "qr1_qs1_va2_preservation.json")
    current_old = {p.name: sha(p) for p in sorted((ROOT / "09-experiments/scripts/vesta_pids_ht2").glob("*.py"))}
    current_new = {p.name: sha(p) for p in sorted((ROOT / "09-experiments/scripts/vesta_pids_ht2e").glob("*.py"))}
    check("VA2R-IV-34-historical-bytes", preserved["historical_source_sha256"]["vesta_pids_ht2"] == current_old and preserved["historical_source_sha256"]["vesta_pids_ht2e"] == current_new, {"old": len(current_old), "new": len(current_new)})

    report = {"work_order": run_a["work_order"], "verifier": "independent VA2R verifier",
        "generator_module_imported": "vesta_pids_va2r" in sys.modules,
        "ht2e_and_historical_ht2_directly_invoked": True, "checks": checks,
        "n_checks": len(checks), "n_match": sum(c["status"] == "MATCH" for c in checks),
        "n_mismatch": sum(c["status"] != "MATCH" for c in checks)}
    report["status"] = "MATCH" if report["n_mismatch"] == 0 else "MISMATCH"
    (OUT / "independent_verifier_report.json").write_bytes(canonical(report))
    print(json.dumps({"status": report["status"], "checks": f"{report['n_match']}/{report['n_checks']}"}, sort_keys=True))
    if report["status"] != "MATCH":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
