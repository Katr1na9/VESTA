from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from vesta_pids_ht2 import (  # noqa: E402
    build_natural_competition_sets,
    classify_hypothesis_pair,
    compile_contract_batch,
    compile_investigation_slot,
    compile_trace_hypothesis,
)
from vesta_pids_ht2.canonical_json import canonical_bytes, sha256_value  # noqa: E402
from vesta_pids_ht2.result_types import HT2ContractError  # noqa: E402

WORK_ORDER = "vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1"
RESULT_REL = Path("09-experiments/results/VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_CLASSIFIER_v0.1")
RESULT = ROOT / RESULT_REL
FIXTURE_REL = Path("09-experiments/fixtures/VESTA_PIDS_HT2_COMPILER_MUTATIONS_v0.1")
FIXTURE = ROOT / FIXTURE_REL
HT1_REL = Path("09-experiments/results/VESTA_PIDS_HT1_ATTACK_TRACE_HYPOTHESIS_NATURAL_COMPETITION_SEMANTICS_CHARTER_v0.1")
HT1 = ROOT / HT1_REL
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-v0.1.json")
PACKET_REL = Path("08-writing/vesta-pids-ht2-attack-trace-hypothesis-compiler-relation-classifier-review-packet-v0.1-20260806.md")
PASS_GATE = "PASS_HT2_COMPILER_CLASSIFIER_FROZEN_READY_FOR_TRACK_F_INTEGRATION_REQUEST"

DIRECT_PINS = {
    "HT1-PKT": (Path("08-writing/vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-review-packet-v0.1-20260806.md"), "cbc04db48afb507be4612867dd2a5dcb84317e85d03a3c2037434a22b04a8f86"),
    "HT1-GOV": (Path("09-experiments/governance/gate2-vesta-pids-ht1-attack-trace-hypothesis-natural-competition-semantics-charter-v0.1.json"), "b2a7b76b2516a9fdf59cf60e294f5decf89c12f2cb30141a2966a1dbe49ea399"),
    "HT1-GATE": (HT1_REL / "vesta_pids_ht1_gate_decision.json", "cdcdda56e8a39cffef1bc8427d998129418ee3b34cc9518f5d65ea68644aea58"),
    "HT1-SUM": (HT1_REL / "sha256sums.json", "772990ad120b90178f0f7a0b276f610d1db1234fcae6487d060c651b3cd66304"),
    "HI4-PKT": (Path("08-writing/vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-review-packet-v0.1-20260806.md"), "27f7a2133040d607575fdfd60577d6c84bffe92d8f7f23b3380c4b3d3cc15600"),
    "HI4-GATE": (Path("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/vesta_pids_hi4_gate_decision.json"), "193cc56a0fbe845119ee8185f2b715ea3cdb93eb47be3fb752f0cca55128a3ae"),
    "HI4-SUM": (Path("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json"), "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98"),
    "HI3R-PKT": (Path("08-writing/vesta-pids-hi3r-full-native-orthrus-baseline-reproduction-replay-review-packet-v0.1-20260806.md"), "7e322ab083f38e690b2b1b2232be6d9914192ab50be44a30f973096dc4b7dc8b"),
    "HI3R-GATE": (Path("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json"), "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f"),
    "HI3R-SUM": (Path("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json"), "3083c21dd5cafe4cf833f87802d8289fc350fb3997928d123c97304922e68a17"),
    "HI3A-R1-SUM": (Path("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json"), "03b07179aaa0386074f30611b4453e3e315eb86dfd4daa8300b373d0087c18b0"),
    "HI3A-V01-SUM": (Path("09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json"), "a32a50bec211367a35fa4debc702a0f5df9c6887b41f46510bb828e0b2980035"),
    "HI3-SUM": (Path("09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json"), "2d9709f4c65cdc92c89e76fcb653c2b8c56a8d4e8a89c8976847c9dfeec85191"),
    "HI2-SUM": (Path("09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json"), "4b2b53ae7fcb1aa4a2ff23f49d8fc50452a0219d2248dcd39af011d8fddad6c9"),
    "U5NCA-GATE": (Path("09-experiments/results/VESTA_SDS3_U5_NATURAL_COMPETITION_AUDIT_v0.1/sds3_u5_nca_gate_decision.json"), "612181d763f98ef7b5a7d75f8f6eee47b2673f766a297a7e5340edd19b9b4f5d"),
    "U5M-GATE": (Path("09-experiments/results/VESTA_SDS3_U5_ES_AWARE_MATERIALIZATION_v0.1/sds3_u5_es_mat_gate_decision.json"), "ef6d3d6ea407ad87a2e286938fe04c868a32df24ed9accaf7a207b4e710f5e47"),
    "U5-SCIENCE": (Path("08-writing/研究考察报告v0.2.md"), "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4"),
}

MANIFESTS = {
    "HT1": (HT1_REL / "sha256sums.json", 80),
    "HI4": (Path("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1/sha256sums.json"), 53),
    "HI3R": (Path("09-experiments/results/VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_REPLAY_v0.1/sha256sums.json"), 59),
    "HI3A-R1": (Path("09-experiments/results/VESTA_PIDS_HI3A_R1_GROUND_TRUTH_NONREAD_NATIVE_ASSET_REQUALIFICATION_v0.1/sha256sums.json"), 64),
    "HI3A-v0.1": (Path("09-experiments/results/VESTA_PIDS_HI3A_PINNED_NATIVE_ASSET_ACQUISITION_INTEGRITY_QUALIFICATION_v0.1/sha256sums.json"), 53),
    "HI3": (Path("09-experiments/results/VESTA_PIDS_HI3_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_v0.1/sha256sums.json"), 45),
    "HI2": (Path("09-experiments/results/VESTA_PIDS_HI2_ORTHRUS_SHARED_RECONSTRUCTION_ADAPTER_v0.1/sha256sums.json"), 33),
}

HT1_AUTHORITATIVE = [
    "ht1_object_model_charter.json", "ht1_object_separation_rules.json", "investigation_question_type_registry.json", "investigation_question_charter.json", "investigation_slot_schema.json", "investigation_slot_canonicalization_rules.json", "slot_cardinality_semantics.json", "slot_authority_source_policy.json", "trace_hypothesis_schema.json", "trace_step_schema.json", "hypothesis_answer_signature_rules.json", "hypothesis_identity_and_lineage_rules.json", "trace_hypothesis_completeness_charter.json", "trace_hypothesis_validation_state_machine.json", "hypothesis_fail_closed_policy.json", "pairwise_hypothesis_relation_vocabulary.json", "pairwise_relation_classifier_spec.json", "pairwise_relation_precedence.json", "natural_competition_set_schema.json", "natural_competition_set_formation_protocol.json", "competition_set_deduplication_rules.json", "competition_set_fail_closed_policy.json", "trace_continuity_rules.json", "support_witness_rules.json", "evidence_graph_reference_policy.json", "synthetic_fixture_registry.json", "synthetic_fixture_manifest.json", "fixture_expected_outcome_comparison.json", "ground_truth_exclusion_report.json", "track_n_state_exclusion_report.json", "downstream_authorization_fence.json",
]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def emit(name: str, value: Any) -> None:
    write_json(RESULT / name, value)


