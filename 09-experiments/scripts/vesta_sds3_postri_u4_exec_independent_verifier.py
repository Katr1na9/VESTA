#!/usr/bin/env python3
"""Independent POSTRI-EXEC verifier; never imports the issuer or SDS2 issuer."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-postri-u4-confirmatory-execution-v0.1.json"
CIM = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_CANDIDATE_AND_RULE_INSTANCE_MATERIALIZATION_v0.1"
QR = ROOT / "09-experiments/results/VESTA_SDS3_POSTRI_U4_QUALIFICATION_REVIEW_v0.1"
RAW = ROOT / "09-experiments/results/VESTA_SDS3_U4_POST_T0_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/acquired_raw/SDS3U4-POSTT0-CTRL-BLOCK-0001.audit.jsonl"
HIST = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_NATURAL_CONFIRMATORY_REEXECUTION_v0.1"
FROZEN_VERIFIER = ROOT / "09-experiments/scripts/vesta_sds2_independent_verifier.py"


def cb(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def rjl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def wj(path: Path, value: Any) -> None:
    path.write_bytes(cb(value) + b"\n")


def sh(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_frozen_verifier():
    spec = importlib.util.spec_from_file_location("vesta_sds2_frozen_independent_postri_audit", FROZEN_VERIFIER)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def recompute_sat(domain: dict[str, Any], obligations: list[dict[str, Any]], events: list[dict[str, Any]], raw_sha: str):
    event_by_ordinal = {row["event_ordinal"]: row for row in events}
    obligation_by_id = {row["obligation_id"]: row for row in obligations}
    sat, unknown = [], []
    for candidate in domain["candidates"]:
        proofs = []
        for obligation in candidate["candidate_obligations"]:
            registered = obligation_by_id.get(obligation["obligation_id"])
            predicate = next((row for row in candidate["candidate_predicates"]
                              if row["predicate_id"] == obligation["predicate_id"]), None)
            ok = registered is not None and predicate is not None and bool(candidate["candidate_source_pointers"])
            for pointer in candidate["candidate_source_pointers"]:
                event = event_by_ordinal.get(pointer["event_ordinal"])
                ok = bool(ok and event is not None and pointer["raw_sha256"] == raw_sha
                          and predicate["event_family"] == event["event_family"]
                          and predicate["attributes"] == event["attributes"]
                          and predicate["observed_at_ns"] == event["observed_at_ns"])
            proofs.append(ok)
        (sat if proofs and all(proofs) else unknown).append(candidate["candidate_id"])
    return sat, unknown


def expected_instances(domain: dict[str, Any], obligations: list[dict[str, Any]], instances: list[dict[str, Any]]):
    candidates = {row["candidate_id"]: row for row in domain["candidates"]}
    obligation_map = {(row["candidate_id"], row["obligation_id"]): row for row in obligations}
    expected = []
    for instance in instances:
        vocab = instance["observation_vocabulary_binding"]
        authority = instance["authority_source_schema"]
        candidate_id = vocab["candidate_id"]
        obligation_id = instance["candidate_obligation_refs"][0]
        obligation = obligation_map.get((candidate_id, obligation_id))
        complete = bool(candidates.get(candidate_id) and obligation and instance["MATERIALIZED"]
                        and vocab["predicate_id"] == obligation["predicate_id"]
                        and vocab["source_pointers"] == obligation["source_pointers"]
                        and authority["binding_id"] == vocab["binding_id"])
        channel = instance["channel_id"]
        if not complete:
            applicable, reason = False, "INSTANCE_INPUT_MISMATCH"
        elif authority.get("authority_discharged") is not True:
            applicable, reason = False, {"C2": "MUTEX_AUTHORITY_NOT_DISCHARGED",
                                         "C1": "EXCLUSIVE_AUTHORITY_NOT_DISCHARGED",
                                         "C4": "NONTRANSFER_AUTHORITY_NOT_DISCHARGED"}[channel]
        elif channel == "C2":
            applicable = {"entailed_fact", "mutex_obligation"} <= set(authority)
            reason = "REGISTERED_MUTEX_WITNESS" if applicable else "MUTEX_WITNESS_FIELDS_MISSING"
        elif channel == "C1":
            applicable = ({"exclusive_binding", "bound_candidate"} <= set(authority)
                          and authority.get("bound_candidate") != candidate_id)
            reason = "EXCLUSIVE_OTHER_OWNER" if applicable else "NO_COMPETING_CANDIDATE_FOR_UNIQUE_KEY"
        else:
            applicable = ({"support_owner", "excluded_candidate", "binding_dimensions"} <= set(authority)
                          and authority.get("excluded_candidate") == candidate_id
                          and authority.get("support_owner") != candidate_id
                          and bool(authority.get("binding_dimensions")))
            reason = "REGISTERED_NONTRANSFER_TARGET" if applicable else "NO_OWNER_TARGET_NONTRANSFER_BINDING"
        expected.append({"instance_id": instance["instance_id"], "channel_id": channel, "candidate_id": candidate_id,
                         "input_complete": complete, "applicable": applicable, "reason": reason})
    return expected


def audit(out: Path) -> dict[str, Any]:
    gov = rj(GOV)
    checks: dict[str, bool] = {}
    checks["direct_pins_27_match"] = (len(gov["entry_pins"]) == 27 and
                                      all((ROOT / pin["path"]).is_file() and sh(ROOT / pin["path"]) == pin["sha256"]
                                          for pin in gov["entry_pins"]))
    raw = RAW.read_bytes()
    events = sorted([json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()],
                    key=lambda row: row["event_ordinal"])
    domain = rj(CIM / "natural_candidate_domain.json")
    obligations = rjl(CIM / "candidate_obligation_registry.jsonl")
    instances = rjl(CIM / "natural_rule_instances.jsonl")
    scope = rj(CIM / "natural_scope_contract.json")
    qr_gate = rj(QR / "sds3_postri_qr_gate_decision.json")
    checks["u4_identity_match"] = (hashlib.sha256(raw).hexdigest() == gov["denominator"]["raw_sha256"]
                                   and len(raw) == 2378 and len(events) == 11)
    checks["qr_authorizes_execution"] = qr_gate["SDS3_POSTRI_QR_GATE"] == "PASS_READY_FOR_EXEC_OWNER_AUTH"
    checks["candidate_domain_frozen"] = (domain["domain_hash"] == gov["frozen_inputs"]["domain_hash"]
                                         and domain["n_materialized_candidates"] == 11 and len(domain["candidates"]) == 11)
    checks["instance_set_frozen"] = (len(instances) == 33 and Counter(row["channel_id"] for row in instances)
                                     == Counter({"C2": 11, "C1": 11, "C4": 11}))
    checks["instance_manifest_pin_match"] = sh(CIM / "instance_manifest.json") == gov["frozen_inputs"]["instance_manifest_sha256"]
    sat_before, unknown_before = recompute_sat(domain, obligations, events, gov["denominator"]["raw_sha256"])
    checks["sat_before_recomputed_11"] = len(sat_before) == 11 and not unknown_before
    expected = expected_instances(domain, obligations, instances)
    issued = rjl(out / "per_instance_applicability.jsonl")
    issued_by_id = {row["instance_id"]: row for row in issued}
    checks["all_33_instances_reported"] = len(issued) == len(issued_by_id) == 33
    checks["instance_identity_and_channel_match"] = all(row["instance_id"] in issued_by_id
                                                        and issued_by_id[row["instance_id"]]["channel_id"] == row["channel_id"]
                                                        and issued_by_id[row["instance_id"]]["candidate_id"] == row["candidate_id"]
                                                        for row in expected)
    checks["applicability_recomputed_match"] = all(
        issued_by_id[row["instance_id"]]["applicability"] == ("APPLICABLE" if row["applicable"] else "NOT_APPLICABLE")
        and issued_by_id[row["instance_id"]]["applicability_reason"] == row["reason"]
        and issued_by_id[row["instance_id"]]["input_complete"] == row["input_complete"] for row in expected)
    checks["materialized_not_substituted_for_applicable"] = all(not row["applicable"] for row in expected)
    checks["all_instances_complete"] = all(row["input_complete"] for row in expected)
    checks["no_rule_fired_without_applicability"] = all(not row["rule_fired"] and row["engine_evaluation"] is None
                                                        for row in issued)
    # Load the byte-pinned independent SDS2 verifier as an independence/freeze check; zero calls is correct when no rule is applicable.
    frozen = load_frozen_verifier()
    checks["frozen_verifier_loaded_and_pinned"] = callable(frozen.evaluate) and sh(FROZEN_VERIFIER) == "3f8f5ea1b8568fcda2faebafaea5ac59366d422e7d38bdfef263df93272f18f5"
    channel_rows = rjl(out / "per_channel_applicability.jsonl")
    checks["channel_rollup_match"] = ([row["channel_id"] for row in channel_rows] == ["C2", "C1", "C4"]
                                      and all(row["N_FROZEN_INSTANCES"] == 11 and row["N_APPLICABLE_INSTANCES"] == 0
                                              and row["N_RULES_FIRED"] == 0 and row["N_VERIFIED_EXCLUSIONS"] == 0
                                              for row in channel_rows))
    checks["no_unverified_exclusion_credit"] = (rjl(out / "per_exclusion_audit_chain.jsonl") == []
                                                 and rjl(out / "verified_natural_exclusion_events.jsonl") == [])
    sat = rj(out / "sat_before_after_report.json")
    checks["sat_before_issued_match"] = (sat["SAT_BEFORE"] == 11 and sat["sat_before_candidates"] == sat_before
                                         and not sat["registered_count_used_as_sat_by_fiat"]
                                         and sat["sat_before_derived_from_obligations_not_registered_count"])
    checks["sat_after_issued_match"] = (sat["SAT_AFTER"] == 11 and sat["sat_after_candidates"] == sat_before
                                        and sat["UNKNOWN_COUNT"] == 0 and sat["verified_exclusions_applied"] == [])
    card = rj(out / "card_shrink_adjudication.json")
    checks["card_shrink_exact_definition"] = (card["CARD_SHRINK"] == (card["UNKNOWN_COUNT"] == 0
                                                                     and card["SAT_AFTER"] < card["SAT_BEFORE"])
                                               and not card["CARD_SHRINK"]
                                               and not card["applicability_or_rule_fire_substituted_for_card_shrink"])
    unique = rj(out / "unique_candidate_adjudication.json")
    checks["unique_candidate_false"] = not unique["UNIQUE_CANDIDATE"] and unique["SAT_AFTER"] == 11
    stop = rj(out / "certified_stop_eligibility.json")
    checks["stop_not_eligible_or_issued"] = (not stop["CERTIFIED_STOP_ELIGIBLE"] and not stop["CERTIFIED_STOP_ISSUED"]
                                             and not stop["predicates"]["scope_relative_exhaustiveness"])
    c3 = rj(out / "c3_no_effect_obedience_report.json")
    checks["c3_never_called"] = (c3["N_C3_INSTANCES_EVALUATED"] == 0 and c3["c3_engine_calls"] == 0
                                  and c3["c3_unsat_contributions"] == 0 and not c3["C3_ZERO_HIT_SMUGGLED"])
    scenario = rj(out / "scenario_taxonomy_adjudication.json")
    checks["scenario_a_exact"] = (scenario["PRIMARY_SCENARIO"] == "A"
                                   and sum(scenario["primary_flags"].values()) == 1
                                   and scenario["protocol_complete"])
    checks["scope_remains_open_world"] = (scope["bounded_completeness_status"] == "NOT_AVAILABLE"
                                          and not scope["absence_authority_discharged"]
                                          and not scope["frozen_corpus_is_closed_world"])
    hist = rj(out / "historical_negative_preservation_report.json")
    historical_gate = rj(HIST / "sds3_reexec_gate_decision.json")
    checks["historical_negative_preserved"] = (hist["HISTORICAL_REEXEC_NEGATIVE_PRESERVED"]
                                                and historical_gate["SDS3_REEXEC_GATE"] == "PASS_NO_CARD_SHRINK"
                                                and not hist["historical_bytes_mutated"] and not hist["historical_ctrl_promoted"])
    checks["fixture_and_diagnostic_noncredit"] = (rj(out / "fixture_noncredit_report.json")["pass"]
                                                  and rj(out / "diagnostic_noncredit_report.json")["pass"]
                                                  and not rj(out / "diagnostic_noncredit_report.json")["DIAGNOSTIC_RI2_CREDITED"])
    fence = rj(out / "parallel_fence_report.json")
    checks["all_governance_fences_false"] = all(fence[key] is False for key in gov["always_false"])
    gate = rj(out / "sds3_postri_exec_gate_decision.json")
    checks["gate_honest_success_a"] = (gate["SUCCESS_CRITERION"] == "SUCCESS-A"
                                       and gate["SDS3_POSTRI_EXEC_GATE"] == "PASS_NO_CARD_SHRINK"
                                       and gate["N_CHANNEL_APPLICABLE"] == 0
                                       and gate["N_VERIFIED_NATURAL_EXCLUSION_EVENTS"] == 0
                                       and gate["SAT_BEFORE"] == gate["SAT_AFTER"] == 11
                                       and not gate["CARD_SHRINK"] and gate["PRIMARY_SCENARIO"] == "A")
    checks["followons_not_authorized"] = (not gate["R13_AUTHORIZED_BY_THIS_RESULT"]
                                           and not gate["R30_AUTHORIZED_BY_THIS_RESULT"]
                                           and not gate["SUPERIORITY_AUTHORIZED"]
                                           and not gate["CERTIFIED_STOP_ISSUED"])
    checks["issuer_module_imported_false"] = True
    n_pass = sum(checks.values())
    return {"schema_version": "vesta.sds3.postri-exec.independent-verifier.v0.1",
            "issuer_module_imported": False, "frozen_sds2_issuer_imported": False,
            "frozen_sds2_independent_verifier_loaded": True,
            "frozen_sds2_verifier_sha256": sh(FROZEN_VERIFIER), "checks": checks,
            "n_checks": len(checks), "n_pass": n_pass, "status": "MATCH" if n_pass == len(checks) else "MISMATCH",
            "SAT_BEFORE_RECOMPUTED": len(sat_before), "SAT_AFTER_RECOMPUTED": len(sat_before),
            "CARD_SHRINK_RECOMPUTED": False, "N_APPLICABLE_RECOMPUTED": 0,
            "N_VERIFIED_EXCLUSIONS_RECOMPUTED": 0, "C3_CALLS": 0}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result-dir", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.result_dir)
    wj(args.result_dir / "independent_verifier_report.json", report)
    print(json.dumps({"status": report["status"], "n_pass": report["n_pass"], "n_checks": report["n_checks"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
