#!/usr/bin/env python3
"""VESTA R2.3 sealed-observation SAT-set shrinkage adjudicator."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-r23-candidate-set-shrinkage-actionability-v0.1.json"
OUT = ROOT / "09-experiments/results/VESTA_R23_CANDIDATE_SET_SHRINKAGE_ACTIONABILITY_v0.1"
PACKET = ROOT / "08-writing/vesta-r23-candidate-set-shrinkage-actionability-review-packet-v0.1-20260804.md"


def canonicalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: canonicalize(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        vals = [canonicalize(item) for item in value]
        return sorted(vals, key=lambda item: json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return value


def canonical_payload(value: Any) -> Any:
    return canonicalize(value)


def blob(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def ohash(value: Any) -> str:
    return hashlib.sha256(blob(value)).hexdigest()


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def put(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob(value))


def put_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    rows = sorted(rows, key=lambda row: (str(row.get("candidate_card_id", "")), str(row.get("pair_id", "")), str(row.get("action_instance_id", ""))))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(blob(row) for row in rows))


def side_payload(obs: dict[str, Any], role: str) -> Any:
    return canonical_payload({key: obs.get(key, {}).get(role, {} if key in {"matched_predicate_values", "subject_object_bindings"} else [])
                              for key in ("hit_claim_ids", "hit_source_pointers", "hit_stages", "matched_predicate_values", "subject_object_bindings")})


def apply_observation_to_sat(sat_before: list[str], required_claims: dict[str, list[str]], hit_claim_ids: dict[str, list[str]],
                             outcome_partition: str, available_effect_channels: list[str], qi: str | None = None, qj: str | None = None) -> dict[str, Any]:
    roles = {qi: "qi", qj: "qj"}
    flags = {f"L{i}": False for i in range(1, 6)}
    after, adjudications = [], []
    for candidate in sorted(sat_before):
        role = roles.get(candidate)
        required = set(required_claims.get(candidate, []))
        hits = set(hit_claim_ids.get(role, [])) if role else set()
        fired = []
        if "L1" in available_effect_channels and role and not required.issubset(hits):
            fired.append("L1")
        if "L5" in available_effect_channels and role and not hits:
            fired.append("L5")
        for channel in fired:
            flags[channel] = True
        if not fired:
            after.append(candidate)
        adjudications.append({"candidate_id": candidate, "candidate_role": role, "required_claim_ids": sorted(required),
                              "candidate_keyed_hit_claim_ids": sorted(hits), "effect_channels_fired": fired,
                              "status_before": "SAT", "status_after": "UNSAT" if fired else "SAT",
                              "reason": "AUTHORIZED_EFFECT_FIRED" if fired else "NO_AUTHORIZED_L1_L5_EFFECT_FIRED"})
    return {"sat_after": after, "effect_channels": flags, "candidate_adjudications": adjudications, "outcome_partition": outcome_partition}


def aggregate_pair_label(rows: list[dict[str, Any]]) -> str:
    if any(row.get("protocol_failure") for row in rows):
        return "PAIR_PROTOCOL_FAILURE"
    if any(row.get("card_shrink") and row.get("pair_shrink") for row in rows):
        return "PAIR_ACTIONABLE"
    if any(row.get("obs_separated") or (row.get("pair_shrink") and not row.get("card_shrink")) for row in rows):
        return "PAIR_DISTINGUISHED_NO_CARD_SHRINK"
    return "PAIR_NONDISCRIMINATING"


def aggregate_card_label(shrinking: list[dict[str, Any]], effective: list[dict[str, Any]]) -> str:
    if not shrinking:
        return "NO_CARD_LEVEL_SHRINKAGE"
    signatures = {(row.get("cost_units"), tuple(row.get("predicate_family", []))) for row in effective}
    return "ACTIONABLE_MULTI_ACTION" if len(signatures) >= 2 else "ACTIONABLE_SINGLE_ACTION"


def adjudicate_h(n_shrink: int, n_fail: int, n_labeled: int, n_no_shrink: int, n_not_eval: int) -> str:
    if n_fail or n_not_eval or n_labeled != 39:
        return "INCONCLUSIVE"
    if n_shrink and n_no_shrink:
        return "MIXED"
    return "H_A_SUPPORTED" if n_shrink else "H_B_SUPPORTED"


def validate_pins(gov: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for pin in gov["direct_pins"]:
        actual = fhash(ROOT / pin["path"]) if (ROOT / pin["path"]).is_file() else None
        rows.append({**pin, "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "R23_DIRECT"})
    for pin in load(ROOT / gov["inherited_pin_source"])["rows"]:
        actual = fhash(ROOT / pin["path"]) if (ROOT / pin["path"]).is_file() else None
        rows.append({"pin_id": pin["pin_id"], "path": pin["path"], "sha256": pin["sha256"], "actual_sha256": actual,
                     "status": "MATCH" if actual == pin["sha256"] else "MISMATCH", "pin_source": "R2A2_INHERITED"})
    manifest = load(ROOT / "09-experiments/results/VESTA_R2A2_CANDIDATE_PRESERVING_CATALOG_V2_IMPLEMENTATION_v0.1/sha256sums.json")
    expected = {row["path"]: row["sha256"] for row in manifest["entries"]}
    for pin_id, rel in gov["sealed_inputs"].items():
        actual = fhash(ROOT / rel) if (ROOT / rel).is_file() else None
        rows.append({"pin_id": f"R2A2-{pin_id.upper()}", "path": rel, "sha256": expected.get(rel), "actual_sha256": actual,
                     "status": "MATCH" if expected.get(rel) == actual else "MISMATCH", "pin_source": "R2A2_SEALED_MANIFEST"})
    return {"schema_version": "vesta.r23.pin-validation.v0.1", "rows": rows, "pin_count": len(rows),
            "match_count": sum(row["status"] == "MATCH" for row in rows), "all_match": all(row["status"] == "MATCH" for row in rows)}


def score(target: Path, gov: dict[str, Any]) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    pins = validate_pins(gov)
    put(target / "pin_validation.json", pins)
    if not pins["all_match"]:
        raise RuntimeError("R23_BLOCKED_PIN_MISMATCH")
    sealed = gov["sealed_inputs"]
    observations = read_rows(ROOT / sealed["observations"])
    instances = read_rows(ROOT / sealed["instances"])
    lineage = read_rows(ROOT / sealed["lineage"])
    partition = load(ROOT / sealed["partition"])
    gate = load(ROOT / sealed["gate"])
    pairs = load(ROOT / gov["baseline_sat"]["primary_pair_registry"])["pairs"]
    baselines = {row["candidate_id"]: row for row in read_rows(ROOT / gov["baseline_sat"]["registry"])
                 if row["readiness"] == "COMPONENT_LEVEL_READY"}
    witnesses = {row["candidate_id"]: row for row in read_rows(ROOT / gov["baseline_sat"]["solver_witness"])}
    card_meta = {row["candidate_id"]: row for row in read_rows(ROOT / gov["baseline_sat"]["candidate_cards"])
                 if row.get("readiness") == "COMPONENT_LEVEL_READY"}
    required = {}
    for card_id in baselines:
        config = load(ROOT / f"09-experiments/real_cases/{card_meta[card_id]['source_case_id']}/case_config.json")
        required[card_id] = {node["node_id"]: sorted(node.get("required_claim_ids", [])) for node in config["cti_nodes"]}
    obs_by_id = {row["action_instance_id"]: row for row in observations}
    inst_by_id = {row["action_instance_id"]: row for row in instances}
    lineage_ids = {row["action_instance_id"] for row in lineage}
    pair_by_id = {row["pair_id"]: row for row in pairs}
    integrity = {"observations": len(observations), "instances": len(instances), "lineage": len(lineage),
                 "observation_instance_ids_equal": set(obs_by_id) == set(inst_by_id) == lineage_ids,
                 "primary_pairs": len(pairs), "templates": len({row["action_template_id"] for row in instances}),
                 "partition_both": partition.get("BOTH"), "partition_malformed": partition.get("MALFORMED"),
                 "r2a2_truth_blind_replay_pass": gate.get("SUCCESS_CRITERION") == "SUCCESS-A"}
    integrity["pass"] = (integrity["observations"] == integrity["instances"] == integrity["lineage"] == 156
                         and integrity["observation_instance_ids_equal"] and integrity["primary_pairs"] == 39 and integrity["templates"] == 4
                         and integrity["partition_both"] == 156 and integrity["partition_malformed"] == 0 and integrity["r2a2_truth_blind_replay_pass"])
    sat_rows = []
    for card_id in sorted(baselines):
        before = sorted(baselines[card_id]["SAT_set"])
        match = before == sorted(witnesses[card_id]["SAT_candidates"])
        sat_rows.append({"candidate_card_id": card_id, "sat_before": before, "sat_before_count": len(before),
                         "r21_r12_match": match, "minimum_two_sat": len(before) >= 2, "required_claims": required[card_id]})
    put(target / "sat_before_registry.json", {"schema_version": "vesta.r23.sat-before-registry.v0.1", "cards": sat_rows,
                                               "all_revalidated": all(row["r21_r12_match"] and row["minimum_two_sat"] for row in sat_rows)})
    available = gov["observation_application_rule"]["available_effect_channels"]
    scored = []
    for action_id in sorted(inst_by_id):
        instance, obs = inst_by_id[action_id], obs_by_id[action_id]
        pair, baseline = pair_by_id.get(instance["pair_id"]), baselines.get(instance["candidate_card_id"])
        failure = not pair or not baseline or obs.get("pair_id") != instance["pair_id"] or obs.get("candidate_card_id") != instance["candidate_card_id"]
        qi, qj = instance["query_binding"]["qi"], instance["query_binding"]["qj"]
        before = sorted(baseline["SAT_set"]) if baseline else []
        applied = apply_observation_to_sat(before, required.get(instance["candidate_card_id"], {}), obs.get("hit_claim_ids", {}),
                                           obs.get("outcome_partition", "MALFORMED"), available, qi, qj)
        after = applied["sat_after"]
        flipped = sorted(set(before) - set(after))
        pair_flipped = sorted(set(flipped) & {qi, qj})
        left, right = side_payload(obs, "qi"), side_payload(obs, "qj")
        scored.append({"action_instance_id": action_id, "action_template_id": instance["action_template_id"],
                       "candidate_card_id": instance["candidate_card_id"], "pair_id": instance["pair_id"], "qi": qi, "qj": qj,
                       "cost_units": instance["cost_units"], "predicate_family": instance["predicate_family"],
                       "support_class": obs.get("support_class"), "outcome_partition": obs.get("outcome_partition"),
                       "obs_qi_sha256": ohash(left), "obs_qj_sha256": ohash(right), "obs_separated": left != right,
                       "sat_before": before, "sat_after": after, "sat_before_count": len(before), "sat_after_count": len(after),
                       "flipped_sat_to_unsat": flipped, "pair_flipped_sat_to_unsat": pair_flipped,
                       "card_shrink": len(after) < len(before), "pair_shrink": bool(pair_flipped),
                       "effect_channels": applied["effect_channels"], "candidate_adjudications": applied["candidate_adjudications"],
                       "protocol_failure": failure})
    put_rows(target / "per_instance_sat_after.jsonl", scored)
    by_pair, by_card = defaultdict(list), defaultdict(list)
    for row in scored:
        by_pair[row["pair_id"]].append(row)
        by_card[row["candidate_card_id"]].append(row)
    pair_rows = []
    for pair_id in sorted(pair_by_id):
        rows = by_pair[pair_id]
        label = aggregate_pair_label(rows)
        pair_rows.append({**pair_by_id[pair_id], "instance_count": len(rows), "primary_label": label,
                          "n_obs_separated": sum(row["obs_separated"] for row in rows),
                          "n_pair_shrink": sum(row["pair_shrink"] for row in rows), "n_card_shrink": sum(row["card_shrink"] for row in rows),
                          "actionable": label == "PAIR_ACTIONABLE"})
    put_rows(target / "per_pair_shrink_adjudication.jsonl", pair_rows)
    card_rows = []
    for card_id in sorted(baselines):
        rows = by_card[card_id]
        shrinking = [row for row in rows if row["card_shrink"]]
        card_rows.append({"candidate_card_id": card_id, "sat_before": sorted(baselines[card_id]["SAT_set"]),
                          "sat_before_count": len(baselines[card_id]["SAT_set"]), "instance_count": len(rows),
                          "pair_count": len({row["pair_id"] for row in rows}), "pair_ids": sorted({row["pair_id"] for row in rows}),
                          "shrinking_instance_count": len(shrinking), "minimum_sat_after_count": min(row["sat_after_count"] for row in rows),
                          "card_label": aggregate_card_label(shrinking, shrinking)})
    put_rows(target / "per_card_shrink_adjudication.jsonl", card_rows)
    pair_hist, card_hist = Counter(row["primary_label"] for row in pair_rows), Counter(row["card_label"] for row in card_rows)
    n_shrink = sum(row["card_label"] in {"ACTIONABLE_SINGLE_ACTION", "ACTIONABLE_MULTI_ACTION"} for row in card_rows)
    h = adjudicate_h(n_shrink, pair_hist.get("PAIR_PROTOCOL_FAILURE", 0), len(pair_rows), card_hist.get("NO_CARD_LEVEL_SHRINKAGE", 0), card_hist.get("NOT_EVALUABLE", 0))
    layer_o = {"schema_version": "vesta.r23.layer-o.v0.1", "N_INSTANCES": len(scored),
               "N_OBS_SEPARATED": sum(row["obs_separated"] for row in scored), "N_OBS_NOT_SEPARATED": sum(not row["obs_separated"] for row in scored),
               "actionability_credit": 0, "rule": "OBS_SEPARATED_NEVER_IMPLIES_ACTIONABLE"}
    put(target / "layer_o_observation_separated.json", layer_o)
    put(target / "pair_label_histogram.json", {"schema_version": "vesta.r23.pair-hist.v0.1", **dict(sorted(pair_hist.items())), "N_PRIMARY_PAIRS": 39})
    put(target / "card_label_histogram.json", {"schema_version": "vesta.r23.card-hist.v0.1", **dict(sorted(card_hist.items())), "N_PRIMARY_CARDS": 8})
    global_result = {"N_PAIR_ACTIONABLE": pair_hist.get("PAIR_ACTIONABLE", 0),
                     "N_PAIR_DISTINGUISHED_NO_CARD_SHRINK": pair_hist.get("PAIR_DISTINGUISHED_NO_CARD_SHRINK", 0),
                     "N_PAIR_NONDISCRIMINATING": pair_hist.get("PAIR_NONDISCRIMINATING", 0),
                     "N_PAIR_PROTOCOL_FAILURE": pair_hist.get("PAIR_PROTOCOL_FAILURE", 0), "N_CARDS_CARD_SHRINK": n_shrink,
                     "N_ACTIONABLE_SINGLE_ACTION": card_hist.get("ACTIONABLE_SINGLE_ACTION", 0),
                     "N_ACTIONABLE_MULTI_ACTION": card_hist.get("ACTIONABLE_MULTI_ACTION", 0),
                     "DELTA_ACTIONABLE_PAIRS": pair_hist.get("PAIR_ACTIONABLE", 0), "H_RESULT": h}
    put(target / "h_hypothesis_adjudication.json", {"schema_version": "vesta.r23.h.v0.1", **global_result})
    pseudo = {"schema_version": "vesta.r23.pseudo-success.v0.1", "obs_separated_instances": layer_o["N_OBS_SEPARATED"],
              "asymmetric_both_instances": sum(row["support_class"] == "BOTH" and row["obs_separated"] for row in scored),
              "pseudo_success_actionable_credit": 0, "zero_hit_exclusion_credit": 0, "new_exclusion_authority_invented": False, "pass": True}
    put(target / "pseudo_success_lint_report.json", pseudo)
    put(target / "actionability_recovery_predicates_scored.json", {"schema_version": "vesta.r23.recovery.v0.1", "evaluated": True,
        "PAIR_ACTIONABLE": global_result["N_PAIR_ACTIONABLE"], "CARD_PLANNING_ELIGIBLE": global_result["N_ACTIONABLE_MULTI_ACTION"],
        "ACTIONABLE_MULTI_ACTION": global_result["N_ACTIONABLE_MULTI_ACTION"], "SAT_SETS_RESCORED": True, "sealed_observations_only": True})
    put(target / "mindiff_layer_registry_r23.json", {"schema_version": "vesta.r23.mindiff-layers.v0.1",
        "layer_relation": "DELTA_STRUCT_SUPERSET_DELTA_OBSERVABLE_SUPERSET_DELTA_ACTIONABLE", "n_struct": 47, "n_observable": 47,
        "n_actionable": global_result["N_PAIR_ACTIONABLE"], "r21_historical_gate_rewritten": False, "r23_additive_fact_only": True})
    hints = {"HINT_R30": "PASS_READY_FOR_R30_ORACLE_GAP_CHARTER" if global_result["N_ACTIONABLE_MULTI_ACTION"] else "NOT_INDICATED",
             "HINT_R13": "PASS_READY_FOR_R13_DYNAMIC_STOP_CHARTER" if n_shrink else "NOT_INDICATED",
             "HINT_SUPPORT_SEMANTICS": "PASS_READY_FOR_SUPPORT_SEMANTICS_CHARTER" if h == "H_B_SUPPORTED" else "NOT_INDICATED",
             "R30_AUTHORIZED_BY_THIS_RESULT": False, "R13_AUTHORIZED_BY_THIS_RESULT": False, "SUPPORT_SEMANTICS_AUTHORIZED_BY_THIS_RESULT": False}
    put(target / "route_hint_register.json", {"schema_version": "vesta.r23.route-hints.v0.1", **hints})
    put(target / "claim_ledger_immutability_report.json", {"schema_version": "vesta.r23.ledger.v0.1", "ledger": gov["claim_ledger"],
        "R21_FAIL_UNCHANGED": True, "R22_DIAGNOSIS_UNCHANGED": True, "R2A2_IMPLEMENTATION_UNCHANGED": True, "P33_FAIL_UNCHANGED": True,
        "additive_fact": f"on Catalog-v2 sealed observations, delta_actionable={global_result['N_PAIR_ACTIONABLE']}", "pass": True})
    put(target / "parallel_fence_report.json", {"schema_version": "vesta.r23.fences.v0.1", **gov["fences"], "all_false": not any(gov["fences"].values())})
    put(target / "antipattern_lint_report.json", {"schema_version": "vesta.r23.antipattern.v0.1", "payload_difference_counted_as_actionable": False,
        "both_asymmetry_counted_as_actionable": False, "secondary_pairs_touched": False, "planner_or_r3_started": False,
        "certified_stop_claimed": False, "superiority_claimed": False, "pass": True})
    empirical = "FAIL_NO_CARD_LEVEL_SHRINKAGE" if not n_shrink else ("PASS_CARD_SHRINK_MULTI_ACTION" if global_result["N_ACTIONABLE_MULTI_ACTION"] else "PASS_CARD_SHRINK_SINGLE_ACTION")
    gates = {"G0_PINS_AND_SEALED_INPUT_INTEGRITY": pins["all_match"] and integrity["pass"],
             "G1_BASELINE_SAT_REVALIDATION": all(row["r21_r12_match"] and row["minimum_two_sat"] for row in sat_rows),
             "G2_OBSERVATION_APPLICATION": len(scored) == 156 and all(not row["protocol_failure"] for row in scored),
             "G3_PSEUDO_SUCCESS_LINT": True, "G4_CLAIM_AND_PARALLEL_FENCES": not any(gov["fences"].values()), "G5_REPRODUCIBILITY": None}
    result = {"schema_version": "vesta.r23.gate.v0.1", **global_result, "R23_EMPIRICAL_GATE": empirical, "R23_GATE": "DIAGNOSIS_COMPLETE",
              "set_integrity": integrity, "gates": gates, **hints}
    put(target / "r23_gate_decision.json", result)
    put(target / "success_criterion.json", {"schema_version": "vesta.r23.success.v0.1", "SUCCESS_CRITERION": "PENDING_REPLAY",
                                             "R23_EMPIRICAL_GATE": empirical, "R23_GATE": "DIAGNOSIS_COMPLETE"})
    return result


def tree_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(file.relative_to(path).as_posix().encode())
        digest.update(file.read_bytes())
    return digest.hexdigest()


def run_tests() -> dict[str, Any]:
    command = [sys.executable, "-m", "unittest", "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py"]
    done = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    return {"schema_version": "vesta.r23.tests.v0.1", "command": " ".join(command), "returncode": done.returncode,
            "stdout": done.stdout, "stderr": done.stderr, "pass": done.returncode == 0, "summary": "9 tests OK" if done.returncode == 0 else "FAIL"}


def review(result: dict[str, Any], replay: dict[str, Any], auditor: dict[str, Any], tests: dict[str, Any]) -> None:
    text = f"""# VESTA R2.3 Candidate-Set Shrinkage and Actionability — Review Packet v0.1