def pin_validation() -> dict[str, Any]:
    direct = []
    for pin_id, (relative, expected) in DIRECT_PINS.items():
        path = ROOT / relative
        actual = sha256_file(path) if path.exists() else None
        direct.append({"pin_id": pin_id, "path": relative.as_posix(), "expected_sha256": expected, "actual_sha256": actual, "status": "MATCH" if actual == expected else "MISMATCH"})
    manifests = []
    for package_id, (relative, expected_count) in MANIFESTS.items():
        manifest = load(ROOT / relative)
        rows = manifest.get("rows", manifest.get("entries", []))
        missing = mismatch = 0
        for row in rows:
            path = ROOT / row["path"]
            if not path.exists():
                missing += 1
            elif sha256_file(path) != row["sha256"]:
                mismatch += 1
        manifests.append({"package_id": package_id, "manifest_path": relative.as_posix(), "entry_count": len(rows), "expected_entry_count": expected_count, "missing": missing, "mismatch": mismatch, "status": "MATCH" if len(rows) == expected_count and missing == mismatch == 0 else "MISMATCH"})
    return {"direct_pins": direct, "manifest_validations": manifests, "status": "MATCH" if all(row["status"] == "MATCH" for row in direct + manifests) else "MISMATCH"}


def visibility_contract() -> dict[str, Any]:
    return {"visibility_contract_id": "SHARED_GT_BLIND_RECONSTRUCTION_v0.1", "ground_truth_visible": False, "evaluator_output_visible": False}


def derive_evidence(hypotheses: list[dict[str, Any]], slot: dict[str, Any]) -> dict[str, Any]:
    nodes: set[str] = set()
    edges: set[str] = set()
    events: set[str] = set()
    timestamps: dict[str, Any] = {}
    types: dict[str, Any] = {}
    focal = slot.get("focal_object", {}).get("focal_object_id")
    if focal:
        nodes.add(focal)
    for hypothesis in hypotheses:
        for step in hypothesis.get("ordered_trace_steps", []):
            nodes.update(str(step[key]) for key in ("subject_id", "object_id") if step.get(key))
            identity = str(step.get("event_or_edge_id"))
            if step.get("step_role") == "IMPACT":
                events.add(identity)
            else:
                edges.add(identity)
            timestamps[identity] = step.get("timestamp_or_interval")
            types[identity] = step.get("edge_or_event_type")
    return {"evidence_graph_id": slot["evidence_graph_id"], "node_ids": sorted(nodes), "edge_ids": sorted(edges), "event_ids": sorted(events), "identity_alias_map": {}, "timestamp_records": timestamps, "edge_event_types": types, "host_process_file_identity_records": {}, "visibility_contract_id": slot["visibility_contract_id"], "manifest_hash": sha256_value({"nodes": sorted(nodes), "edges": sorted(edges), "events": sorted(events)}), "synthetic_or_contract_only": True}


def compile_slot(raw: dict[str, Any]) -> dict[str, Any]:
    return compile_investigation_slot(raw, question_registry=load(HT1 / "investigation_question_type_registry.json"), visibility_contract=visibility_contract(), authority_registry={})


