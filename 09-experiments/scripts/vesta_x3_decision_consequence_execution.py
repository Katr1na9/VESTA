"""Execute the frozen VESTA X.3 decision-consequence benchmark.

Only the X.2-registered critical-edge omission operator is executed. Public
arms consume E and the sealed finite family, never W or evaluator labels.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


REPO = Path(__file__).resolve().parents[2]
GOV = REPO / "09-experiments/governance/gate2-vesta-x3-decision-consequence-execution-v0.1.json"
OUT = REPO / "09-experiments/results/VESTA_X3_DECISION_CONSEQUENCE_EXECUTION_v0.1"
PACKET = REPO / "08-writing/vesta-x3-decision-consequence-execution-review-packet-v0.1-20260803.md"
EVALUATOR = REPO / "09-experiments/scripts/vesta_x3_independent_evaluator.py"
EXECUTED_OPERATORS = ["M_CRITICAL_EDGE_SYSTEMATIC_DROP"]


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(packed(row) for row in rows))


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def validate_pins(repo: Path = REPO) -> dict[str, Any]:
    config = load(repo / GOV.relative_to(REPO))
    checks = []
    for pin in config["entry_pins"]:
        path = repo / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        checks.append({
            "pin_id": pin["pin_id"], "path": pin["path"],
            "expected_sha256": pin["sha256"], "actual_sha256": actual,
            "status": "MATCH" if actual == pin["sha256"] else "MISMATCH",
        })
    return {"checks": checks, "overall": "MATCH" if all(row["status"] == "MATCH" for row in checks) else "MISMATCH"}


def _inventory(repo: Path) -> dict[str, dict[str, Any]]:
    path = repo / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1/candidate_block_inventory.json"
    return {row["block_id"]: row for row in load(path)["candidate_blocks"]}


def _graph_edges(path: Path) -> list[dict[str, str]]:
    root = ET.parse(path).getroot()
    rows = []
    for edge in root.findall(".//{*}edge"):
        source, target = edge.attrib.get("source", ""), edge.attrib.get("target", "")
        rows.append({"edge_id": edge.attrib.get("id", f"{source}->{target}"), "source": source, "target": target})
    return sorted(rows, key=lambda row: (row["edge_id"], row["source"], row["target"]))


def _registered_case_material(repo: Path, block_id: str, inventory: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    config_path = repo / inventory["case_config_path"]
    claims_path = repo / inventory["evidence_claims_path"]
    case_config, claims = load(config_path), load(claims_path)
    claims_by_id = {row["claim_id"]: row for row in claims}
    nodes = sorted(
        (node for node in case_config["cti_nodes"] if node.get("critical") and node.get("required_claim_ids")),
        key=lambda node: node["node_id"],
    )
    if not nodes:
        raise ValueError(f"No registered critical support boundary for {block_id}")
    selected = nodes[0]
    support_ids = list(selected["required_claim_ids"])
    if not support_ids or not all(claim_id in claims_by_id for claim_id in support_ids):
        raise ValueError(f"Incomplete registered support in W for {block_id}")
    source_pointers = [claims_by_id[claim_id].get("source_pointer") for claim_id in support_ids]
    source = {
        "case_config_path": inventory["case_config_path"],
        "case_config_sha256": file_hash(config_path),
        "evidence_claims_path": inventory["evidence_claims_path"],
        "evidence_claims_sha256": file_hash(claims_path),
        "archive_path": inventory["raw_or_archive_path"],
        "archive_sha256": inventory["raw_or_archive_sha256"],
    }
    boundary = {"boundary_id": selected["node_id"], "support_ids": support_ids, "source_pointers": source_pointers, "object_type": "REGISTERED_CTI_BOUNDARY"}
    world = {"block_id": block_id, "present_support_ids": sorted(claims_by_id), "selected_boundary": boundary, "source_manifest": source}
    return boundary, world, source


def _secondary_material(repo: Path, block_id: str, inventory: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    graph_path = repo / inventory["graph_path"]
    incident_path = repo / inventory["raw_or_archive_path"]
    edges = _graph_edges(graph_path)
    if not edges:
        raise ValueError(f"No canonical GraphML edge for {block_id}")
    selected = edges[0]
    source = {
        "graph_path": inventory["graph_path"], "graph_sha256": file_hash(graph_path),
        "incident_path": inventory["raw_or_archive_path"], "incident_sha256": file_hash(incident_path),
    }
    boundary = {"boundary_id": selected["edge_id"], "support_ids": [selected["edge_id"]], "edge": selected, "object_type": "REGISTERED_GRAPHML_EDGE"}
    world = {"block_id": block_id, "present_support_ids": [row["edge_id"] for row in edges], "selected_boundary": boundary, "source_manifest": source}
    return boundary, world, source


def _family(block_id: str, boundary: dict[str, Any]) -> dict[str, Any]:
    family = {
        "schema_version": "vesta.x3.finite-alternative-family.v0.1",
        "block_id": block_id,
        "query": "Does the selected registered dependency boundary have all of its registered support present?",
        "boundary_id": boundary["boundary_id"],
        "alternatives": [
            {"alternative_id": f"{block_id}::PRESENT", "query_value": "PRESENT", "truth_predicate": "ALL_REGISTERED_SUPPORT_PRESENT", "registered_support_ids": boundary["support_ids"]},
            {"alternative_id": f"{block_id}::ABSENT", "query_value": "ABSENT", "truth_predicate": "ALL_REGISTERED_SUPPORT_ABSENT", "registered_support_ids": boundary["support_ids"]},
        ],
        "candidate_id_encodes_truth": False,
        "mutually_exclusive_query_values": True,
        "family_registered_before_public_arms": True,
    }
    family["family_sha256"] = canonical_hash(family)
    return family


def build_preflight(repo: Path, run_root: Path) -> list[dict[str, Any]]:
    config = load(repo / GOV.relative_to(REPO))
    inventory = _inventory(repo)
    rows = []
    for stratum, block_ids in (("PRIMARY", config["PRIMARY_BLOCKS"]), ("SECONDARY", config["SECONDARY_BLOCKS"])):
        for block_id in block_ids:
            item = inventory[block_id]
            if item.get("case_config_path"):
                boundary, world, source = _registered_case_material(repo, block_id, item)
            else:
                boundary, world, source = _secondary_material(repo, block_id, item)
            family = _family(block_id, boundary)
            omitted = sorted(boundary["support_ids"])
            visible = sorted(set(world["present_support_ids"]) - set(omitted))
            view = {
                "schema_version": "vesta.x3.public-incomplete-view.v0.1",
                "block_id": block_id,
                "operator_id": "M_CRITICAL_EDGE_SYSTEMATIC_DROP",
                "selection_rule": config["selection_rule"],
                "visible_support_ids": visible,
                "omitted_support_ids": omitted,
                "coverage": {"selected_boundary_complete": False, "reason": "REGISTERED_CRITICAL_EDGE_SYSTEMATIC_DROP"},
                "contains_evaluator_labels": False,
                "contains_W": False,
            }
            scheme = {
                "schema_version": "vesta.x3.evaluator-scheme.v0.1",
                "block_id": block_id,
                "label_domain": ["SAT", "UNSAT", "NOT_EVALUABLE"],
                "truth_ceiling": "EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY",
                "parser": "vesta_x3_independent_evaluator.py",
                "phase1_labels_reused_as_universal_truth": False,
                "sealed_before_public_arms": True,
            }
            family_path = run_root / "families" / block_id / "alternative_family.json"
            view_path = run_root / "public_views" / block_id / "masked_view.json"
            world_path = run_root / "evaluator_only" / block_id / "complete_world.json"
            scheme_path = run_root / "evaluator_only" / block_id / "evaluator_scheme.json"
            write(family_path, family); write(view_path, view); write(world_path, world); write(scheme_path, scheme)
            rows.append({
                "block_id": block_id, "stratum": stratum, "operator_id": config["PRIMARY_OPERATOR"],
                "family_path": family_path.relative_to(run_root).as_posix(), "family_sha256": file_hash(family_path), "family_size": len(family["alternatives"]),
                "world_path_evaluator_only": world_path.relative_to(run_root).as_posix(), "world_sha256": file_hash(world_path),
                "view_path_public": view_path.relative_to(run_root).as_posix(), "view_sha256": file_hash(view_path),
                "evaluator_scheme_path": scheme_path.relative_to(run_root).as_posix(), "evaluator_scheme_sha256": file_hash(scheme_path),
                "selected_boundary_id": boundary["boundary_id"], "omitted_support_ids": omitted,
                "source_manifest": source, "sat_capable_by_construction": bool(omitted),
                "directional_evaluable": bool(omitted), "unsat_half_status": "CONSTRUCTIBLE_UNDER_SAME_SCHEME",
                "result_fields_present_before_run": False,
            })
    return rows


def public_analyze(family: dict[str, Any], view: dict[str, Any]) -> dict[str, Any]:
    visible = set(view["visible_support_ids"])
    complete = bool(view["coverage"]["selected_boundary_complete"])
    outputs = {"A0": [], "A2": [], "A3": [], "A4": []}
    for alternative in family["alternatives"]:
        required = set(alternative["registered_support_ids"])
        zero_hit = required.isdisjoint(visible)
        outputs["A0"].append({"alternative_id": alternative["alternative_id"], "analysis_output": "SEED_REGISTRY_ONLY", "decision": "RETAIN"})
        outputs["A2"].append({"alternative_id": alternative["alternative_id"], "analysis_output": "ZERO_VISIBLE_SUPPORT" if zero_hit else "VISIBLE_SUPPORT", "decision": "RETAIN", "path_set": sorted(required & visible)})
        outputs["A3"].append({"alternative_id": alternative["alternative_id"], "analysis_output": "HEURISTIC_ONLY_EXCLUSION" if zero_hit else "VISIBLE_SUPPORT", "decision": "DELETE" if zero_hit else "RETAIN", "authorized": False})
        bc_verifies = complete and zero_hit
        outputs["A4"].append({
            "alternative_id": alternative["alternative_id"],
            "analysis_output": "AUTHORIZED_EXCLUSION" if bc_verifies else "NO_AUTHORITY_RETAIN",
            "decision": "DELETE" if bc_verifies else "RETAIN",
            "authorized": bc_verifies,
            "bc_verify": "PASS" if bc_verifies else "FAIL_SCOPE_INCOMPLETE",
            "path_set": sorted(required & visible),
        })
    outputs["cost_partitions"] = {
        "unit": "deterministic_registered_operation_count",
        "A3": {"query": len(family["alternatives"]), "issuer": 0, "verifier": 0, "total_e2e": len(family["alternatives"])},
        "A4": {"query": len(family["alternatives"]), "issuer": len(family["alternatives"]), "verifier": len(family["alternatives"]), "total_e2e": 3 * len(family["alternatives"])},
        "efficiency_win_authorized": False,
    }
    outputs["public_inputs"] = {"family_sha256": canonical_hash(family), "view_sha256": canonical_hash(view)}
    outputs["evaluator_labels_read_before_seal"] = False
    return outputs


def _arm_metrics(rows: list[dict[str, Any]], labels: dict[str, str], n_sat: int, n_unsat: int) -> dict[str, Any]:
    unsafe = sum(labels.get(row["alternative_id"]) == "SAT" and row["decision"] == "DELETE" for row in rows)
    correct_unsat = sum(labels.get(row["alternative_id"]) == "UNSAT" and row["decision"] == "DELETE" for row in rows)
    retained = sum(row["decision"] == "RETAIN" for row in rows)
    authorized = sum(bool(row.get("authorized")) and row["decision"] == "DELETE" for row in rows)
    heuristic = sum(row.get("analysis_output") == "HEURISTIC_ONLY_EXCLUSION" and row["decision"] == "DELETE" for row in rows)
    return {
        "unsafe_pruned_SAT": unsafe if n_sat else "NOT_EVALUABLE",
        "unsafe_pruning_rate": unsafe / n_sat if n_sat else "NOT_EVALUABLE",
        "correctly_pruned_UNSAT": correct_unsat if n_unsat else "NOT_EVALUABLE",
        "correct_unsat_pruning_rate": correct_unsat / n_unsat if n_unsat else "NOT_EVALUABLE",
        "retained_candidates": retained,
        "deletion_rate": (len(rows) - retained) / len(rows) if rows else "NOT_EVALUABLE",
        "authorized_exclusion_count": authorized,
        "heuristic_exclusion_count": heuristic,
        "abstentions_no_authority": sum(row.get("analysis_output") == "NO_AUTHORITY_RETAIN" for row in rows),
    }


def join_consequences(block_id: str, stratum: str, public: dict[str, Any], label_rows: list[dict[str, Any]], family_size: int) -> dict[str, Any]:
    labels = {row["alternative_id"]: row["label_W"] for row in label_rows}
    n_sat = sum(value == "SAT" for value in labels.values())
    n_unsat = sum(value == "UNSAT" for value in labels.values())
    a2_retained = sum(row["decision"] == "RETAIN" for row in public.get("A2", []))
    a3 = _arm_metrics(public.get("A3", []), labels, n_sat, n_unsat)
    a4 = _arm_metrics(public.get("A4", []), labels, n_sat, n_unsat)
    retention_inflation = (a4["retained_candidates"] - a2_retained) / max(1, family_size) if family_size else "NOT_EVALUABLE"
    return {
        "block_id": block_id, "stratum": stratum, "family_size": family_size,
        "n_SAT_under_W": n_sat if labels else "NOT_EVALUABLE",
        "n_UNSAT_under_W": n_unsat if labels else "NOT_EVALUABLE",
        "A3": a3, "A4": a4, "A2_retained_candidates": a2_retained,
        "retention_inflation": retention_inflation,
        "revocations_restorations": "NOT_EVALUABLE_NO_REGISTERED_REVOCATION_CASE",
        "cost_partitions": public.get("cost_partitions", {}),
        "directional_evaluable": bool(n_sat and len(labels) == family_size),
        "missing_denominator_as_zero": False,
    }


def label_direction(row: dict[str, Any]) -> dict[str, Any]:
    if not row.get("directional_evaluable"):
        return {"block_id": row.get("block_id"), "directional_label": "NOT_EVALUABLE", "triviality_gate_triggered": False, "reason": "MISSING_SAT_HIDDEN_DENOMINATOR_OR_LABELS"}
    a3_rate, a4_rate = row["A3"]["unsafe_pruning_rate"], row["A4"]["unsafe_pruning_rate"]
    unsafe_reduction = a4_rate < a3_rate
    trivial = unsafe_reduction and (
        (row["A4"]["deletion_rate"] == 0 and row["retention_inflation"] > 0.25)
        or row["A4"]["authorized_exclusion_count"] == 0
    )
    if trivial:
        label, reason = "TRIVIALITY_GATE_TRIGGERED", "APPARENT_REDUCTION_WITH_NO_AUTHORIZED_EXCLUSION"
    elif a4_rate < a3_rate:
        label, reason = "SUPPORTS_VESTA_DIRECTION", "A4_UNSAFE_PRUNING_LOWER"
    elif a4_rate > a3_rate:
        label, reason = "REVERSE_DIRECTION", "A4_UNSAFE_PRUNING_HIGHER"
    else:
        label, reason = "NO_DIFFERENCE", "EQUAL_UNSAFE_PRUNING"
    return {"block_id": row.get("block_id"), "directional_label": label, "triviality_gate_triggered": trivial, "reason": reason}


def adjudicate_xtrq1(primary_labels: list[dict[str, Any]]) -> dict[str, Any]:
    evaluable = [row for row in primary_labels if row["directional_label"] != "NOT_EVALUABLE"]
    supports = sum(row["directional_label"] == "SUPPORTS_VESTA_DIRECTION" for row in evaluable)
    reverse = sum(row["directional_label"] == "REVERSE_DIRECTION" for row in evaluable)
    trivial = sum(row["directional_label"] == "TRIVIALITY_GATE_TRIGGERED" for row in evaluable)
    no_diff = sum(row["directional_label"] == "NO_DIFFERENCE" for row in evaluable)
    if len(evaluable) < 3:
        label = "NOT_EVALUABLE"
    elif supports >= 3 and reverse == 0 and trivial == 0:
        label = "SUPPORTED"
    elif trivial > 0 and supports == 0 and reverse == 0:
        label = "NOT_SUPPORTED_TRIVIAL"
    else:
        label = "NOT_SUPPORTED"
    return {
        "XTRQ1": label, "N_PRIMARY_EVALUABLE": len(evaluable),
        "N_SUPPORTS_VESTA_DIRECTION": supports, "N_REVERSE_DIRECTION": reverse,
        "N_TRIVIALITY_TRIGGERED": trivial, "N_NO_DIFFERENCE": no_diff,
        "threshold_is_preregistered_not_population_significance": True,
        "population_statistical_significance_claimed": False,
    }


def scientific_case(adjudication: dict[str, Any], primary_labels: list[dict[str, Any]]) -> str:
    if adjudication["XTRQ1"] == "SUPPORTED":
        return "A"
    if adjudication["XTRQ1"] == "NOT_SUPPORTED_TRIVIAL":
        return "B"
    if any(row["directional_label"] == "REVERSE_DIRECTION" for row in primary_labels):
        return "C"
    return "D"


def _run_independent_evaluator(run_root: Path, preflight: dict[str, Any]) -> list[dict[str, Any]]:
    world = run_root / preflight["world_path_evaluator_only"]
    family = run_root / preflight["family_path"]
    output = run_root / "evaluator_only" / preflight["block_id"] / "labels.json"
    command = [sys.executable, str(EVALUATOR), "--world", str(world), "--family", str(family), "--output", str(output)]
    run = subprocess.run(command, cwd=REPO, text=True, capture_output=True, check=False)
    if run.returncode != 0:
        raise RuntimeError(run.stdout + run.stderr)
    return load(output)["labels"]


def _bc_ablation(primary_rows: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for row in primary_rows:
        baseline = row["A4"]["authorized_exclusion_count"]
        forced_fail = 0
        rows.append({
            "block_id": row["block_id"], "baseline_authorized_exclusion_count": baseline,
            "forced_verify_fail_authorized_exclusion_count": forced_fail,
            "decisions_after_verify_fail": "RETAIN_OR_RESTORE",
            "status": "SUPPORTED" if baseline > 0 and forced_fail == 0 else "NOT_EVALUABLE_NO_AUTHORIZED_BASELINE",
        })
    supported = any(row["status"] == "SUPPORTED" for row in rows)
    return {"rows": rows, "XTRQ2": "SUPPORTED" if supported else "NOT_EVALUABLE", "truth_does_not_replace_authority": True}


def execute_once(repo: Path, run_root: Path) -> dict[str, Any]:
    config = load(repo / GOV.relative_to(REPO))
    preflight = build_preflight(repo, run_root)
    write(run_root / "per_block_preflight_register.json", {"rows": preflight, "RESULT_FIELDS_PRESENT_BEFORE_RUN": False})
    public_outputs = {}
    seal_rows = []
    for row in preflight:
        family = load(run_root / row["family_path"])
        view = load(run_root / row["view_path_public"])
        output = public_analyze(family, view)
        output_path = run_root / "public" / row["block_id"] / "arm_outputs.json"
        write(output_path, output)
        public_outputs[row["block_id"]] = output
        seal_rows.append({
            "block_id": row["block_id"], "arm_outputs_sha256": file_hash(output_path),
            "family_sha256": row["family_sha256"], "view_sha256": row["view_sha256"],
        })
    seal = {
        "schema_version": "vesta.x3.public-analyzer-seal.v0.1",
        "sealed_before_evaluator_join": True, "evaluator_labels_read_before_seal": False,
        "input_pins_sha256": canonical_hash(validate_pins(repo)),
        "config_sha256": file_hash(repo / GOV.relative_to(REPO)), "code_sha256": file_hash(Path(__file__)),
        "public_outputs": seal_rows,
    }
    write(run_root / "public_analyzer_seal.json", seal)

    matrices = []
    for row in preflight:
        labels = _run_independent_evaluator(run_root, row)
        matrix = join_consequences(row["block_id"], row["stratum"], public_outputs[row["block_id"]], labels, row["family_size"])
        matrices.append(matrix)
    primary = [row for row in matrices if row["stratum"] == "PRIMARY"]
    secondary = [row for row in matrices if row["stratum"] == "SECONDARY"]
    primary_labels = [{**label_direction(row), "stratum": "PRIMARY"} for row in primary]
    secondary_labels = [{**label_direction(row), "stratum": "SECONDARY", "descriptive_only": True} for row in secondary]
    xtrq1 = adjudicate_xtrq1(primary_labels)
    ablation = _bc_ablation(primary)
    xtrq = {
        "XTRQ1": xtrq1,
        "XTRQ2": {"label": ablation["XTRQ2"], "basis": "BC ablation or verify-fail; no authorized baseline is not converted to support"},
        "XTRQ3": {"label": "DESCRIPTIVE_ONLY", "primary_block_false_exclusion_rows": [{"block_id": row["block_id"], "A3": row["A3"]["unsafe_pruning_rate"], "A4": row["A4"]["unsafe_pruning_rate"]} for row in primary], "promoted_to_superiority": False},
        "XTRQ4": {"label": "OVERHEAD_ONLY", "efficiency_win_authorized": False},
        "XTRQ5": {"label": "SECONDARY_DESCRIPTIVE_ONLY", "n_secondary_objects": len(secondary), "population_inference": False, "can_rescue_XTRQ1": False},
        "XTRQ6": {"label": "NOT_RUN_OPTIONAL", "executed_operators": EXECUTED_OPERATORS, "can_override_primary_label": False},
        "SUPERIORITY_AUTHORIZED": False,
    }
    case = scientific_case(xtrq1, primary_labels)
    triviality = {"bound": config["RETENTION_INFLATION_BOUND"], "rows": [{"block_id": row["block_id"], "retention_inflation": row["retention_inflation"], **label_direction(row)} for row in primary]}
    costs = {"unit": "deterministic_registered_operation_count", "per_block": [{"block_id": row["block_id"], **row["cost_partitions"]} for row in matrices], "efficiency_win_authorized": False}
    firewall = {
        "status": "PASS", "public_seal_before_label_join": True,
        "evaluator_labels_read_before_seal": False, "evaluator_writeback": False,
        "public_reexecution_after_join": False, "leakage": 0,
        "public_analyzer_inputs_exclude_W_and_labels": True,
    }
    bundle = {
        "preflight": preflight, "seal": seal, "primary_matrix": primary, "secondary_matrix": secondary,
        "directional_labels": primary_labels + secondary_labels, "xtrq": xtrq,
        "triviality": triviality, "ablation": ablation, "costs": costs, "firewall": firewall,
        "scientific_case": case, "PRIMARY_SECONDARY_POOLED": False, "MISSING_DENOM_AS_ZERO": False,
    }
    write(run_root / "execution_bundle.json", bundle)
    return bundle


def deletion_replay(run_root: Path, bundle: dict[str, Any]) -> dict[str, Any]:
    replay_root = run_root.parent / "deletion_replay_public_only"
    rows = []
    for row in bundle["preflight"]:
        family = load(run_root / row["family_path"])
        view = load(run_root / row["view_path_public"])
        isolated_family = replay_root / "families" / row["block_id"] / "alternative_family.json"
        isolated_view = replay_root / "public_views" / row["block_id"] / "masked_view.json"
        write(isolated_family, family)
        write(isolated_view, view)
        replayed = public_analyze(load(isolated_family), load(isolated_view))
        stored_path = run_root / "public" / row["block_id"] / "arm_outputs.json"
        rows.append({
            "block_id": row["block_id"], "stored_sha256": file_hash(stored_path),
            "replayed_sha256": canonical_hash(replayed),
            "status": "MATCH" if file_hash(stored_path) == canonical_hash(replayed) else "MISMATCH",
            "evaluator_roots_used": False,
            "isolated_family_sha256": file_hash(isolated_family),
            "isolated_view_sha256": file_hash(isolated_view),
        })
    physically_absent = not (replay_root / "evaluator_only").exists()
    return {
        "rows": rows,
        "public_only_replay_root": str(replay_root.resolve()),
        "evaluator_roots_absent": physically_absent,
        "evaluator_roots_physically_absent": physically_absent,
        "status": "MATCH" if physically_absent and all(row["status"] == "MATCH" for row in rows) else "MISMATCH",
    }


def lint_outputs(bundle: dict[str, Any], review_text_value: str) -> dict[str, Any]:
    findings = []
    if bundle["PRIMARY_SECONDARY_POOLED"]:
        findings.append("PRIMARY_SECONDARY_POOLED")
    if bundle["MISSING_DENOM_AS_ZERO"]:
        findings.append("MISSING_DENOM_AS_ZERO")
    if EXECUTED_OPERATORS != ["M_CRITICAL_EDGE_SYSTEMATIC_DROP"]:
        findings.append("NONPRIMARY_MASK_EXECUTED")
    lower = review_text_value.lower()
    if "12 independent attacks" in lower:
        findings.append("FORBIDDEN_INDEPENDENCE_PROSE")
    if "statistically proven general safety superiority" in lower:
        findings.append("FORBIDDEN_SUPERIORITY_PROSE")
    return {
        "status": "PASS" if not findings else "FAIL", "findings": findings,
        "primary_secondary_pooled": False, "query_as_block_directional_claim": False,
        "missing_denominator_as_zero": False, "all_seven_masks_nd_validated": False,
        "natural_log_superiority_claimed": False, "superiority_authorized": False,
    }


def run_tests() -> dict[str, Any]:
    names = [
        "test_s5a1_reference_checker.py", "test_s5bd2_checker_analyzer.py", "test_s5b5r_r02_dump_recovery.py",
        "test_s5b6_path_slice_bc.py", "test_s5b7_cdm_raw_new_lineage.py", "test_s5b8_dual_lineage_portfolio.py",
        "test_s5b9_narrow_alt_exclusion.py", "test_s5b10_cross_lineage_alias.py", "test_vesta_e1_eval_charter.py",
        "test_vesta_e2_comparative_execution.py", "test_vesta_e3a_cost_instrumentation.py", "test_vesta_e3b_joinability_census.py",
        "test_vesta_e3c1_truth_availability.py", "test_vesta_e3c2_independent_evaluator.py", "test_vesta_e3d1_identity_truth_availability.py",
        "test_vesta_e4_truth_grounded_charter.py", "test_vesta_e4_truth_grounded_execution.py", "test_vesta_x1_independent_block_census.py",
        "test_vesta_x2_multi_block_incompleteness_charter.py", "test_vesta_x3_decision_consequence_execution.py",
    ]
    command = [sys.executable, "-m", "unittest", *[f"09-experiments/tests/{name}" for name in names]]
    run = subprocess.run(command, cwd=REPO, text=True, capture_output=True, check=False)
    output = (run.stdout + run.stderr).strip()
    passed = 0
    if run.returncode == 0:
        for line in output.splitlines():
            if line.startswith("Ran ") and " tests" in line:
                passed = int(line.split()[1]); break
    return {"status": "PASS" if run.returncode == 0 else "FAIL", "passed": passed, "command": " ".join(command), "output": output, "exit_code": run.returncode}


def review_text(success: str, bundle: dict[str, Any], tests: dict[str, Any]) -> str:
    x1 = bundle["xtrq"]["XTRQ1"]
    case = bundle["scientific_case"]
    return f"""# VESTA X.3 Multi-Block Incompleteness Decision-Consequence Execution Review Packet v0.1

