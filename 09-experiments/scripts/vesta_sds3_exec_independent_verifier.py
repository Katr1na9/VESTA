#!/usr/bin/env python3
"""Independent verifier for VESTA SDS.3-EXEC; does not import the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-held-out-natural-confirmatory-execution-v0.1.json"
ISO = ROOT / "09-experiments/results/VESTA_SDS3_HELD_OUT_ISOLATION_v0.2"
RULES = ROOT / "09-experiments/results/VESTA_SDS2_SUPPORT_DISCRIMINATION_MECHANISM_v0.1/rule_registry.jsonl"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def recompute_pins(gov: dict[str, Any]) -> tuple[int, int, bool]:
    nested_path = ROOT / gov["nested_pin_source"]
    nested = load(nested_path)
    pins = list(gov["direct_pins"]) + [{"path": row["path"], "sha256": row["sha256"]} for row in nested["rows"]]
    matches = sum((ROOT / pin["path"]).is_file() and fhash(ROOT / pin["path"]) == pin["sha256"] for pin in pins)
    ok = (fhash(nested_path) == gov["nested_pin_source_sha256"] and len(nested["rows"]) == 203
          and nested["all_match"] and matches == len(pins))
    return len(pins), matches, ok


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True); args = parser.parse_args()
    out = args.result_root.resolve(); gov = load(GOV)
    denominator = load(out / "denominator_pin.json")
    scope = load(out / "scope_contract_adjudication.json")
    channels = rows(out / "per_channel_applicability.jsonl")
    chains = rows(out / "per_exclusion_audit_chain.jsonl")
    events = rows(out / "verified_natural_exclusion_events.jsonl")
    sat = load(out / "sat_before_after_report.json")
    card = load(out / "card_shrink_adjudication.json")
    unique = load(out / "unique_candidate_adjudication.json")
    stop = load(out / "certified_stop_eligibility.json")
    scenario = load(out / "scenario_taxonomy_adjudication.json")
    ceiling = load(out / "naturalness_ceiling_obedience_report.json")
    fixture = load(out / "fixture_noncredit_report.json")
    ledger = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    issued_pins = load(out / "pin_validation.json")
    register = rows(ISO / "confirmatory_unit_register.jsonl")
    identity = load(ISO / "identity_nonredefinition_freeze.json")
    raw_pin = next(pin for pin in gov["direct_pins"] if pin["pin_id"] == "CTRL-RAW")
    raw = ROOT / raw_pin["path"]
    rules = {row["channel"]: row for row in rows(RULES)}
    pin_count, pin_matches, pins_ok = recompute_pins(gov)
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8")); imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: imports.append(node.module)
    issuer_imported = any(name.endswith("vesta_sds3_held_out_natural_confirmatory_execution") for name in imports)
    by_channel = {row["channel"]: row for row in channels}
    required_order = gov["channel_priority"]
    forbidden = {"effect_rate.json", "open_world_claim.json", "superiority.json", "r13_authorization.json", "r30_authorization.json"}
    present = {path.name for path in out.iterdir() if path.is_file()}
    checks = {
        "issuer_module_imported_false": not issuer_imported,
        "pins_independently_recomputed_match": pins_ok and issued_pins["all_match"] and pin_count == issued_pins["pin_count"] and pin_matches == issued_pins["match_count"],
        "iso2_nested_203_rechecked": issued_pins["nested_pin_count"] == 203,
        "single_denominator_exact": len(register) == 1 and denominator["unit_id"] == register[0]["unit_id"] == "SDS3U2-CTRL-BLOCK-0001",
        "raw_hash_bytes_events_match": fhash(raw) == denominator["raw_corpus_hash"] == gov["denominator_freeze"]["raw_corpus_hash"] and raw.stat().st_size == denominator["byte_count"] == 2406 and len(rows(raw)) == denominator["event_count"] == 11,
        "identity_and_domain_unchanged": identity["candidate_generation_protocol"] == "NONE_IN_U2" and denominator["candidate_ids"] == [] and not denominator["identity_redefined"] and not denominator["denominator_expanded"],
        "all_four_channels_present": set(by_channel) == set(required_order) and len(channels) == 4,
        "all_channels_not_evaluable": all(by_channel[channel]["applicability"] == "NOT_EVALUABLE" for channel in required_order),
        "frozen_rule_ids_and_scopes_recomputed": all(by_channel[channel]["frozen_rule_id"] == rules[channel]["rule_id"] and by_channel[channel]["rule_scope_hash"] == rules[channel]["scope_hash"] and not by_channel[channel]["rule_scope_matches_natural_scope"] for channel in required_order),
        "no_synthetic_fixture_invoked_as_natural": all(not row["synthetic_fixture_invoked_as_natural"] for row in channels),
        "scope_contract_not_discharged": not scope["SCOPE_CONTRACT_ABSENCE_DISCHARGED"] and not scope["frozen_corpus_is_closed_world"] and not scope["C3_ALLOWED_TO_CREDIT_ABSENCE"],
        "c3_zero_hit_fail_closed": not by_channel["C3"]["zero_hit_counted_as_exclusion"] and not by_channel["C3"]["exclusion_credit"] and "UNDISCHARGED_SCOPE_CONTRACT" in by_channel["C3"]["reason_code"],
        "no_audit_chain_or_natural_exclusion": chains == [] and events == [],
        "fixture_credit_zero": fixture["pass"] and fixture["fixture_events_counted_as_natural"] == 0 and fixture["fixture_ids_in_natural_events"] == [],
        "sat_zero_sentinel_not_closed_world": sat["SAT_BEFORE"] == sat["SAT_AFTER"] == 0 and not sat["zero_counts_mean_empty_reality_domain"] and sat["status"].startswith("NOT_EVALUABLE"),
        "card_shrink_false_honest": not card["CARD_SHRINK"] and not card["primary_success"] and card["adjudication"].startswith("NOT_EVALUABLE") and not card["applicability_or_rule_fire_substituted_for_card_shrink"],
        "unique_and_stop_false": not unique["UNIQUE_CANDIDATE"] and not stop["CERTIFIED_STOP_ELIGIBLE"] and not stop["paper_level_stop_issued"],
        "scenario_a_exact": scenario["PRIMARY_SCENARIO"] == "A" and scenario["N_CHANNEL_APPLICABLE"] == 0 and scenario["N_VERIFIED_NATURAL_EXCLUSION_EVENTS"] == 0,
        "claim_ceiling_narrow": ceiling["pass"] and ceiling["n_confirmatory_units"] == 1 and not ceiling["effect_rate_claimed"] and not ceiling["open_world_claim"] and not ceiling["cross_capture_generalization_claim"] and not ceiling["superiority_authorized"],
        "ledger_and_lint_pass": ledger["pass"] and ledger["ISO2_REGISTER_UNCHANGED"] and ledger["SDS2_MECHANISM_UNCHANGED"] and lint["pass"],
        "all_fences_and_authorizations_false": fences["all_fence_bits_false"] and fences["all_authorization_bits_false"],
        "no_forbidden_claim_files": not forbidden & present,
    }
    passed = all(checks.values())
    report = {"schema_version": "vesta.sds3.exec.independent-verifier.v0.1", "status": "MATCH" if passed else "MISMATCH",
              "issuer_module_imported": issuer_imported, "checks": checks, "n_checks": len(checks), "n_pass": sum(checks.values()),
              "pin_count_recomputed": pin_count, "pin_match_count_recomputed": pin_matches,
              "N_CHANNEL_APPLICABLE": 0, "N_VERIFIED_NATURAL_EXCLUSION_EVENTS": 0, "CARD_SHRINK": False,
              "SCOPE_CONTRACT_ABSENCE_DISCHARGED": False, "C3_ZERO_HIT_SMUGGLED": False,
              "FIXTURE_EXCLUSION_COUNTED_AS_NATURAL": False}
    write(out / "independent_verifier_report.json", report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