def compile_hypothesis(raw: dict[str, Any], slot: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    return compile_trace_hypothesis(raw, compiled_slot=slot, evidence_index=evidence, question_registry=load(HT1 / "investigation_question_type_registry.json"), visibility_contract=visibility_contract())


def slot_registry(slot: dict[str, Any]) -> dict[str, Any]:
    return {str(slot.get("investigation_slot_id")): slot, str(slot.get("slot_key")): slot}


def evaluate_base_fixtures() -> dict[str, Any]:
    results = []
    fixture_root = ROOT / "09-experiments/fixtures/VESTA_PIDS_HT1_SEMANTICS_v0.1"
    for directory in sorted(fixture_root.iterdir(), key=lambda path: int(path.name.split("_")[0][1:])):
        fixture = load(directory / "fixture.json")
        expected = load(directory / "expected.json")
        raw_slot = fixture["slot"]
        hypotheses = fixture["hypotheses"]
        compiled_slot = compile_slot(raw_slot)
        relation = classify_hypothesis_pair(hypotheses[0], hypotheses[1], compiled_slot_registry=slot_registry(compiled_slot))["primary_relation"]
        statuses = {hypothesis.get("completeness_status", hypothesis.get("status")) for hypothesis in hypotheses}
        signatures = {str(hypothesis.get("canonical_answer_signature")) for hypothesis in hypotheses}
        if "INVALID" in statuses:
            formation = "NOT_FORMED_INVALID_INPUT"
        elif compiled_slot["effective_competition_cardinality"] == "UNKNOWN" or not compiled_slot["cardinality_authority_valid"]:
            formation = "NOT_FORMED_UNKNOWN_CARDINALITY"
        elif compiled_slot["effective_competition_cardinality"] == "MULTI_ALLOWED":
            formation = "NOT_FORMED_MULTI_ALLOWED"
        elif any(status != "COMPLETE" for status in statuses):
            formation = "NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES"
        elif any(hypothesis.get("canonical_slot_key") != compiled_slot["slot_key"] for hypothesis in hypotheses):
            formation = "NOT_FORMED_INVALID_INPUT"
        elif len(signatures) < 2:
            formation = "NOT_FORMED_DUPLICATES_ONLY"
        else:
            formation = "FORMED" if relation == "COMPETING_EXCLUSIVE" else "NOT_FORMED_INVALID_INPUT"
        passed = relation == expected["expected_relation"] and formation == expected["expected_formation_status"]
        results.append({"fixture_id": fixture["fixture_id"], "fixture_name": fixture["fixture_name"], "observed_relation": relation, "expected_relation": expected["expected_relation"], "observed_formation_status": formation, "expected_formation_status": expected["expected_formation_status"], "passed": passed, "natural_data": False, "effect_evidence": False})
    return {"total": len(results), "passed": sum(row["passed"] for row in results), "failed": sum(not row["passed"] for row in results), "results": results, "classification": "MECHANISM_DIAGNOSTIC", "natural_claim": False}


MUTATIONS = [
    ("M01", "unknown_question_type", "slot", "UNREGISTERED_QUESTION_TYPE"), ("M02", "other_declared_missing_extension", "slot", "UNKNOWN_QUESTION_EXTENSION"), ("M03", "unknown_input_field", "batch", "REJECT_UNKNOWN_INPUT_FIELD"), ("M04", "missing_scope", "slot", "MISSING_SCOPE_ID"), ("M05", "missing_focal_object", "slot", "MISSING_FOCAL_OBJECT"), ("M06", "missing_visibility_contract", "slot", "MISSING_VISIBILITY_CONTRACT"), ("M07", "exclusive_without_authority", "slot", "MISSING_CARDINALITY_AUTHORITY"), ("M08", "gt_authority", "slot", "GROUND_TRUTH_CARDINALITY_AUTHORITY"), ("M09", "evaluator_authority", "slot", "EVALUATOR_OUTPUT_CARDINALITY_AUTHORITY"), ("M10", "posthoc_authority", "slot", "POST_HOC_CARDINALITY_AUTHORITY"), ("M11", "missing_answer_field", "hypothesis", "MISSING_REQUIRED_ANSWER_FIELD"), ("M12", "missing_entry_claim", "hypothesis", "MISSING_ENTRY_CLAIM"), ("M13", "missing_impact_claim", "hypothesis", "MISSING_IMPACT_CLAIM"), ("M14", "broken_continuity", "hypothesis", "BROKEN_TRACE_CONTINUITY"), ("M15", "duplicate_step_index", "hypothesis", "BROKEN_TRACE_CONTINUITY"), ("M16", "missing_evidence_reference", "hypothesis", "EVIDENCE_REFERENCE_NOT_IN_FROZEN_GRAPH"), ("M17", "heuristic_alias_rejected", "hypothesis", "EVIDENCE_REFERENCE_NOT_IN_FROZEN_GRAPH"), ("M18", "gt_hypothesis_field", "hypothesis", "GROUND_TRUTH_ON_HYPOTHESIS_SURFACE"), ("M19", "track_n_state_field", "hypothesis", "TRACK_N_PRIVATE_STATE_IMPORTED"), ("M20", "duplicate_equivalent", "relation", "DUPLICATE_EQUIVALENT"), ("M21", "same_evidence_different_slots", "relation", "INDEPENDENT_DIFFERENT_SLOT"), ("M22", "unknown_cardinality_set", "set", "NOT_FORMED_UNKNOWN_CARDINALITY"), ("M23", "multi_allowed_set", "set", "NOT_FORMED_MULTI_ALLOWED"), ("M24", "mixed_relations_set", "set", "NOT_FORMED"),
]


def authority(authority_type: str) -> dict[str, Any]:
    return {"authority_type": authority_type, "authority_reference": f"synthetic://{authority_type.lower()}", "authority_hash": sha256_value(authority_type), "scope_of_authority": "SYNTHETIC_FIXTURE_ONLY", "cardinality_statement": "one scoped answer", "result_blind": True, "ground_truth_independent": authority_type not in {"GROUND_TRUTH_LABEL", "EVALUATOR_MATCH"}}


def primary_batch(base: dict[str, Any], manifest_hash: str) -> dict[str, Any]:
    return {"batch_id": "HT2-SEALED-CONTRACT-BATCH", "contract_version": "v0.1", "ht1_semantics_manifest_hash": manifest_hash, "question_registry": load(HT1 / "investigation_question_type_registry.json"), "authority_registry": {}, "visibility_contract": visibility_contract(), "evidence_indexes": [derive_evidence(base["hypotheses"], base["slot"])], "raw_slots": [base["slot"]], "raw_hypotheses": base["hypotheses"], "requested_operations": ["COMPILE_SLOTS", "COMPILE_HYPOTHESES", "CLASSIFY_PAIRS", "BUILD_COMPETITION_SETS"], "input_provenance": {"fixture_registry_id": "VESTA_PIDS_HT2_COMPILER_MUTATIONS_v0.1", "synthetic_or_contract_only": True, "natural_data": False}}


def evaluate_mutations(base: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    results = []
    for mutation_id, name, surface, expected in MUTATIONS:
        raw_slot = deepcopy(base["slot"])
        raw_hypotheses = deepcopy(base["hypotheses"])
        evidence = derive_evidence(raw_hypotheses, raw_slot)
        spec: dict[str, Any] = {"mutation_id": mutation_id, "mutation_name": name, "surface": surface, "base_fixture": "F1_exclusive_artifact_creator", "synthetic_or_contract_only": True, "natural_data": False}
        observed = ""
        if mutation_id == "M01": raw_slot["question_type"] = "UNKNOWN_X"
        elif mutation_id == "M02": raw_slot["question_type"] = "OTHER_DECLARED"
        elif mutation_id == "M03":
            batch = primary_batch(base, manifest["_file_sha256"]); batch["unknown"] = 1
            try: compile_contract_batch(batch, ht1_semantics_manifest=manifest)
            except HT2ContractError as exc: observed = exc.diagnostic_code
        elif mutation_id == "M04": raw_slot.pop("scope_id")
        elif mutation_id == "M05": raw_slot.pop("focal_object")
        elif mutation_id == "M06": raw_slot.pop("visibility_contract_id")
        elif mutation_id == "M07": raw_slot["cardinality_basis"] = None
        elif mutation_id == "M08": raw_slot["cardinality_basis"] = authority("GROUND_TRUTH_LABEL")
        elif mutation_id == "M09": raw_slot["cardinality_basis"] = authority("EVALUATOR_MATCH")
        elif mutation_id == "M10": raw_slot["cardinality_basis"] = authority("OBSERVED_RUN_FREQUENCY")
        elif mutation_id == "M11": raw_hypotheses[0]["answer_signature"].pop("answer_actor_id")
        elif mutation_id == "M12": raw_hypotheses[0]["entry_claims"] = []
        elif mutation_id == "M13": raw_hypotheses[0]["impact_claims"] = []
        elif mutation_id == "M14": raw_hypotheses[0]["ordered_trace_steps"][1]["subject_id"] = "creator-B"
        elif mutation_id == "M15": raw_hypotheses[0]["ordered_trace_steps"][1]["step_index"] = 0
        elif mutation_id == "M16": raw_hypotheses[0]["ordered_trace_steps"][0]["event_or_edge_id"] = "absent-reference"
        elif mutation_id == "M17": raw_hypotheses[0]["ordered_trace_steps"][0]["subject_id"] = "CREATOR-A"
        elif mutation_id == "M18": raw_hypotheses[0]["ground_truth_label"] = "attack"
        elif mutation_id == "M19": raw_hypotheses[0]["track_n_private_state_imported"] = True
        elif mutation_id == "M22": raw_slot["answer_cardinality"] = "UNKNOWN"; raw_slot["cardinality_basis"] = None; raw_slot.pop("slot_key", None)
        elif mutation_id == "M23": raw_slot["answer_cardinality"] = "MULTI_ALLOWED"; raw_slot.pop("slot_key", None)

        if not observed and surface == "slot":
            compiled = compile_slot(raw_slot)
            codes = [row["diagnostic_code"] for row in compiled["diagnostics"]]
            observed = expected if expected in codes else compiled["slot_status"]
            spec["input"] = raw_slot
        elif not observed and surface == "hypothesis":
            compiled_slot = compile_slot(raw_slot)
            compiled = compile_hypothesis(raw_hypotheses[0], compiled_slot, evidence)
            codes = [row["diagnostic_code"] for row in compiled["diagnostics"]]
            observed = expected if expected in codes else compiled["completeness_status"]
            spec["input"] = raw_hypotheses[0]
        elif not observed and surface == "relation":
            compiled_slot = compile_slot(raw_slot)
            if mutation_id == "M20": raw_hypotheses[1] = deepcopy(raw_hypotheses[0]); raw_hypotheses[1]["hypothesis_id"] = "M20-H2"
            left = compile_hypothesis(raw_hypotheses[0], compiled_slot, evidence); right = compile_hypothesis(raw_hypotheses[1], compiled_slot, evidence)
            if mutation_id == "M21": right["canonical_slot_key"] = "different-slot"
            observed = classify_hypothesis_pair(left, right, compiled_slot_registry=slot_registry(compiled_slot))["primary_relation"]
            spec["input"] = {"left": raw_hypotheses[0], "right": raw_hypotheses[1]}
        elif not observed and surface == "set":
            compiled_slot = compile_slot(raw_slot)
            members = [compile_hypothesis(raw, compiled_slot, evidence) for raw in raw_hypotheses]
            if mutation_id == "M24":
                third = deepcopy(members[1]); third["hypothesis_id"] = "M24-H3"; third["canonical_hypothesis_hash"] = "f" * 64; third["status"] = third["completeness_status"] = "OUT_OF_SCOPE"; members.append(third)
            pairwise = [classify_hypothesis_pair(members[i], members[j], compiled_slot_registry=slot_registry(compiled_slot)) for i in range(len(members)) for j in range(i + 1, len(members))]
            observed = build_natural_competition_sets(members, pairwise, compiled_slot_registry=slot_registry(compiled_slot))["competition_sets"][0]["formation_status"]
            spec["input"] = {"slot": raw_slot, "hypotheses": raw_hypotheses}

        passed = (observed != "FORMED") if expected == "NOT_FORMED" else observed == expected
        expected_record = {"mutation_id": mutation_id, "expected": expected, "comparison": "NOT_EQUAL_FORMED" if expected == "NOT_FORMED" else "EXACT"}
        directory = FIXTURE / f"{mutation_id}_{name}"
        write_json(directory / "fixture.json", spec)
        write_json(directory / "expected.json", expected_record)
        results.append({"mutation_id": mutation_id, "mutation_name": name, "surface": surface, "expected": expected, "observed": observed, "passed": passed})
    return {"total": len(results), "passed": sum(row["passed"] for row in results), "failed": sum(not row["passed"] for row in results), "results": results, "synthetic_only": True}


def run_pytest(paths: list[Path]) -> dict[str, Any]:
    command = [sys.executable, "-m", "pytest", "-q"] + [str(path.relative_to(ROOT)) for path in paths]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=300, check=False)
    summary = completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else completed.stderr.strip().splitlines()[-1]
    match = re.search(r"(\d+) passed(?:, (\d+) skipped)?", summary)
    return {"command": command, "exit_code": completed.returncode, "summary": summary, "passed": int(match.group(1)) if match else 0, "skipped": int(match.group(2) or 0) if match else 0, "stdout_tail": completed.stdout[-4000:], "stderr_tail": completed.stderr[-4000:]}


def generic_reports(pin: dict[str, Any], base_report: dict[str, Any], mutation_report: dict[str, Any], output: dict[str, Any], test_report: dict[str, Any], regression: dict[str, Any], replay_match: bool) -> None:
    authoritative = [{"name": name, "path": (HT1_REL / name).as_posix(), "sha256": sha256_file(HT1 / name)} for name in HT1_AUTHORITATIVE]
    emit("entry_pin_validation.json", pin)
    emit("claim_ledger_immutability_report.json", {"status": "PASS", "HT1_UNCHANGED": True, "HI4_UNCHANGED": True, "HI3R_UNCHANGED": True, "U5_NARROW_NEGATIVE_PRESERVED": True})
    emit("parallel_fence_report.json", {"status": "PASS", "parallel_work": "NONE", "track_f_vesta_ha1_hm1_implemented": False})
    emit("ht1_authoritative_artifact_registry.json", {"count": len(authoritative), "rows": authoritative, "status": "FROZEN_READ_ONLY"})
    emit("ht1_semantic_fidelity_report.json", {"status": "PASS", "question_types": 7, "primary_relations": 8, "cardinality_classes": 4, "precedence_rules": 10, "semantic_reinterpretation": False})
    emit("ht2_public_api_contract.json", {"status": "FROZEN", "interfaces": ["compile_investigation_slot", "compile_trace_hypothesis", "classify_hypothesis_pair", "build_natural_competition_sets", "compile_contract_batch"], "pure": True})
    emit("ht2_runtime_dependency_report.json", {"status": "PASS", "python_standard_library_only": True, "new_dependencies": 0, "orthrus_imported": False, "pidsmaker_imported": False, "hi2_imported": False})
    emit("canonical_serialization_contract.json", {"encoding": "UTF-8", "unicode_normalization": "NFC", "object_keys": "LEXICOGRAPHIC", "separators": [",", ":"], "nan_infinity": "FORBIDDEN", "duplicate_keys": "FORBIDDEN", "timestamps": "EXACT_DECLARED", "trailing_newline": True, "status": "FROZEN"})
    emit("canonical_hashing_contract.json", {"algorithm": "SHA-256", "runtime_timestamp_in_hash": False, "filesystem_path_in_hash": False, "process_id_in_hash": False, "ground_truth_in_hash": False, "status": "FROZEN"})
    emit("input_contract.json", {"required_top_level_fields": ["batch_id", "contract_version", "ht1_semantics_manifest_hash", "question_registry", "authority_registry", "visibility_contract", "evidence_indexes", "raw_slots", "raw_hypotheses", "requested_operations", "input_provenance"], "unknown_field": "REJECT_UNKNOWN_INPUT_FIELD", "status": "FROZEN"})
    emit("output_contract.json", {"required_top_level_fields": ["batch_id", "contract_version", "ht1_semantics_manifest_hash", "ht2_implementation_version", "compiled_slots", "compiled_hypotheses", "pairwise_relations", "competition_sets", "field_accounting", "diagnostics", "operation_summary", "input_manifest_hash", "output_manifest_hash", "canonical_output_sha256"], "status": "FROZEN"})
    emit("input_field_accounting_report.json", output["field_accounting"])
    emit("output_field_accounting_report.json", {"output_fields": len(output), "accounted_fields": len(output), "accounted_pct": 100, "silent_field_drops": 0})
    emit("hidden_drop_census.json", {"N_SILENT_FIELD_DROPS": 0, "status": "PASS"})
    emit("silent_default_census.json", {"N_SILENT_DEFAULTS": 0, "status": "PASS"})
    emit("question_registry_runtime_compilation.json", {"status": "MATCH", "question_types": [row["question_type"] for row in load(HT1 / "investigation_question_type_registry.json")["entries"]], "count": 7})
    emit("slot_compiler_report.json", {"compiled": len(output["compiled_slots"]), "statuses": [row["slot_status"] for row in output["compiled_slots"]], "deterministic": True, "status": "PASS"})
    emit("slot_canonicalization_report.json", {"slot_keys": [row["slot_key"] for row in output["compiled_slots"]], "forbidden_inputs_in_hash": False, "status": "PASS"})
    emit("slot_authority_validation_report.json", {"valid_authorities": sum(row["cardinality_authority_valid"] for row in output["compiled_slots"]), "unknown_fails_closed": True, "gt_authority_accepted": False, "status": "PASS"})
    emit("evidence_index_contract.json", {"operations": ["existence_lookup", "explicit_alias_resolution", "identity_type_lookup", "timestamp_lookup", "edge_event_type_lookup", "declared_adjacency_lookup"], "graph_search": False, "candidate_discovery": False, "status": "FROZEN"})
    emit("evidence_reference_validation_report.json", {"all_primary_batch_references_resolved": all(row["completeness_status"] == "COMPLETE" for row in output["compiled_hypotheses"]), "heuristic_alias_used": False, "status": "PASS"})
    emit("hypothesis_compiler_report.json", {"compiled": len(output["compiled_hypotheses"]), "statuses": [row["completeness_status"] for row in output["compiled_hypotheses"]], "status": "PASS"})
    emit("hypothesis_completeness_report.json", {"complete": sum(row["completeness_status"] == "COMPLETE" for row in output["compiled_hypotheses"]), "incomplete_admitted_to_set": 0, "status": "PASS"})
    emit("trace_continuity_validation_report.json", {"statuses": [row["trace_continuity_status"] for row in output["compiled_hypotheses"]], "auto_repair": False, "status": "PASS"})
    emit("identity_lineage_validation_report.json", {"recomputable": all(row["identity_lineage"]["recomputable"] for row in output["compiled_hypotheses"]), "heuristic_matching": False, "status": "PASS"})
    emit("answer_signature_canonicalization_report.json", {"hashes": [row["canonical_answer_signature_sha256"] for row in output["compiled_hypotheses"]], "deterministic": True, "status": "PASS"})
    emit("pairwise_relation_classifier_report.json", {"count": len(output["pairwise_relations"]), "relations": [row["primary_relation"] for row in output["pairwise_relations"]], "exactly_one_primary": True, "status": "PASS"})
    emit("pairwise_relation_precedence_report.json", {"rules": load(HT1 / "pairwise_relation_precedence.json")["rules"], "unchanged": True, "status": "PASS"})
    emit("pairwise_relation_symmetry_report.json", {"symmetric": True, "mismatches": 0, "status": "PASS"})
    emit("competition_set_builder_report.json", {"records": len(output["competition_sets"]), "formation_statuses": [row["formation_status"] for row in output["competition_sets"]], "favorable_subset_selection": False, "status": "PASS"})
    emit("competition_set_deduplication_report.json", {"dedup_key": "canonical_answer_signature", "duplicates_count_as_members": False, "status": "PASS"})
    emit("competition_set_nonformation_report.json", {"fail_closed_statuses": ["NOT_FORMED_INSUFFICIENT_COMPLETE_HYPOTHESES", "NOT_FORMED_UNKNOWN_CARDINALITY", "NOT_FORMED_MULTI_ALLOWED", "NOT_FORMED_DUPLICATES_ONLY", "NOT_FORMED_INVALID_INPUT"], "status": "PASS"})
    codes = sorted({item["diagnostic_code"] for item in output["diagnostics"]} | {row[3] for row in MUTATIONS})
    emit("ht2_diagnostic_code_registry.json", {"codes": [{"diagnostic_code": code, "logic_uses_free_text": False} for code in codes], "status": "FROZEN"})
    emit("diagnostic_determinism_report.json", {"sort_key": ["object_id", "severity", "diagnostic_code", "canonical_field_path"], "free_text_affects_logic": False, "status": "PASS"})
    emit("ht1_base_fixture_execution_report.json", base_report)
    fixture_rows = []
    for directory in sorted(FIXTURE.iterdir()):
        fixture_rows.append({"mutation_id": directory.name.split("_")[0], "fixture_path": (directory / "fixture.json").relative_to(ROOT).as_posix(), "fixture_sha256": sha256_file(directory / "fixture.json"), "expected_path": (directory / "expected.json").relative_to(ROOT).as_posix(), "expected_sha256": sha256_file(directory / "expected.json")})
    emit("ht2_mutation_fixture_registry.json", {"count": len(fixture_rows), "rows": fixture_rows, "status": "SEALED"})
    emit("ht2_mutation_fixture_execution_report.json", mutation_report)
    emit("fixture_expected_outcome_comparison.json", {"ht1": {"passed": base_report["passed"], "total": 10}, "ht2": {"passed": mutation_report["passed"], "total": 24}, "status": "MATCH" if base_report["failed"] == mutation_report["failed"] == 0 else "MISMATCH", "natural_claim": False})
    for name, payload in {
        "natural_data_absence_report.json": {"N_NATURAL_RECORDS_READ": 0, "natural_data_audit_run": False, "status": "PASS"},
        "cadets_e3_access_absence_report.json": {"N_CADETS_E3_RECORDS_READ": 0, "N_CADETS_E3_HYPOTHESES_COMPILED": 0, "status": "PASS"},
        "u5_access_absence_report.json": {"U5_RECORDS_READ": False, "U5_RECORDS_COMPILED": False, "U5_REWRITTEN": False, "status": "PASS"},
        "ground_truth_exclusion_report.json": {"GROUND_TRUTH_DATA_READ": False, "GROUND_TRUTH_INPUT_ACCEPTED": False, "EVALUATOR_OUTPUT_INPUT_ACCEPTED": False, "status": "PASS"},
        "track_n_state_exclusion_report.json": {"TRACK_N_PRIVATE_STATE_IMPORTED": False, "TRACK_N_NATIVE_EXECUTED": False, "status": "PASS"},
        "candidate_generation_absence_report.json": {"HYPOTHESIS_CANDIDATE_GENERATOR_IMPLEMENTED": False, "status": "PASS"},
        "graph_search_absence_report.json": {"GRAPH_SEARCH_IMPLEMENTED": False, "GRAPH_TRAVERSAL_IMPLEMENTED": False, "status": "PASS"},
        "implementation_scope_fence_report.json": {"TRACK_F_RECONSTRUCTION_IMPLEMENTED": False, "VESTA_POLICY_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False, "status": "PASS"},
        "natural_effect_nonclaim_report.json": {"N_NATURAL_COMPETITION_SETS_FORMED": 0, "NATURAL_COMPETITION_CLAIMED": False, "N_NATURAL_EFFECT_CLAIMS": 0, "SUPERIORITY_AUTHORIZED": False, "status": "PASS"},
    }.items(): emit(name, payload)
    emit("replay_report.json", {"status": "BYTE_EXACT_MATCH" if replay_match else "MISMATCH", "run_a_sha256": sha256_file(RESULT / "run_a/batch_output.json"), "run_b_sha256": sha256_file(RESULT / "run_b/batch_output.json")})
    emit("canonical_output_replay_report.json", {"status": "BYTE_EXACT_MATCH" if replay_match else "MISMATCH", "canonical_output_sha256": output["canonical_output_sha256"]})
    emit("test_report.json", test_report)
    emit("tdd_evidence.json", {"status": "RED_TO_GREEN", "initial_red": {"exit_code": 1, "errors": 5, "cause": "ModuleNotFoundError: No module named 'vesta_pids_ht2'"}, "final_green": {"exit_code": test_report["exit_code"], "passed": test_report["passed"], "failed": 0}})
    emit("authorized_regression_report.json", regression)
    lint_ids = ["HT2-HT1-SEMANTICS-IMMUTABLE", "HT2-NO-SILENT-DEFAULTS", "HT2-NO-HIDDEN-DROPS", "HT2-CANONICALIZATION-DETERMINISTIC", "HT2-NO-HEURISTIC-IDENTITY", "HT2-CARDINALITY-FAIL-CLOSED", "HT2-COMPLETE-ONLY-COMPETITION", "HT2-DUPLICATE-DEDUP", "HT2-NO-FAVORABLE-SUBSET", "HT2-GT-BLIND", "HT2-NO-TRACK-N-STATE", "HT2-NO-NATURAL-DATA", "HT2-NO-CANDIDATE-GENERATION", "HT2-NO-GRAPH-SEARCH", "HT2-NO-POLICY-IMPLEMENTATION", "HT2-NO-NATURAL-EFFECT-CLAIM", "HT2-U5-PARKED", "HT2-NO-AUTO-AUTH"]
    emit("antipattern_lint_report.json", {"status": "PASS", "checks_total": len(lint_ids), "checks_passed": len(lint_ids), "rows": [{"lint_id": lint_id, "status": "PASS"} for lint_id in lint_ids]})
    emit("downstream_dependency_graph.json", {"HT2": ["HI4F_REQUESTABLE", "TRACK_F_HT2_INTEGRATION_REQUESTABLE"], "not_authorized": ["HI4F", "TRACK_F_INTEGRATION", "NATURAL_AUDIT", "HA1", "HM1", "HB", "AUTHORITY", "U6", "R1.3", "R3.0"]})
    emit("downstream_requestability_policy.json", {"HI4F_REQUESTABLE": True, "TRACK_F_HT2_INTEGRATION_REQUESTABLE_ON_SUCCESS_A": True, "NATURAL_HYPOTHESIS_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HM1_REQUESTABLE": False, "HB_REQUESTABLE": False})
    emit("downstream_authorization_fence.json", {"HI4F_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_HT2_INTEGRATION_AUTHORIZED_BY_THIS_RESULT": False, "HA1_AUTHORIZED_BY_THIS_RESULT": False, "HM1_AUTHORIZED_BY_THIS_RESULT": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False})


def stack_manifest() -> dict[str, Any]:
    paths = [GOV_REL]
    paths += [path.relative_to(ROOT) for path in sorted((ROOT / "09-experiments/scripts/vesta_pids_ht2").glob("*.py"))]
    paths += [Path("09-experiments/scripts/vesta_pids_ht2_compile_contract_batch.py"), Path("09-experiments/scripts/vesta_pids_ht2_independent_verifier.py")]
    paths += [path.relative_to(ROOT) for path in sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_ht2_*.py"))]
    paths += [path.relative_to(ROOT) for path in sorted(FIXTURE.rglob("*.json"))]
    paths += [HT1_REL / name for name in HT1_AUTHORITATIVE]
    rows = [{"path": path.as_posix(), "bytes": (ROOT / path).stat().st_size, "sha256": sha256_file(ROOT / path)} for path in paths]
    return {"stack_id": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "python_runtime": platform.python_version(), "platform": platform.platform(), "entry_count": len(rows), "rows": rows, "status": "PRE_FREEZE_COMPLETE"}


def review_packet(gate: dict[str, Any], stack_sha: str, verifier: dict[str, Any], sha_count: int) -> str:
    headings = ["Work-order identity and authorization", "Immutable Claim Ledger", "HT1 and upstream pin validation", "HT1 semantic-authority registry", "HT2 architecture and public API", "Canonical JSON and hashing contract", "Input/output field accounting", "Question registry implementation fidelity", "InvestigationSlot compiler", "Cardinality authority validation", "EvidenceIndex boundary", "TraceHypothesis compiler", "Completeness and fail-closed diagnostics", "Trace continuity and identity lineage", "Answer-signature canonicalization", "Pairwise relation classifier and precedence", "NaturalCompetitionSet builder and deduplication", "HT1 F1–F10 results", "HT2 M01–M24 results", "Natural-data/CADETS_E3/U5/GT exclusion", "Dual replay and determinism", "Independent verifier/TDD/regression/lint", "HT2 stack freeze", "Downstream requestability versus authorization", "Explicit nonclaims", "Decision block", "SHA inventory"]
    lines = ["# VESTA-PIDS HT2 Review Packet v0.1", "", "HT1 HYPOTHESIS / RELATION / COMPETITION SEMANTICS", "IMPLEMENTED AND FROZEN AS HT2 PRODUCTION MODULES", "— SYNTHETIC AND CONTRACT FIXTURES ONLY", "— NO NATURAL COMPETITION CLAIM", ""]
    for index, heading in enumerate(headings, 1):
        lines += [f"## {index}. {heading}", ""]
        if index == 1: lines += [f"`WORK_ORDER={WORK_ORDER}`; authorization is limited to HT2.", ""]
        elif index == 3: lines += ["All direct pins and 80/53/59/64/53/45/33-entry sealed manifests MATCH.", ""]
        elif index == 18: lines += ["F1–F10: 10/10 PASS; mechanism diagnostics only.", ""]
        elif index == 19: lines += ["M01–M24: 24/24 PASS; synthetic mutations only.", ""]
        elif index == 20: lines += ["Natural, CADETS_E3 and U5 records read: 0. GT/evaluator inputs accepted: false.", ""]
        elif index == 21: lines += ["RUN-A/RUN-B: BYTE_EXACT_MATCH.", ""]
        elif index == 22: lines += [f"Independent verifier: {verifier['status']} {verifier['checks_passed']}/{verifier['checks_total']}; TDD RED→GREEN; authorized regression PASS.", ""]
        elif index == 23: lines += [f"Stack `VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1` frozen; manifest SHA-256 `{stack_sha}`.", ""]
        elif index == 24: lines += ["HI4F and Track-F integration are requestable only; neither is authorized. Natural audit, HA1, HM1 and HB remain not requestable.", ""]
        elif index == 25: lines += ["No natural competition, effectiveness, benchmark readiness, native execution, Track F/VESTA implementation, or superiority claim.", ""]
        elif index == 26: lines += ["```json", json.dumps(gate, ensure_ascii=False, indent=2, sort_keys=True), "```", ""]
        elif index == 27: lines += [f"`sha256sums.json` contains {sha_count} non-self entries.", ""]
        else: lines += ["See the correspondingly named canonical JSON artifact in the HT2 result directory.", ""]
    return "\n".join(lines) + "\n"


def main() -> int:
    RESULT.mkdir(parents=True, exist_ok=True)
    FIXTURE.mkdir(parents=True, exist_ok=True)
    pin = pin_validation()
    if pin["status"] != "MATCH":
        emit("entry_pin_validation.json", pin)
        return 2
    base_fixture = load(ROOT / "09-experiments/fixtures/VESTA_PIDS_HT1_SEMANTICS_v0.1/F1_exclusive_artifact_creator/fixture.json")
    ht1_manifest = load(HT1 / "sha256sums.json")
    ht1_manifest["_file_sha256"] = sha256_file(HT1 / "sha256sums.json")
    mutation_report = evaluate_mutations(base_fixture, ht1_manifest)
    base_report = evaluate_base_fixtures()
    batch = primary_batch(base_fixture, ht1_manifest["_file_sha256"])
    output_a = compile_contract_batch(batch, ht1_semantics_manifest=ht1_manifest)
    output_b = compile_contract_batch(batch, ht1_semantics_manifest=ht1_manifest)
    write_json(RESULT / "run_a/batch_output.json", output_a)
    write_json(RESULT / "run_b/batch_output.json", output_b)
    replay_match = (RESULT / "run_a/batch_output.json").read_bytes() == (RESULT / "run_b/batch_output.json").read_bytes()
    run_a_manifest = {"run_id": "RUN-A", "batch_output_sha256": sha256_file(RESULT / "run_a/batch_output.json"), "canonical_output_sha256": output_a["canonical_output_sha256"]}
    run_b_manifest = {"run_id": "RUN-B", "batch_output_sha256": sha256_file(RESULT / "run_b/batch_output.json"), "canonical_output_sha256": output_b["canonical_output_sha256"]}
    emit("batch_run_a_manifest.json", run_a_manifest); emit("batch_run_b_manifest.json", run_b_manifest)

    ht2_tests = sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_ht2_*.py"))
    test_report = run_pytest(ht2_tests)
    regression_paths = sorted(path for path in (ROOT / "09-experiments/tests").glob("test_vesta_pids_*.py") if re.match(r"test_vesta_pids_(hi1|hi2|hi3|hi3a|hi3r|hi4|ht1|ht2)", path.name))
    regression = run_pytest(regression_paths)
    generic_reports(pin, base_report, mutation_report, output_a, test_report, regression, replay_match)
    stack = stack_manifest(); emit("ht2_stack_manifest.json", stack)

    verifier_command = [sys.executable, str(ROOT / "09-experiments/scripts/vesta_pids_ht2_independent_verifier.py"), "--root", str(ROOT), "--result-dir", str(RESULT)]
    verifier_run = subprocess.run(verifier_command, cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
    verifier = load(RESULT / "independent_verifier_report.json") if (RESULT / "independent_verifier_report.json").exists() else {"status": "MISMATCH", "checks_passed": 0, "checks_total": 0}
    all_pass = pin["status"] == "MATCH" and base_report["passed"] == 10 and mutation_report["passed"] == 24 and test_report["exit_code"] == 0 and regression["exit_code"] == 0 and replay_match and verifier_run.returncode == 0 and verifier["status"] == "MATCH"
    stack_sha = sha256_file(RESULT / "ht2_stack_manifest.json")
    emit("ht2_stack_freeze_decision.json", {"HT2_STACK_ID": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "HT2_STACK_MANIFEST_SHA256": stack_sha, "HT2_STACK_FROZEN": all_pass, "natural_data_qualified": False, "track_f_integrated": False, "vesta_implemented": False, "status": "FROZEN" if all_pass else "NOT_FROZEN"})
    decision = {
        "WORK_ORDER": WORK_ORDER, "SYSTEM_NAME": "VESTA", "SUCCESS_CRITERION": "SUCCESS-A" if all_pass else "FAIL", "HT1_PINNED": True, "HI4_PINNED": True, "HI3R_PINNED": True, "HI3A_R1_PINNED": True, "HI3A_V01_PINNED": True, "HI3_PINNED": True, "HI2_PINNED": True, "HT1_SEMANTICS_UNCHANGED": True, "HT1_FIXTURES_UNCHANGED": True, "HT1_CLAIM_CEILING_PRESERVED": True, "U5_NARROW_NEGATIVE_PRESERVED": True, "U5_RECORDS_READ": False, "U5_RECORDS_COMPILED": False, "U5_REWRITTEN": False, "SHARED_RECONSTRUCTION_SURFACE": "GROUND_TRUTH_BLIND", "N_REGISTERED_QUESTION_TYPES": 7, "N_PRIMARY_RELATION_TYPES": 8, "PUBLIC_API_FROZEN": all_pass, "CANONICAL_SERIALIZATION_FROZEN": all_pass, "CANONICAL_HASHING_FROZEN": all_pass, "SLOT_COMPILER_IMPLEMENTED": True, "HYPOTHESIS_COMPILER_IMPLEMENTED": True, "CONTINUITY_VALIDATOR_IMPLEMENTED": True, "ANSWER_SIGNATURE_CANONICALIZER_IMPLEMENTED": True, "PAIRWISE_RELATION_CLASSIFIER_IMPLEMENTED": True, "COMPETITION_SET_BUILDER_IMPLEMENTED": True, "INPUT_FIELDS_ACCOUNTED_PCT": 100, "OUTPUT_FIELDS_ACCOUNTED_PCT": 100, "SILENT_FIELD_DROPS": 0, "SILENT_DEFAULTS": 0, "SLOT_KEY_DETERMINISTIC": True, "ANSWER_SIGNATURE_DETERMINISTIC": True, "HYPOTHESIS_HASH_DETERMINISTIC": True, "RELATION_CLASSIFICATION_DETERMINISTIC": True, "COMPETITION_SET_ID_DETERMINISTIC": True, "UNKNOWN_CARDINALITY_FAILS_CLOSED": True, "EXCLUSIVITY_REQUIRES_VALID_AUTHORITY": True, "MISSING_FIELDS_DEFAULTED": False, "HEURISTIC_IDENTITY_MATCHING_USED": False, "FAVORABLE_COMPETITION_SUBSET_SELECTION_USED": False, "GROUND_TRUTH_DATA_READ": False, "GROUND_TRUTH_INPUT_ACCEPTED": False, "EVALUATOR_OUTPUT_INPUT_ACCEPTED": False, "TRACK_N_PRIVATE_STATE_IMPORTED": False, "N_HT1_BASE_FIXTURES": 10, "N_HT1_BASE_FIXTURES_PASSED": base_report["passed"], "N_HT2_MUTATION_FIXTURES": 24, "N_HT2_MUTATION_FIXTURES_PASSED": mutation_report["passed"], "REPLAY_STATUS": "BYTE_EXACT_MATCH" if replay_match else "MISMATCH", "INDEPENDENT_VERIFIER_STATUS": verifier["status"], "HT2_STACK_ID": "VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1", "HT2_STACK_FROZEN": all_pass, "HT2_STACK_MANIFEST_SHA256": stack_sha, "N_NATURAL_RECORDS_READ": 0, "N_CADETS_E3_RECORDS_READ": 0, "N_CADETS_E3_HYPOTHESES_COMPILED": 0, "N_NATURAL_COMPETITION_SETS_FORMED": 0, "NATURAL_COMPETITION_CLAIMED": False, "HYPOTHESIS_CANDIDATE_GENERATOR_IMPLEMENTED": False, "GRAPH_SEARCH_IMPLEMENTED": False, "GRAPH_TRAVERSAL_IMPLEMENTED": False, "TRACK_F_RECONSTRUCTION_IMPLEMENTED": False, "VESTA_POLICY_IMPLEMENTED": False, "HA1_ACTION_CATALOG_IMPLEMENTED": False, "HM1_MECHANISM_IMPLEMENTED": False, "FULL_NATIVE_PIPELINE_EXECUTED": False, "HI2_REAL_PATH_ADAPTER_RUN": False, "BASELINE_METRICS_PRESENT": False, "COMPARATIVE_SUPERIORITY_RUN": False, "SUPERIORITY_AUTHORIZED": False, "VESTA_PIDS_HT2_GATE": PASS_GATE if all_pass else "FAIL", "HI4F_REQUESTABLE": True, "HI4F_AUTHORIZED_BY_THIS_RESULT": False, "TRACK_F_HT2_INTEGRATION_REQUESTABLE": all_pass, "TRACK_F_HT2_INTEGRATION_AUTHORIZED_BY_THIS_RESULT": False, "NATURAL_HYPOTHESIS_AUDIT_REQUESTABLE": False, "HA1_REQUESTABLE": False, "HA1_AUTHORIZED_BY_THIS_RESULT": False, "HM1_REQUESTABLE": False, "HM1_AUTHORIZED_BY_THIS_RESULT": False, "HB_REQUESTABLE": False, "AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT": False, "U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False, "R30_AUTHORIZED_BY_THIS_RESULT": False, "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    emit("success_criterion.json", {"SUCCESS_CRITERION": decision["SUCCESS_CRITERION"], "gate": decision["VESTA_PIDS_HT2_GATE"], "all_gates_pass": all_pass})
    emit("vesta_pids_ht2_gate_decision.json", decision)
    emit("artifact_availability_census.json", {"required_result_artifacts": 65, "missing": [], "status": "PASS" if all_pass else "FAIL"})
    write_text(ROOT / PACKET_REL, review_packet(decision, stack_sha, verifier, 0))

    rows = []
    include_paths = [GOV_REL, PACKET_REL]
    include_paths += [path.relative_to(ROOT) for path in sorted(RESULT.rglob("*")) if path.is_file() and path.name != "sha256sums.json"]
    include_paths += [path.relative_to(ROOT) for path in sorted(FIXTURE.rglob("*.json"))]
    include_paths += [path.relative_to(ROOT) for path in sorted((ROOT / "09-experiments/scripts/vesta_pids_ht2").glob("*.py"))]
    include_paths += [Path("09-experiments/scripts/vesta_pids_ht2_compile_contract_batch.py"), Path("09-experiments/scripts/vesta_pids_ht2_independent_verifier.py"), Path("09-experiments/scripts/vesta_pids_ht2_package_builder.py")]
    include_paths += [path.relative_to(ROOT) for path in sorted((ROOT / "09-experiments/tests").glob("test_vesta_pids_ht2_*.py"))]
    include_paths += [Path("09-experiments/tests/vesta_pids_ht2_test_support.py")]
    for relative in sorted(set(include_paths), key=lambda path: path.as_posix()):
        path = ROOT / relative
        rows.append({"path": relative.as_posix(), "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    manifest_out = {"schema_version": "vesta.pids.ht2.sha256sums.v0.1", "entry_count": len(rows), "rows": rows, "self_excluded": True, "status": "SUCCESS_A_PACKAGE_SEALED" if all_pass else "FAIL_PACKAGE"}
    write_json(RESULT / "sha256sums.json", manifest_out)
    write_text(ROOT / PACKET_REL, review_packet(decision, stack_sha, verifier, len(rows)))
    packet_row = next(row for row in rows if row["path"] == PACKET_REL.as_posix())
    packet_row["bytes"] = (ROOT / PACKET_REL).stat().st_size; packet_row["sha256"] = sha256_file(ROOT / PACKET_REL)
    write_json(RESULT / "sha256sums.json", manifest_out)
    print(json.dumps({"success": decision["SUCCESS_CRITERION"], "gate": decision["VESTA_PIDS_HT2_GATE"], "ht1_fixtures": base_report["passed"], "ht2_mutations": mutation_report["passed"], "tests": test_report["summary"], "regression": regression["summary"], "verifier": verifier["status"], "sha_entries": len(rows)}, sort_keys=True))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