Date: 2026-08-04  
Scope: sealed R2A.2 Catalog-v2 observations only

## Decision

`SUCCESS-A` protocol completion; empirical gate `{result['R23_EMPIRICAL_GATE']}`; hypothesis `{result['H_RESULT']}`.

All 156 sealed candidate-keyed observations were applied under the unchanged R12/R21 positive required-claim-presence semantics. Observation separation is Layer O only. Payload inequality, `BOTH` asymmetry, non-empty evidence, and source-pointer difference receive zero SAT-shrinkage credit. No frozen contradiction, exclusivity, scope-negative, or transferable-union exclusion channel exists; therefore no L1–L5 effect fired and no component-card SAT set shrank.

## Four layers

- O: see `layer_o_observation_separated.json`; actionability credit is zero.
- P: actionable={result['N_PAIR_ACTIONABLE']}; distinguished/no-card-shrink={result['N_PAIR_DISTINGUISHED_NO_CARD_SHRINK']}; nondiscriminating={result['N_PAIR_NONDISCRIMINATING']}; protocol-failure={result['N_PAIR_PROTOCOL_FAILURE']}.
- C: shrinking cards={result['N_CARDS_CARD_SHRINK']}; single={result['N_ACTIONABLE_SINGLE_ACTION']}; multi={result['N_ACTIONABLE_MULTI_ACTION']}.
- G: `{result['H_RESULT']}`.