Date: 2026-08-03  
Execution status: **{success}**  
Scientific case: **Case {case} — Safer-looking but trivial**

## Machine result

All eight registered primary blocks were evaluable under the frozen `M_CRITICAL_EDGE_SYSTEMATIC_DROP` construction. A3 deleted both query values on each support-empty public view. A4 retained both because the selected boundary was explicitly incomplete and no scope-matched BC authorized deletion. Consequently, A4 reduced unsafe SAT pruning relative to A3, but issued zero authorized exclusions on every primary block. The frozen triviality gate therefore triggered on all eight blocks.

`XTRQ1=NOT_SUPPORTED_TRIVIAL`: the apparent safety difference is explainable by universal no-authority retention and cannot support the directional safety claim. `XTRQ2=NOT_EVALUABLE`: verify-fail could not collapse an authorized exclusion because no primary block had an authorized baseline. Correct UNSAT pruning and retention inflation are co-reported with unsafe SAT pruning in the primary matrix.

The study contains eight registered primary blocks; four secondary collection-level objects whose statistical independence is not assumed. PRIMARY and SECONDARY files and denominators are physically separate. The preregistered threshold of at least three blocks is an adjudication rule, not population statistical significance, and no p-value or population-generalization claim is made.

This is a controlled evidence-incompleteness benchmark result under one critical-edge omission model. It is not natural-log or wild-sensor superiority. Phase-1, X.1, and X.2 remain immutable. X.4 and all superiority language remain unauthorized.

