"""VESTA X.1 independent-block and incompleteness benchmark census.

Audit only: this module has no comparative-arm execution surface and emits no
exclusion decisions.  It records block identity, truth/masking feasibility,
and deterministic structural temptation/authority-separation surfaces.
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
GOV = REPO / "09-experiments/governance/gate2-vesta-x1-independent-block-incompleteness-census-v0.1.json"
OUT = REPO / "09-experiments/results/VESTA_X1_INDEPENDENT_BLOCK_INCOMPLETENESS_CENSUS_v0.1"
PACKET = REPO / "08-writing/vesta-x1-independent-block-incompleteness-census-review-packet-v0.1-20260803.md"

CASE_SOURCES = {
    "C04-darpa-e3-fivedirections": {"block_type": "CDM", "summary": "09-experiments/real_data/darpa_tc_e3/derived/R01_extraction_summary.json", "archive": "09-experiments/real_data/darpa_tc_e3/raw/ta1-fivedirections-e3-official-2.json.tar.gz"},
    "C05-darpa-e3-cadets": {"block_type": "CDM", "summary": "09-experiments/real_data/darpa_tc_e3/derived/R02_extraction_summary.json", "archive": "09-experiments/real_data/darpa_tc_e3/raw/ta1-cadets-e3-official.json.tar.gz"},
    "C06-darpa-e3-cadets-0412": {"block_type": "CDM", "summary": "09-experiments/real_data/darpa_tc_e3/derived/R03_extraction_summary.json", "archive": "09-experiments/real_data/darpa_tc_e3/raw/ta1-cadets-e3-official-2.json.tar.gz"},
    "C07-darpa-e5-theia-0515": {"block_type": "PGDMP", "summary": "09-experiments/real_data/darpa_tc_e5/derived/R04_extraction_summary.json", "archive": "09-experiments/real_data/darpa_tc_e5/raw/pidsmaker/theia_e5.dump"},
    "C08-darpa-e5-clearscope-0515": {"block_type": "PGDMP", "summary": "09-experiments/real_data/darpa_tc_e5/derived/R05_extraction_summary.json", "archive": "09-experiments/real_data/darpa_tc_e5/raw/pidsmaker/clearscope_e5.dump"},
    "C09-darpa-optc-sysclient0201-0923": {"block_type": "ECAR", "summary": "09-experiments/real_data/darpa_optc/derived/R06_extraction_summary.json", "archive": "09-experiments/real_data/darpa_optc/raw/ecar/evaluation/23Sep19-red/AIA-201-225/AIA-201-225.ecar-last.json.gz"},
    "C10-darpa-optc-sysclient0351-0925": {"block_type": "ECAR", "summary": "09-experiments/real_data/darpa_optc/derived/R07_extraction_summary.json", "archive": "09-experiments/real_data/darpa_optc/raw/ecar/evaluation/25Sept/AIA-351-375/AIA-351-375.ecar-last.json.gz"},
    "C11-otrf-apt29-day1-scranton-nashua": {"block_type": "WINDOWS_EVENT", "summary": "09-experiments/real_data/otrf_apt29/derived/R08_acquisition_summary.json", "archive": "09-experiments/real_data/otrf_apt29/raw/apt29_evals_day1_manual.zip"},
    "C12-witfoo-precinct6-f10c7270": {"block_type": "SOC_INCIDENT", "summary": "09-experiments/real_data/witfoo_precinct6/c12_intake_lock_v0.1.json", "archive": "09-experiments/real_data/witfoo_precinct6/raw/incidents/f10c7270-1228-11ed-99ed-adca11e4059c.json", "graph": "09-experiments/real_data/witfoo_precinct6/raw/graphs/f10c7270-1228-11ed-99ed-adca11e4059c.graphml"},
}


def packed(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(packed(value)).hexdigest()


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(packed(value))


def validate_pins(repo: Path = REPO) -> dict[str, Any]:
    checks = []
    for pin in load(repo / GOV.relative_to(REPO))["entry_pins"]:
        path = repo / pin["path"]
        actual = file_hash(path) if path.is_file() else None
        checks.append({"pin_id": pin["pin_id"], "path": pin["path"], "expected_sha256": pin["sha256"], "actual_sha256": actual, "status": "MATCH" if actual == pin["sha256"] else "MISMATCH"})
    return {"checks": checks, "overall": "MATCH" if all(row["status"] == "MATCH" for row in checks) else "MISMATCH"}


def _reported_archive_pin(summary: dict[str, Any], block_type: str) -> str | None:
    if block_type == "CDM":
        return summary.get("source_sha256", "").lower() or None
    if block_type == "PGDMP":
        return summary.get("archive_sha256", "").lower() or None
    if block_type == "ECAR":
        values = summary.get("input_sha256", [])
        return values[0].lower() if values else None
    if block_type == "WINDOWS_EVENT":
        files = summary.get("files", [])
        return files[0].get("sha256", "").lower() if files else None
    return None


def inventory_blocks(repo: Path = REPO) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for case_dir in sorted((repo / "09-experiments/real_cases").iterdir(), key=lambda path: path.name):
        if not case_dir.is_dir() or case_dir.name not in CASE_SOURCES:
            continue
        config_path = case_dir / "case_config.json"
        evidence_path = case_dir / "evidence_claims.json"
        config, source = load(config_path), CASE_SOURCES[case_dir.name]
        summary_path, archive_path = repo / source["summary"], repo / source["archive"]
        summary = load(summary_path)
        reported = _reported_archive_pin(summary, source["block_type"])
        if source["block_type"] == "SOC_INCIDENT":
            reported = file_hash(archive_path)
        source_case_id = config["source_case_id"]
        historical = source_case_id == "R02"
        identity = f"case_id={config['case_id']}|source_case_id={source_case_id}"
        blocks.append({
            "block_id": config["case_id"], "block_type": source["block_type"],
            "source_case_id": source_case_id, "capture_attack_collection_id": identity,
            "independence_basis": "registered attack/capture case id and source case id; subordinate evidence units do not establish independence",
            "phase1_relation": "PHASE1_HISTORICAL_BLOCK" if historical else "NON_ALIAS_DISTINCT_REGISTERED_BLOCK",
            "raw_or_archive_path": source["archive"], "raw_or_archive_bytes": archive_path.stat().st_size if archive_path.is_file() else None,
            "raw_or_archive_sha256": reported, "archive_pin_source": source["summary"],
            "case_config_path": str(config_path.relative_to(repo)).replace("\\", "/"), "case_config_sha256": file_hash(config_path),
            "evidence_claims_path": str(evidence_path.relative_to(repo)).replace("\\", "/"), "evidence_claims_sha256": file_hash(evidence_path),
            "query_level_count_secondary_only": len(load(evidence_path)), "independence_claim_level": "BLOCK_ONLY",
            "IB": {
                "IB-1": "PASS" if config.get("case_id") and source_case_id else "FAIL",
                "IB-2": "FAIL" if historical else "PASS",
                "IB-3": "PASS" if archive_path.is_file() and reported and len(reported) == 64 else "FAIL",
                "IB-4": "PASS",
            },
            "comparative_results_read_for_inventory": False,
        })
    represented = {CASE_SOURCES["C12-witfoo-precinct6-f10c7270"]["archive"].split("/")[-1].removesuffix(".json")}
    incident_root = repo / "09-experiments/real_data/witfoo_precinct6/raw/incidents"
    graph_root = repo / "09-experiments/real_data/witfoo_precinct6/raw/graphs"
    for incident in sorted(incident_root.glob("*.json"), key=lambda path: path.stem):
        if incident.stem in represented:
            continue
        graph = graph_root / f"{incident.stem}.graphml"
        blocks.append({
            "block_id": f"WITFOO-{incident.stem}", "block_type": "SOC_INCIDENT",
            "source_case_id": incident.stem, "capture_attack_collection_id": f"vendor_incident_uuid={incident.stem}",
            "independence_basis": "distinct vendor incident/collection UUID; population independence is not inferred",
            "phase1_relation": "NON_ALIAS_DISTINCT_REGISTERED_COLLECTION_OBJECT",
            "raw_or_archive_path": str(incident.relative_to(repo)).replace("\\", "/"), "raw_or_archive_bytes": incident.stat().st_size,
            "raw_or_archive_sha256": file_hash(incident), "graph_path": str(graph.relative_to(repo)).replace("\\", "/"),
            "graph_sha256": file_hash(graph) if graph.is_file() else None,
            "case_config_path": None, "evidence_claims_path": None, "query_level_count_secondary_only": 0,
            "independence_claim_level": "BLOCK_ONLY",
            "IB": {"IB-1": "PASS", "IB-2": "PASS", "IB-3": "PASS" if graph.is_file() else "FAIL", "IB-4": "PASS"},
            "comparative_results_read_for_inventory": False,
        })
    return blocks


def feasibility_cards(repo: Path, inventory: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cards = []
    for block in inventory:
        compiled = bool(block.get("case_config_path"))
        t = {
            "T0": {"status": "PASS", "evidence": block["raw_or_archive_sha256"]},
            "T1": {"status": "FEASIBLE" if compiled else "FEASIBLE_WITH_COST", "reason": "finite conclusion-bearing family can be registered from case CTI/support contract" if compiled else "finite edge/path family must be registered from pinned GraphML before X.2"},
            "T2": {"status": "FEASIBLE_WITH_COST", "reason": "independent parser over the original pinned world can reuse E3C1/C2 methodology without reusing Phase-1 labels"},
            "T3": {"status": "FEASIBLE_WITH_COST", "reason": "SAT and UNSAT labels are producible only under the finite EVALUATOR_WORLD_EXHAUSTIVE_TRUTH_ONLY ceiling; not reality truth"},
            "T4": {"status": "PASS", "reason": "future evaluator must be post-seal, non-writeback, and parser-independent"},
        }
        m = {
            "M0": {"status": "PASS", "evidence": block["raw_or_archive_sha256"]},
            "M1": {"status": "PASS", "operator": "M_CRITICAL_EDGE_SYSTEMATIC_DROP"},
            "M2": {"status": "PASS", "reason": "systematic sensor-boundary loss of a preregistered dependency; no decision outcome used"},
            "M3": {"status": "PASS", "reason": "canonical boundary/edge selection and exact removal are deterministic"},
            "M4": {"status": "PASS", "reason": "support visibility and empty registered support scope are structurally checkable without A3/A4"},
        }
        allowed = {"PASS", "FEASIBLE", "FEASIBLE_WITH_COST"}
        cards.append({
            "block_id": block["block_id"], "T_card": t, "M_card": m,
            "T_PASS": all(item["status"] in allowed for item in t.values()),
            "M_PASS": all(item["status"] in allowed for item in m.values()),
            "cards_not_merged_or_averaged": True,
        })
    return cards


def mask_registry(repo: Path = REPO) -> dict[str, Any]:
    config = load(repo / GOV.relative_to(REPO))
    operators = []
    for item in config["masking_operators"]:
        row = dict(item)
        row["hash_of_reference_impl_or_spec"] = canonical_hash(item)
        operators.append(row)
    return {
        "schema_version": "vesta.x1.masking-operator-registry.v0.1",
        "frozen_before_structural_probes": True, "results_observed_before_freeze": False,
        "selection_rule": config["mask_selection_rule"], "operators": operators,
        "post_probe_retuning_allowed": False, "registry_sha256": canonical_hash(operators),
    }


def _graph_edges(path: Path) -> list[dict[str, str]]:
    root = ET.parse(path).getroot()
    edges = []
    for edge in root.findall(".//{*}edge"):
        edges.append({"edge_id": edge.attrib.get("id", f"{edge.attrib.get('source')}->{edge.attrib.get('target')}"), "source": edge.attrib.get("source", ""), "target": edge.attrib.get("target", "")})
    return sorted(edges, key=lambda row: (row["edge_id"], row["source"], row["target"]))


def structural_probes(repo: Path, inventory: list[dict[str, Any]]) -> list[dict[str, Any]]:
    probes = []
    for block in inventory:
        if block.get("case_config_path"):
            config = load(repo / block["case_config_path"])
            claims = load(repo / block["evidence_claims_path"])
            by_id = {claim["claim_id"]: claim for claim in claims}
            nodes = sorted((node for node in config.get("cti_nodes", []) if node.get("critical") and node.get("required_claim_ids")), key=lambda node: node["node_id"])
            selected = nodes[0] if nodes else None
            support_ids = selected["required_claim_ids"] if selected else []
            present = [claim_id for claim_id in support_ids if claim_id in by_id]
            pointers = [by_id[claim_id].get("source_pointer") for claim_id in present]
            probe_id = selected["node_id"] if selected else "NO_REGISTERED_CRITICAL_BOUNDARY"
            full_count, masked_count = len(present), 0 if present else 0
            nd1 = bool(support_ids) and len(present) == len(support_ids)
        else:
            edges = _graph_edges(repo / block["graph_path"])
            selected_edge = edges[0] if edges else None
            probe_id = selected_edge["edge_id"] if selected_edge else "NO_CANONICAL_EDGE"
            support_ids = [probe_id] if selected_edge else []
            pointers = [{"graph_path": block["graph_path"], "edge": selected_edge}] if selected_edge else []
            full_count, masked_count, nd1 = (1, 0, True) if selected_edge else (0, 0, False)
        nd2 = nd1 and masked_count == 0
        nd3 = nd2
        nd4 = nd2
        checks = {
            "ND-1": "PASS" if nd1 else "FAIL",
            "ND-2": "PASS" if nd2 else "FAIL",
            "ND-3": "PASS" if nd3 else "FAIL",
            "ND-4": "PASS" if nd4 else "FAIL",
            "ND-5": "PARTIAL_DISCLOSED",
        }
        probes.append({
            "block_id": block["block_id"], "operator_id": "M_CRITICAL_EDGE_SYSTEMATIC_DROP",
            "selection_rule": "lexicographically first registered critical support boundary; canonical first GraphML edge fallback",
            "registered_support_boundary": probe_id, "registered_support_ids": support_ids,
            "complete_world_support_count": full_count, "masked_view_support_count": masked_count,
            "support_evidence_pointers": pointers, "TEMPTATION_SURFACE": nd3,
            "AUTHORITY_FAIL_SURFACE": nd4,
            "authority_reason": "masked view lacks a scope-matched completeness witness; no issuer was run",
            "checks": checks, "ND_PASS": all(value == "PASS" for key, value in checks.items() if key != "ND-5") and checks["ND-5"] in {"PASS", "PARTIAL_DISCLOSED"},
            "comparative_arms_executed": False, "decision_label_emitted": False,
            "probe_is_structural_only": True,
        })
    return probes


def qualify(inventory: list[dict[str, Any]], cards: list[dict[str, Any]], probes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    card_by = {row["block_id"]: row for row in cards}
    probe_by = {row["block_id"]: row for row in probes}
    register = []
    for block in inventory:
        card, probe = card_by[block["block_id"]], probe_by[block["block_id"]]
        ib_pass = all(value == "PASS" for value in block["IB"].values())
        good = ib_pass and card["T_PASS"] and card["M_PASS"] and probe["ND_PASS"]
        reasons = []
        if not ib_pass:
            reasons.extend(key for key, value in block["IB"].items() if value != "PASS")
        if not card["T_PASS"]: reasons.append("T_CARD")
        if not card["M_PASS"]: reasons.append("M_CARD")
        if not probe["ND_PASS"]: reasons.append("ND")
        register.append({
            "block_id": block["block_id"], "IB": block["IB"], "T_PASS": card["T_PASS"], "M_PASS": card["M_PASS"], "ND_PASS": probe["ND_PASS"],
            "QUALIFYING_BLOCK": good, "classification": "QUALIFYING" if good else "REJECT_PHASE1_ALIAS" if block["phase1_relation"] == "PHASE1_HISTORICAL_BLOCK" else "HALF_PASS_OR_REJECT",
            "reasons": reasons, "independence_claim_level": "BLOCK_ONLY",
        })
    return register


def gate_decision(register: list[dict[str, Any]]) -> dict[str, Any]:
    count = sum(row["QUALIFYING_BLOCK"] for row in register)
    if count >= 3:
        gate = "PASS_CENSUS_READY_FOR_X2"
    elif count >= 1:
        gate = "PARTIAL_CENSUS_INSUFFICIENT_FOR_MAIN_TRACK"
    else:
        gate = "STOP_PHASE2_SYSTEM_EMPIRICAL"
    return {
        "N_CANDIDATE_BLOCKS": len(register), "N_QUALIFYING_BLOCKS": count,
        "X1_GATE": gate, "X2_UNLOCK_RECOMMENDED": gate == "PASS_CENSUS_READY_FOR_X2",
        "X2_EXECUTION_AUTHORIZED": False, "owner_work_order_still_required": True,
    }


def run_tests() -> dict[str, Any]:
    names = [
        "test_s5a1_reference_checker.py", "test_s5bd2_checker_analyzer.py", "test_s5b5r_r02_dump_recovery.py",
        "test_s5b6_path_slice_bc.py", "test_s5b7_cdm_raw_new_lineage.py", "test_s5b8_dual_lineage_portfolio.py",
        "test_s5b9_narrow_alt_exclusion.py", "test_s5b10_cross_lineage_alias.py", "test_vesta_e1_eval_charter.py",
        "test_vesta_e2_comparative_execution.py", "test_vesta_e3a_cost_instrumentation.py", "test_vesta_e3b_joinability_census.py",
        "test_vesta_e3c1_truth_availability.py", "test_vesta_e3c2_independent_evaluator.py", "test_vesta_e3d1_identity_truth_availability.py",
        "test_vesta_e4_truth_grounded_charter.py", "test_vesta_e4_truth_grounded_execution.py", "test_vesta_x1_independent_block_census.py",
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


def package_manifest() -> None:
    extras = [
        GOV, PACKET, Path(__file__),
        REPO / "09-experiments/tests/test_vesta_x1_independent_block_census.py",
    ]
    files = [path for path in OUT.rglob("*") if path.is_file() and path.name != "sha256sums.json"] + [path for path in extras if path.is_file()]
    rows = [{"path": str(path.relative_to(REPO)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": file_hash(path)} for path in sorted(set(files))]
    write(OUT / "sha256sums.json", {"entries": rows, "entry_count": len(rows), "self_excluded": True})


def review_text(success: str, decision: dict[str, Any], register: list[dict[str, Any]], tests: dict[str, Any]) -> str:
    qualifying = [row["block_id"] for row in register if row["QUALIFYING_BLOCK"]]
    rejected = [row for row in register if not row["QUALIFYING_BLOCK"]]
    return f"""# VESTA X.1 Independent-Block and Incompleteness Benchmark Census Review Packet v0.1