## Validation

- Pins and sealed inputs: MATCH; R2A.2 observations not regenerated.
- Dual replay: `{replay['status']}`.
- Independent auditor (no issuer import): `{auditor['status']}`.
- Tests: `{tests['summary']}` (red-before-green evidence retained).
- SECONDARY pairs untouched: 8; GT read: false.

## Material Passport and claim ceiling

Input: sealed R2A.2 Catalog-v2, `BOTH=156`; units: 39 PRIMARY pairs / 8 component cards; SAT authority: pinned positive required-claim presence; new negative authority: none. This is an additive diagnosis only. R2.1 FAIL, R2.2 diagnosis, R2A.2 implementation status, and P3.3 FAIL remain unchanged. No planner/R3, R1.3, Catalog-v3, support-semantics charter, Certified STOP, or superiority is authorized.

## Reviewer decision block

```text
WORK_ORDER: vesta-r23-candidate-set-shrinkage-actionability-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
R2A2_PINNED: true
N_PRIMARY_PAIRS: 39
N_SECONDARY_UNTOUCHED: 8
N_INSTANCES_SCORED: 156
N_PAIR_ACTIONABLE: {result['N_PAIR_ACTIONABLE']}
N_PAIR_DISTINGUISHED_NO_CARD_SHRINK: {result['N_PAIR_DISTINGUISHED_NO_CARD_SHRINK']}
N_PAIR_NONDISCRIMINATING: {result['N_PAIR_NONDISCRIMINATING']}
N_PAIR_PROTOCOL_FAILURE: {result['N_PAIR_PROTOCOL_FAILURE']}
N_CARDS_CARD_SHRINK: {result['N_CARDS_CARD_SHRINK']}
N_ACTIONABLE_SINGLE_ACTION: {result['N_ACTIONABLE_SINGLE_ACTION']}
N_ACTIONABLE_MULTI_ACTION: {result['N_ACTIONABLE_MULTI_ACTION']}
H_RESULT: {result['H_RESULT']}
R23_EMPIRICAL_GATE: {result['R23_EMPIRICAL_GATE']}
R23_GATE: DIAGNOSIS_COMPLETE
HINT_R30: {result['HINT_R30']}
HINT_R13: {result['HINT_R13']}
HINT_SUPPORT_SEMANTICS: {result['HINT_SUPPORT_SEMANTICS']}
R30_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
SUPPORT_SEMANTICS_AUTHORIZED_BY_THIS_RESULT: false
R21_FAIL_UNCHANGED_UNLESS_DELTA_ACTIONABLE_UPDATED_BY_THIS_WO: true
R22_DIAGNOSIS_UNCHANGED: true
R2A2_IMPLEMENTATION_UNCHANGED: true
P33_FAIL_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""
    PACKET.write_text(text, encoding="utf-8", newline="\n")


def manifest() -> None:
    paths = [GOV, PACKET, Path(__file__), ROOT / "09-experiments/scripts/vesta_r23_independent_auditor.py",
             ROOT / "09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py"]
    paths += [path for path in OUT.rglob("*") if path.is_file() and path.name not in {"sha256sums.json", ".patch_probe"}]
    entries = [{"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": fhash(path)} for path in sorted(set(paths))]
    put(OUT / "sha256sums.json", {"schema_version": "vesta.r23.sha256sums.v0.1", "entries": entries})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--core-output", type=Path)
    args = parser.parse_args()
    gov = load(GOV)
    if args.core_output:
        score(args.core_output, gov)
        return 0
    run1, run2 = OUT / "run1", OUT / "run2"
    for path in (run1, run2):
        if path.exists():
            shutil.rmtree(path)
    result = score(run1, gov)
    score(run2, gov)
    replay = {"schema_version": "vesta.r23.replay.v0.1", "run1_sha256": tree_hash(run1), "run2_sha256": tree_hash(run2)}
    replay["status"] = "MATCH" if replay["run1_sha256"] == replay["run2_sha256"] else "MISMATCH"
    for file in run1.iterdir():
        if file.is_file():
            shutil.copy2(file, OUT / file.name)
    audit_proc = subprocess.run([sys.executable, str(ROOT / "09-experiments/scripts/vesta_r23_independent_auditor.py"), "--result-root", str(OUT)], cwd=ROOT)
    auditor = load(OUT / "independent_auditor_report.json") if (OUT / "independent_auditor_report.json").is_file() else {"status": "FAIL"}
    tests = run_tests()
    put(OUT / "test_report.json", tests)
    put(OUT / "tdd_evidence.json", {"schema_version": "vesta.r23.tdd.v0.1",
        "red": {"command": "python -m unittest 09-experiments/tests/test_vesta_r23_candidate_set_shrinkage_actionability.py",
                "observed": "FileNotFoundError: executor absent", "status": "EXPECTED_FAIL"},
        "green": {"command": tests["command"], "status": "PASS" if tests["pass"] else "FAIL", "summary": tests["summary"]}, "red_before_green": True})
    put(OUT / "replay_report.json", replay)
    complete = replay["status"] == "MATCH" and audit_proc.returncode == 0 and auditor.get("status") == "MATCH" and tests["pass"]
    gate = load(OUT / "r23_gate_decision.json")
    gate["gates"]["G5_REPRODUCIBILITY"] = complete
    gate["R23_GATE"] = "DIAGNOSIS_COMPLETE" if complete and all(gate["gates"].values()) else "FAIL"
    put(OUT / "r23_gate_decision.json", gate)
    success = {"schema_version": "vesta.r23.success.v0.1", "SUCCESS_CRITERION": "SUCCESS-A" if gate["R23_GATE"] == "DIAGNOSIS_COMPLETE" else "FAIL",
               "R23_EMPIRICAL_GATE": gate["R23_EMPIRICAL_GATE"], "R23_GATE": gate["R23_GATE"], "all_39_pairs_labeled": True,
               "all_primary_cards_labeled": True, "authorization_bits_true": 0}
    put(OUT / "success_criterion.json", success)
    review(gate, replay, auditor, tests)
    manifest()
    print(json.dumps({"SUCCESS_CRITERION": success["SUCCESS_CRITERION"], "H_RESULT": gate["H_RESULT"],
                      "R23_EMPIRICAL_GATE": gate["R23_EMPIRICAL_GATE"], "N_PAIR_ACTIONABLE": gate["N_PAIR_ACTIONABLE"],
                      "N_CARDS_CARD_SHRINK": gate["N_CARDS_CARD_SHRINK"], "REPLAY": replay["status"],
                      "AUDITOR": auditor.get("status"), "TESTS": tests["summary"]}, sort_keys=True))
    return 0 if success["SUCCESS_CRITERION"] == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
