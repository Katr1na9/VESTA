#!/usr/bin/env python3
"""Independent R2.3 auditor; intentionally does not import the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOVERNANCE = ROOT / "09-experiments/governance/gate2-vesta-r23-candidate-set-shrinkage-actionability-v0.1.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def norm(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: norm(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        values = [norm(item) for item in value]
        return sorted(values, key=lambda item: json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return value


def side(observation: dict[str, Any], role: str) -> Any:
    return norm({key: observation.get(key, {}).get(role, {} if key in {"matched_predicate_values", "subject_object_bindings"} else [])
                 for key in ("hit_claim_ids", "hit_source_pointers", "hit_stages", "matched_predicate_values", "subject_object_bindings")})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-root", type=Path, required=True)
    out = parser.parse_args().result_root.resolve()
    gov = load(GOVERNANCE)
    obs_path = ROOT / gov["sealed_inputs"]["observations"]
    before_hash = sha(obs_path)
    observations = rows(obs_path)
    instances = rows(ROOT / gov["sealed_inputs"]["instances"])
    primary = load(ROOT / gov["baseline_sat"]["primary_pair_registry"])["pairs"]
    baselines = {row["candidate_id"]: sorted(row["SAT_set"]) for row in rows(ROOT / gov["baseline_sat"]["registry"])
                 if row["readiness"] == "COMPONENT_LEVEL_READY"}
    obs_by_id = {row["action_instance_id"]: row for row in observations}
    inst_by_id = {row["action_instance_id"]: row for row in instances}
    expected = []
    by_pair: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for action_id in sorted(inst_by_id):
        instance, observation = inst_by_id[action_id], obs_by_id[action_id]
        sat = baselines[instance["candidate_card_id"]]
        row = {"action_instance_id": action_id, "pair_id": instance["pair_id"], "candidate_card_id": instance["candidate_card_id"],
               "sat_before": sat, "sat_after": list(sat), "card_shrink": False, "pair_shrink": False,
               "obs_separated": side(observation, "qi") != side(observation, "qj"),
               "protocol_failure": observation.get("pair_id") != instance["pair_id"] or observation.get("candidate_card_id") != instance["candidate_card_id"]}
        expected.append(row)
        by_pair[row["pair_id"]].append(row)

    pair_labels = {}
    for pair in primary:
        pair_rows = by_pair[pair["pair_id"]]
        if any(row["protocol_failure"] for row in pair_rows):
            label = "PAIR_PROTOCOL_FAILURE"
        elif any(row["card_shrink"] and row["pair_shrink"] for row in pair_rows):
            label = "PAIR_ACTIONABLE"
        elif any(row["obs_separated"] for row in pair_rows):
            label = "PAIR_DISTINGUISHED_NO_CARD_SHRINK"
        else:
            label = "PAIR_NONDISCRIMINATING"
        pair_labels[pair["pair_id"]] = label
    card_labels = {card: "NO_CARD_LEVEL_SHRINKAGE" for card in baselines}
    issued_i = {row["action_instance_id"]: row for row in rows(out / "per_instance_sat_after.jsonl")}
    issued_p = {row["pair_id"]: row for row in rows(out / "per_pair_shrink_adjudication.jsonl")}
    issued_c = {row["candidate_card_id"]: row for row in rows(out / "per_card_shrink_adjudication.jsonl")}
    instance_match = len(issued_i) == 156 and all(
        issued_i.get(row["action_instance_id"], {}).get(key) == row[key]
        for row in expected for key in ("sat_before", "sat_after", "card_shrink", "pair_shrink", "obs_separated"))
    pair_match = len(issued_p) == 39 and all(issued_p.get(pair_id, {}).get("primary_label") == label for pair_id, label in pair_labels.items())
    card_match = len(issued_c) == 8 and all(issued_c.get(card, {}).get("card_label") == label for card, label in card_labels.items())
    hist = Counter(pair_labels.values())
    expected_h = {"N_PAIR_ACTIONABLE": hist.get("PAIR_ACTIONABLE", 0),
                  "N_PAIR_DISTINGUISHED_NO_CARD_SHRINK": hist.get("PAIR_DISTINGUISHED_NO_CARD_SHRINK", 0),
                  "N_PAIR_NONDISCRIMINATING": hist.get("PAIR_NONDISCRIMINATING", 0),
                  "N_PAIR_PROTOCOL_FAILURE": hist.get("PAIR_PROTOCOL_FAILURE", 0),
                  "N_CARDS_CARD_SHRINK": 0, "N_ACTIONABLE_SINGLE_ACTION": 0, "N_ACTIONABLE_MULTI_ACTION": 0,
                  "DELTA_ACTIONABLE_PAIRS": hist.get("PAIR_ACTIONABLE", 0),
                  "H_RESULT": "H_B_SUPPORTED" if hist.get("PAIR_PROTOCOL_FAILURE", 0) == 0 else "INCONCLUSIVE"}
    issued_h = load(out / "h_hypothesis_adjudication.json")
    h_match = all(issued_h.get(key) == value for key, value in expected_h.items())
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    no_issuer_import = all(not name.endswith("vesta_r23_candidate_set_shrinkage_actionability") for name in imports)
    immutable = before_hash == sha(obs_path)
    passed = (len(expected) == 156 and len(pair_labels) == 39 and len(card_labels) == 8 and instance_match and pair_match and card_match
              and h_match and immutable and no_issuer_import and gov["observation_application_rule"]["available_effect_channels"] == [])
    report = {"schema_version": "vesta.r23.independent-auditor.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_imported": not no_issuer_import, "observations_byte_immutable": immutable, "instances_recomputed": len(expected),
              "pairs_recomputed": len(pair_labels), "cards_recomputed": len(card_labels), "instance_match": instance_match,
              "pair_match": pair_match, "card_match": card_match, "h_match": h_match, "expected_pair_histogram": dict(sorted(hist.items())),
              "expected_h": expected_h, "available_effect_channels": gov["observation_application_rule"]["available_effect_channels"],
              "secondary_pairs_consumed": 0, "new_exclusion_authority": False}
    write(out / "independent_auditor_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