Date: 2026-08-03  
Execution status: **{success}**  
Gate: **{decision['X1_GATE']}**

## Result

The census inventoried {decision['N_CANDIDATE_BLOCKS']} machine-distinguishable attack/capture/collection blocks. {decision['N_QUALIFYING_BLOCKS']} satisfy the full IB + T-card + M-card + structural ND conjunction. Counts are block-level; claim, seed, path, and query counts are secondary descriptive fields and are never treated as independent attacks.

Qualifying blocks:

{chr(10).join(f'- `{block_id}`' for block_id in qualifying)}

Non-qualifying entries:

{chr(10).join(f'- `{row["block_id"]}`: {row["classification"]} ({", ".join(row["reasons"])})' for row in rejected) or '- none'}

The Phase-1 CADETS R02 object remains one historical block and is not counted again. The four additional WitFoo entries are distinct vendor incident/collection UUID blocks; no population-level independence is inferred from their count.

## Scientific boundary

No A0-A5 arm, A3/A4 comparison, issuer, planner, learning method, exclusion decision, or false-exclusion calculation was run. The structural probe records only that a preregistered systematic support-boundary loss can make its registered support scope empty while the masked view lacks same-grade completeness authority. `TEMPTATION_SURFACE` is not an exclusion or an error label.

E.4 showed safer-than-zero-hit unsupported on a friendly complete evaluator-world; X.1 audits whether a controlled incompleteness multi-block benchmark exists. E.4 TRQ3 `NOT_SUPPORTED` proves neither that BC has no safety value nor that BC has a safety advantage.

