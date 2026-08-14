from __future__ import annotations

import argparse, hashlib, json, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PARTITIONS = ("graph_6", "graph_11", "graph_12", "graph_13")
VA1 = "09-experiments/results/VESTA_PIDS_VA1_MU1_NATURAL_FULL_DOWNSTREAM_ARCHITECTURE_ACTIVATION_QUALIFICATION_v0.1"
MB1R = "09-experiments/results/VESTA_PIDS_MB1R_MATCHED_INPUT_DOWNSTREAM_MECHANISM_COMPARISON_AFTER_MU1R_v0.1"
MU1R = "09-experiments/results/VESTA_PIDS_MU1R_NON_GT_INDEX_ID_ENTITY_UUID_IDENTITY_SURFACE_FREEZE_v0.1"
ORTHRUS = "09-experiments/external/ORTHRUS_e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> int:
    import torch
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(); repo, out = args.repo.resolve(), args.out.resolve()
    checks = []
    def check(cid, ok, observed=None):
        checks.append({"check_id": cid, "status": "MATCH" if ok else "MISMATCH", "observed": observed})

    entry = load(out / "entry_pin_validation.json")
    check("ENTRY_PINS_17", entry["n_pins"] == 17 and entry["n_mismatch"] == 0, [entry["n_pins"], entry["n_mismatch"]])
    check("ENTRY_PINS_REHASH", all(sha(repo / r["path"]) == r["expected_sha256"] == r["actual_sha256"] for r in entry["rows"]), len(entry["rows"]))
    phase0 = load(out / "phase0_freeze_manifest.json")
    check("PHASE0_FROZEN", phase0["status"] == "FROZEN_PASS", phase0["status"])
    check("PHASE0_HASHES", all(sha(out / r["path"]) == r["sha256"] for r in phase0["documents"]), len(phase0["documents"]))
    blind = load(out / "outcome_blind_attestation.json")
    check("OUTCOME_BLIND_AT_FREEZE", blind["predicate_recovery_before_gt_overlay"] and not blind["diagnostic_overlay_executed"] and not blind["gt_fates_used_as_construction_features"], blind)

    pois = {str(r["node_id"]) for r in jsonl(repo / MB1R / "shared_mu1_detector_projection.jsonl") if r["y_hat"] == 1}
    check("POIS_17", len(pois) == 17, len(pois))
    manifest = load(repo / MB1R / "shared_mu1_graph_manifest.json")
    incoming = {p: defaultdict(list) for p in PARTITIONS}; pin_matches = 0
    for row in manifest["rows"]:
        path = repo / ORTHRUS / row["path"]; pin_matches += sha(path) == row["sha256"]
        graph = torch.load(path, map_location="cpu"); partition = row["partition"]
        for src, dst, _key, data in graph.edges(keys=True, data=True):
            if str(dst) in pois:
                incoming[partition][str(dst)].append({"src": str(src), "dst": str(dst), "event_uuid": str(data["event_uuid"]).lower(), "event_type": str(data["label"]), "timestamp_nanos": int(data["time"]), "graph_sha256": row["sha256"], "time_window": int(row["time_window"])})
    check("GRAPH_PINS_333", pin_matches == len(manifest["rows"]) == 333, pin_matches)
    selected = {}
    for partition in PARTITIONS:
        eligible = []
        for poi, rows in incoming[partition].items():
            unique = {(r["timestamp_nanos"], r["event_uuid"], int(r["src"]), int(r["dst"])): r for r in rows}
            ordered = [unique[k] for k in sorted(unique)]
            if len(ordered) >= 2: eligible.append((int(poi), ordered[:8]))
        selected[partition] = min(eligible, key=lambda item: item[0])[1]
    activation = load(repo / VA1 / "activation_run_a.json")
    check("RAW_EDGE_REPLAY_4", all(selected[p] == activation["partitions"][p]["raw_edge_candidates"] for p in PARTITIONS), {p: len(selected[p]) for p in PARTITIONS})
    focals = {p: selected[p][0]["dst"] for p in PARTITIONS}
    check("FOCAL_RULE_REPLAY", focals == {"graph_6": "1209717", "graph_11": "1978297", "graph_12": "990846", "graph_13": "990846"}, focals)

    binding = {str(r["index_id"]): r["canonical_entity_uuid"] for r in jsonl(repo / MU1R / "index_id_to_entity_uuid_binding_table.jsonl")}
    declaration, support, events = set(), set(), set(); slot_matches = 0
    for partition in PARTITIONS:
        edges = selected[partition]; slot = activation["partitions"][partition]["slots"][0]; focal = edges[0]["dst"]
        expected = ("CAUSAL_ROUTE", focal, f"MU1:y_hat=1:{focal}", partition, min(r["timestamp_nanos"] for r in edges), max(r["timestamp_nanos"] for r in edges), "AT_MOST_ONE", ["question_specific_semantic_answer"])
        actual = (slot["question_type"], slot["focal_object"]["focal_object_id"], slot["detector_seed_ref"], slot["boundary_scope"]["dataset_partition"], slot["time_scope"]["start_timestamp"], slot["time_scope"]["end_timestamp"], slot["answer_cardinality"], slot["required_answer_signature_fields"])
        slot_matches += expected == actual and slot["slot_status"] == "VALID_SLOT" and slot["cardinality_authority_valid"]
        declaration.add(binding[focal]); support.update(binding[v] for e in edges for v in (e["src"], e["dst"])); events.update(e["event_uuid"] for e in edges)
    check("SLOT_FIELDS_4", slot_matches == 4, slot_matches)
    check("DECLARATION_SURFACE_3", len(declaration) == 3, sorted(declaration)); check("SUPPORT_SURFACE_6", len(support) == 6, sorted(support)); check("SUPPORT_EVENTS_12", len(events) == 12, sorted(events))
    replay = load(out / "slot_membership_replay_report.json")
    check("DELIVERED_REPLAY_MATCH", replay["status"] == "MATCH" and not replay["gt_read"] and replay["n_slots_match"] == 4, replay["status"])
    check("DELIVERED_SURFACES_MATCH", set(replay["slot_declaration_nodes"]) == declaration and set(replay["candidate_support_nodes"]) == support and set(replay["candidate_support_events"]) == events, [len(declaration), len(support), len(events)])

    overlay = jsonl(out / "gt_overlay_slot_exclusion_table.jsonl"); clauses = Counter(r["exclusion_clause"] for r in overlay)
    expected_clauses = Counter({"EXCLUDED_NOT_IN_MU1_BOUND_GRAPH": 4, "EXCLUDED_NOT_INCIDENT_TO_ANY_FIXED_POI_ADJACENT_EDGE": 60, "EXCLUDED_POI_ADJACENT_BUT_OUTSIDE_SELECTED_FOCAL_RETAINED_EDGE_SUPPORT": 8})
    check("OVERLAY_72_UNIQUE", len(overlay) == len({r["canonical_entity_uuid"] for r in overlay}) == 72, len(overlay)); check("OVERLAY_CLAUSES_4_60_8", clauses == expected_clauses, dict(clauses))
    gt8 = load(out / "vd1_reachable_gt8_slot_exclusion_report.json")
    check("GT8_EXPLAINED", gt8["n_nodes"] == 8 and gt8["all_explained"] and all(r["exclusion_clause"] == "EXCLUDED_POI_ADJACENT_BUT_OUTSIDE_SELECTED_FOCAL_RETAINED_EDGE_SUPPORT" for r in gt8["rows"]), gt8["n_nodes"])
    spec = load(out / "slot_admission_predicate_spec.json"); check("SPEC_GT_BLIND", spec["status"] == "RECOVERED_GT_BLIND" and spec["gt_inputs"] == [], spec["status"])
    classification = load(out / "slot_narrowness_classification.json"); qkeys = sorted(k for k in classification if k.startswith("Q"))
    check("SEMANTIC_CLASSIFICATION", classification["primary"] == "SEMANTIC_CONSEQUENCE_OF_CURRENT_QUESTION" and not classification["implementation_divergence_found"], classification["primary"]); check("OWNER_Q1_Q5", len(qkeys) == 5 and all(classification[k]["answered"] for k in qkeys), qkeys)
    counters = load(out / "runtime_counter_report.json"); zero_keys = ("n_slot_membership_rewrites", "n_poi_expansions", "n_ht2_or_cardinality_edits", "n_mb2_comparison_reruns", "n_hypothesis_generator_edits")
    check("ZERO_MUTATION_COUNTERS", all(counters[k] == 0 for k in zero_keys) and not counters["detection_rerun"], counters)
    gate = load(out / "vesta_pids_is1_gate_decision.json"); check("GATE_SUCCESS_A", gate["success_criterion"] == "SUCCESS-A" and gate["vesta_pids_is1_gate"] == "PASS_INVESTIGATIONSLOT_ADMISSION_BOUNDARY_AUDITED", gate["vesta_pids_is1_gate"])
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode != 0; check("GIT_NOT_STAGED", not staged, staged)
    mismatch = sum(r["status"] != "MATCH" for r in checks)
    report = {"schema_version": "vesta-pids-is1-independent-verifier-v0.1", "generator_module_imported": False, "third_replay": True, "gt_read_after_natural_replay_only": True, "slot_rewrite": False, "checks": checks, "n_checks": len(checks), "n_match": len(checks) - mismatch, "n_mismatch": mismatch, "status": "MATCH" if mismatch == 0 else "MISMATCH"}
    (out / "independent_verifier_report.json").write_bytes(canonical(report)); print(json.dumps({"status": report["status"], "checks": len(checks), "mismatch": mismatch}, sort_keys=True)); return 0 if mismatch == 0 else 2


if __name__ == "__main__": raise SystemExit(main())