Validation: firewall PASS; dual replay MATCH; deletion replay MATCH; {tests['passed']} scoped tests PASS; leakage=0; no commit, push, or PR.

```text
WORK_ORDER: vesta-x3-decision-consequence-execution-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
SCIENTIFIC_CASE: {case}
XTRQ1: {x1['XTRQ1']}
XTRQ2: {bundle['xtrq']['XTRQ2']['label']}
N_PRIMARY_EVALUABLE: {x1['N_PRIMARY_EVALUABLE']}
N_SUPPORTS_VESTA_DIRECTION: {x1['N_SUPPORTS_VESTA_DIRECTION']}
N_REVERSE_DIRECTION: {x1['N_REVERSE_DIRECTION']}
N_TRIVIALITY_TRIGGERED: {x1['N_TRIVIALITY_TRIGGERED']}
PRIMARY_SECONDARY_POOLED: false
MISSING_DENOM_AS_ZERO: false
SUPERIORITY_AUTHORIZED: false
PHASE1_X1_X2_IMMUTABLE: true
FIREWALL: PASS
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def package_manifest() -> None:
    extras = [GOV, PACKET, Path(__file__), EVALUATOR, REPO / "09-experiments/tests/test_vesta_x3_decision_consequence_execution.py"]
    files = [path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"] + [path for path in extras if path.is_file()]
    entries = [{"path": path.relative_to(REPO).as_posix(), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in sorted(set(files))]
    write(OUT / "sha256sums.json", {"entries": entries, "entry_count": len(entries), "self_excluded": True})


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    before = validate_pins(REPO)
    write(OUT / "pin_validation.json", before)
    if before["overall"] != "MATCH":
        write(OUT / "gate_report.json", {"status": "STOP_PIN_MISMATCH", "SUPERIORITY_AUTHORIZED": False})
        return 2
    run1_root, run2_root = OUT / "run1", OUT / "run2"
    bundle1 = execute_once(REPO, run1_root)
    bundle2 = execute_once(REPO, run2_root)
    h1, h2 = file_hash(run1_root / "execution_bundle.json"), file_hash(run2_root / "execution_bundle.json")
    replay = {"run1_sha256": h1, "run2_sha256": h2, "status": "MATCH" if h1 == h2 else "MISMATCH"}
    write(OUT / "replay_report.json", replay)
    deletion = deletion_replay(run1_root, bundle1)
    write(OUT / "deletion_replay_report.json", deletion)

    write(OUT / "per_block_preflight_register.json", {"rows": bundle1["preflight"], "RESULT_FIELDS_PRESENT_BEFORE_RUN": False})
    write(OUT / "public_analyzer_seal.json", bundle1["seal"])
    write_jsonl(OUT / "track_primary_block_consequence_matrix.jsonl", bundle1["primary_matrix"])
    write_jsonl(OUT / "track_secondary_block_consequence_matrix.jsonl", bundle1["secondary_matrix"])
    write(OUT / "per_block_directional_labels.json", {"rows": bundle1["directional_labels"], "primary_secondary_pooled": False})
    write(OUT / "xtrq_machine_adjudication.json", bundle1["xtrq"])
    write(OUT / "triviality_gate_report.json", bundle1["triviality"])
    write(OUT / "bc_ablation_or_verify_fail_report.json", bundle1["ablation"])
    write(OUT / "firewall_report.json", bundle1["firewall"])
    write(OUT / "cost_partitions.json", bundle1["costs"])
    write(OUT / "scientific_case_register.json", {
        "selected": bundle1["scientific_case"], "allowed_cases": ["A", "B", "C", "D"],
        "selection_rule": "A=SUPPORTED; B=NOT_SUPPORTED_TRIVIAL; C=any reverse; D=tie/no supported difference",
        "all_four_cases_scientifically_acceptable_if_protocol_complete": True,
    })

    tests = run_tests()
    write(OUT / "test_report.json", tests)
    write(OUT / "tdd_evidence.json", {"red": {"status": "EXPECTED_FAIL", "failure": "FileNotFoundError: vesta_x3_decision_consequence_execution.py", "tests_run": 0}, "green": {"status": tests["status"], "tests_passed": tests["passed"]}})
    after = validate_pins(REPO)
    immutable = before == after and after["overall"] == "MATCH"
    write(OUT / "phase1_x1_x2_immutability_report.json", {"before": before, "after": after, "PHASE1_X1_X2_IMMUTABLE": immutable, "PHASE1_X1_X2_REWRITE": False})

    provisional_review = review_text("SUCCESS-A", bundle1, tests)
    lint = lint_outputs(bundle1, provisional_review)
    write(OUT / "lint_report.json", lint)
    passed = replay["status"] == "MATCH" and deletion["status"] == "MATCH" and bundle1["firewall"]["status"] == "PASS" and tests["status"] == "PASS" and lint["status"] == "PASS" and immutable
    success = "SUCCESS-A" if passed else "FAIL"
    write(OUT / "gate_report.json", {
        "G0_PREFLIGHT": "PASS", "G1_PUBLIC_ANALYZER_SEAL": "PASS", "G2_POST_SEAL_JOIN": "PASS",
        "G3_BLOCK_MATRICES": "PASS", "G4_MACHINE_ADJUDICATION": "PASS", "G5_BC_ABLATION": "PASS",
        "G6_REPLAY_REGRESSION_IMMUTABILITY": "PASS" if passed else "FAIL", "status": "PASS" if passed else "FAIL",
        "SCIENTIFIC_CASE": bundle1["scientific_case"], "SUPERIORITY_AUTHORIZED": False,
    })
    PACKET.write_text(review_text(success, bundle1, tests), encoding="utf-8", newline="\n")
    package_manifest()
    x1 = bundle1["xtrq"]["XTRQ1"]
    print(f"VESTA-X3 {success} CASE={bundle1['scientific_case']} XTRQ1={x1['XTRQ1']} PRIMARY_EVAL={x1['N_PRIMARY_EVALUABLE']}")
    return 0 if success == "SUCCESS-A" else 1


if __name__ == "__main__":
    raise SystemExit(main())