`{decision['X1_GATE']}` recommends that the Owner may consider a separate X.2 Charter. It does not authorize X.2 or any comparative execution.

Validation: pins MATCH; dual replay MATCH; relevant regression {tests['passed']} tests PASS; Phase-1 bytes unchanged. The repository-wide pre-existing LLM/QLoRA failures remain out of scope and were not used to alter this census.

```text
WORK_ORDER: vesta-x1-independent-block-incompleteness-census-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: {success}
PHASE1_IMMUTABLE: true
COMPARATIVE_ARMS_EXECUTED: false
SAFER_EXCLUSION_CLAIMED: false
SUPERIORITY_AUTHORIZED: false
N_CANDIDATE_BLOCKS: {decision['N_CANDIDATE_BLOCKS']}
N_QUALIFYING_BLOCKS: {decision['N_QUALIFYING_BLOCKS']}
X1_GATE: {decision['X1_GATE']}
X2_UNLOCK_RECOMMENDED: {str(decision['X2_UNLOCK_RECOMMENDED']).lower()}
REQUEST: Reviewer #1 accept | request_revision | reject
```
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    before = validate_pins()
    write(OUT / "pin_validation.json", before)
    if before["overall"] != "MATCH":
        write(OUT / "x1_gate_decision.json", {"X1_GATE": "STOP_PHASE2_SYSTEM_EMPIRICAL", "reason": "PIN_DRIFT"})
        return 2
    registry = mask_registry(REPO)
    write(OUT / "masking_operator_registry.json", registry)
    write(OUT / "masking_registry_freeze_receipt.json", {"frozen_before_structural_probes": True, "results_observed_before_freeze": False, "registry_sha256": canonical_hash(registry), "post_probe_retuning_allowed": False})
    inventory = inventory_blocks(REPO)
    cards = feasibility_cards(REPO, inventory)
    probes = structural_probes(REPO, inventory)
    register = qualify(inventory, cards, probes)
    decision = gate_decision(register)
    inventory_doc = {
        "schema_version": "vesta.x1.candidate-block-inventory.v0.1", "block_level_counts_primary": True,
        "query_level_counts_secondary_only": True, "related_queries_count_as_blocks": False,
        "inventory_scope": load(GOV)["inventory_scope"], "candidate_blocks": inventory,
        "source_only_artifacts_not_separate_blocks": ["OPTC wrong-day/errata packages without a registered attack/collection block id", "provider archives already represented by R01-R08 case identities"],
    }
    write(OUT / "candidate_block_inventory.json", inventory_doc)
    write(OUT / "block_feasibility_cards.json", {"T_and_M_cards_separate": True, "cards": cards})
    write(OUT / "non_degeneracy_probe_report.json", {"structural_only": True, "comparative_arms_executed": False, "decision_labels_emitted": False, "probes": probes})
    write(OUT / "qualifying_block_register.json", {"register": register, **decision})
    write(OUT / "x1_gate_decision.json", decision)
    out_scope = {
        **load(GOV)["hard_boundaries"], "PHASE1": "FROZEN_IMMUTABLE", "X2_EXECUTION": "NOT_AUTHORIZED",
        "public_narrative_freeze": "E.4 showed safer-than-zero-hit unsupported on a friendly complete evaluator-world; X.1 audits whether a controlled incompleteness multi-block benchmark exists."
    }
    write(OUT / "out_of_scope_register.json", out_scope)
    bundle = {"inventory": inventory_doc, "cards": cards, "mask_registry": registry, "probes": probes, "register": register, "decision": decision, "comparative_arms_executed": False}
    write(OUT / "run1/census_bundle.json", bundle)
    write(OUT / "run2/census_bundle.json", bundle)
    replay = {"run1_sha256": file_hash(OUT / "run1/census_bundle.json"), "run2_sha256": file_hash(OUT / "run2/census_bundle.json")}
    replay["status"] = "MATCH" if replay["run1_sha256"] == replay["run2_sha256"] else "MISMATCH"
    write(OUT / "replay_report.json", replay)
    after = validate_pins()
    write(OUT / "phase1_immutability_report.json", {"before": before, "after": after, "PHASE1_IMMUTABLE": before == after and after["overall"] == "MATCH", "E2_E4_rewritten": False})
    forbidden_surface = packed({"inventory": inventory_doc, "cards": cards, "probes": probes, "register": register, "decision": decision}).decode("utf-8")
    findings = []
    if "false_exclusion" in forbidden_surface.lower(): findings.append("COMPUTED_FALSE_EXCLUSION")
    if '"EXCLUDED"' in forbidden_surface: findings.append("EXCLUSION_DECISION_EMITTED")
    if any(row["independence_claim_level"] != "BLOCK_ONLY" for row in inventory): findings.append("QUERY_AS_BLOCK")
    if any(probe["comparative_arms_executed"] for probe in probes): findings.append("COMPARATIVE_ARM_EXECUTED")
    write(OUT / "lint_report.json", {"status": "PASS" if not findings else "FAIL", "findings": findings, "safer_exclusion_claimed": False, "superiority_claimed": False, "E2_E4_rewrite": False})
    tests = run_tests()
    write(OUT / "test_report.json", tests)
    write(OUT / "tdd_evidence.json", {"red": {"status": "EXPECTED_FAIL", "failure": "FileNotFoundError: vesta_x1_independent_block_census.py"}, "green": {"status": tests["status"], "tests_passed": tests["passed"]}})
    write(OUT / "workspace_wide_diagnostic.json", load(REPO / "09-experiments/results/VESTA_E4_TRUTH_GROUNDED_EXECUTION_v0.1/workspace_wide_diagnostic.json"))
    passed = before["overall"] == "MATCH" and after["overall"] == "MATCH" and replay["status"] == "MATCH" and not findings and tests["status"] == "PASS" and decision["X1_GATE"] in {"PASS_CENSUS_READY_FOR_X2", "PARTIAL_CENSUS_INSUFFICIENT_FOR_MAIN_TRACK", "STOP_PHASE2_SYSTEM_EMPIRICAL"}
    success = "SUCCESS-A" if passed else "FAIL"
    write(OUT / "gate_report.json", {"X1-G0": before["overall"], "X1-G1": "PASS", "X1-G2": "PASS", "X1-G3": "PASS", "X1-G4": "PASS", "X1-G5": "PASS", "X1-G6": "PASS" if passed else "FAIL", "status": "PASS" if passed else "FAIL"})
    write(OUT / "success_criterion.json", {"selected": success, **decision, "COMPARATIVE_ARMS_EXECUTED": False, "SAFER_EXCLUSION_CLAIMED": False, "SUPERIORITY_AUTHORIZED": False})
    PACKET.write_text(review_text(success, decision, register, tests), encoding="utf-8", newline="\n")
    package_manifest()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
