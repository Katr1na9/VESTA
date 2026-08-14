#!/usr/bin/env python3
"""Independent U5 ES-aware materialization verifier; never imports the issuer."""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "09-experiments/governance/gate2-vesta-sds3-u5-es-aware-materialization-v0.1.json"
RAW = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/acquired_raw/SDS3U5-ESAWARE-CTRL-BLOCK-0001.audit.jsonl"
ANNOTATIONS = ROOT / "09-experiments/results/VESTA_SDS3_U5_ES_AWARE_HELD_OUT_CONTROLLED_NATURALISTIC_CAPTURE_v0.1/es_field_annotation_seal_report.json"
ES4_GENERATOR = ROOT / "09-experiments/scripts/vesta_sds3_es4_es_aware_candidate_generator.py"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rows_with_bytes(path: Path) -> list[tuple[dict[str, Any], str]]:
    return [(json.loads(line), line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fhash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def put(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def load_frozen_es4():
    spec = importlib.util.spec_from_file_location("vesta_sds3_es4_independent_runtime", ES4_GENERATOR)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def independent_specs(gov: dict[str, Any]) -> list[dict[str, Any]]:
    raw_rows = {row["event_ordinal"]: (row, text) for row, text in rows_with_bytes(RAW)}
    seal = load(ANNOTATIONS)
    declared = {row["annotation_id"]: row for row in seal["predeclared_annotations"]}
    specs = []
    for binding in sorted(seal["observed_pointer_bindings"], key=lambda row: row["observed_event_ordinal"]):
        annotation_id = binding["annotation_id"]
        ordinal = binding["observed_event_ordinal"]
        event, raw_text = raw_rows[ordinal]
        annotation = dict(declared[annotation_id])
        if binding["binding_status"] != "BOUND_OBSERVED_EVENT_POINTER" or event["event_family"] != annotation["event_family"]:
            raise RuntimeError("INDEPENDENT_POINTER_JOIN_FAIL_CLOSED")
        specs.append({"fixture_id": f"U5-NATURAL-{ordinal:04d}-{annotation_id}",
                      "natural_spec_id": f"U5-NATURAL-{ordinal:04d}-{annotation_id}",
                      "source_unit_id": gov["subject_unit"], "annotation_id": annotation_id,
                      "sealed_public_event_bytes": raw_text, "event_ordinal": ordinal,
                      "source_class": "SEALED_PUBLIC_EVENT_BYTES", "annotation": annotation,
                      "requested_silent_defaults": False})
    return specs


def independent_result(gov: dict[str, Any]) -> dict[str, Any]:
    specs = independent_specs(gov)
    es4 = load_frozen_es4()
    result = es4.generate_from_specs(ROOT, specs)
    by_id = {row["fixture_id"]: row for row in specs}
    for record in result["incompleteness_records"]:
        source = by_id[record["fixture_id"]]
        record.update({"natural_spec_id": source["natural_spec_id"], "source_unit_id": source["source_unit_id"],
                       "annotation_id": source["annotation_id"],
                       "source_pointer": {"raw_sha256": gov["raw_sha256"], "event_ordinal": source["event_ordinal"],
                                          "event_bytes_sha256": hashlib.sha256(source["sealed_public_event_bytes"].encode("utf-8")).hexdigest()}})
    for candidate in result["generated_candidates"]:
        source = by_id[candidate["fixture_id"]]
        candidate.update({"natural_spec_id": source["natural_spec_id"], "source_unit_id": source["source_unit_id"],
                          "annotation_id": source["annotation_id"], "sealed_u5_raw_sha256": gov["raw_sha256"]})
    return result


def audit(out: Path) -> dict[str, Any]:
    gov = load(GOV)
    expected = independent_result(gov)
    candidates = rows(out / "generated_es_aware_candidates.jsonl")
    incomplete = rows(out / "incompleteness_records.jsonl")
    units = rows(out / "explanation_units.jsonl")
    relations = rows(out / "inter_unit_relations.jsonl")
    sets = rows(out / "competition_sets.jsonl")
    ledger = load(out / "materialization_count_ledger.json")
    provenance = load(out / "field_provenance_recompute_report.json")
    silent = load(out / "silent_default_census.json")
    drops = load(out / "hidden_drop_census.json")
    index = load(out / "complete_unit_provenance_index.json")
    denominator = load(out / "denominator_pin_report.json")
    tools = load(out / "stack_and_tool_immutability_report.json")
    claim = load(out / "claim_ledger_immutability_report.json")
    fences = load(out / "parallel_fence_report.json")
    lint = load(out / "antipattern_lint_report.json")
    pins = load(out / "pin_validation.json")
    replay = load(out / "replay_report.json")
    tests = load(out / "test_report.json")

    pin_matches = []
    for pin in gov["entry_pins"]:
        path = ROOT / pin["path"]
        pin_matches.append(path.is_file() and fhash(path) == pin["sha256"])
    implementation_matches = {key: fhash(ROOT / value["path"]) == value["sha256"]
                              for key, value in gov["implementation_pins"].items()}
    own_imports = imported_modules(Path(__file__))
    forbidden_imports = ("vesta_sds3_u5_es_aware_materialization", "finite_domain", "mindiff",
                         "vesta_sds2_support_discrimination_mechanism")
    forbidden_files = {"natural_competition_audit.json", "authority_witness.json", "sds_engine_output.json",
                       "sat_sets.json", "card_shrink.json", "u6_capture.json"}
    present = {path.name for path in out.rglob("*") if path.is_file()}
    expected_rows = {
        "candidates": expected["generated_candidates"], "incomplete": expected["incompleteness_records"],
        "units": expected["explanation_units"], "relations": expected["inter_unit_relations"],
        "sets": expected["competition_sets"],
    }
    complete_match = all(row["status"] == "MATCH" and row["expected_refs"] == row["observed_refs"]
                         for row in expected["field_provenance_rows"])
    checks = {
        "verifier_does_not_import_issuer_or_engines": not any(fragment in name for fragment in forbidden_imports for name in own_imports),
        "independent_pins_29_of_29": len(pin_matches) == 29 and all(pin_matches),
        "issuer_pin_report_29_of_29": pins["pin_count"] == 29 and pins["all_match"],
        "implementation_pins_match": all(implementation_matches.values()),
        "raw_hash_match": fhash(RAW) == gov["raw_sha256"] and denominator["RAW_SHA256_MATCH"],
        "only_u5_input_specs": len(independent_specs(gov)) == 4 and all(row["source_unit_id"] == gov["subject_unit"] for row in independent_specs(gov)),
        "candidates_byte_semantics_match": candidates == expected_rows["candidates"],
        "incompleteness_match": incomplete == expected_rows["incomplete"],
        "units_match": units == expected_rows["units"],
        "relations_match": relations == expected_rows["relations"],
        "competition_sets_match": sets == expected_rows["sets"],
        "all_inputs_accounted": ledger["N_INPUTS_ACCOUNTED"] == ledger["N_INPUT_SPECS"] == 4 and ledger["all_inputs_accounted"],
        "counts_match_files": ledger["N_ES_AWARE_CANDIDATES"] == len(candidates)
        and ledger["N_COMPLETE_EXPLANATION_UNITS"] == len(units)
        and ledger["N_INCOMPLETE_FAIL_CLOSED"] == sum(row["status"] == "INCOMPLETE_FAIL_CLOSED" for row in incomplete)
        and ledger["N_INTER_UNIT_RELATIONS"] == len(relations) and ledger["N_COMPETITION_SETS"] == len(sets),
        "silent_defaults_zero": silent["pass"] and ledger["SILENT_DEFAULTS"] == 0,
        "hidden_drops_zero": drops["pass"] and ledger["HIDDEN_CANDIDATE_DROPS"] == 0
        and ledger["HIDDEN_RELATION_DROPS"] == 0 and ledger["HIDDEN_SET_DROPS"] == 0,
        "field_provenance_recomputed": provenance["FIELD_PROVENANCE_RECOMPUTE_MATCH"] == complete_match,
        "zero_complete_vacuity_explicit": bool(units) or (provenance["interpretation"] == "VACUOUS_TRUE_ZERO_COMPLETE_UNITS" and index["N_COMPLETE_UNITS"] == 0),
        "stack_and_tools_unchanged": tools["pass"] and tools["STACK_UNCHANGED"] and not tools["GENERATOR_OR_VERIFIER_RETUNED"],
        "claim_ceiling_preserved": claim["pass"] and claim["NATURAL_COMPETITION_AUDIT"] == "NOT_PERFORMED"
        and claim["SDS_SAT_CARD_SHRINK"] == "NOT_RUN",
        "all_fence_bits_false": fences["all_fence_bits_false"],
        "all_authorization_bits_false": fences["all_authorization_bits_false"],
        "antipattern_lint_pass": lint["pass"],
        "dual_replay_match": replay["status"] == "MATCH" and replay["byte_exact"],
        "tests_green": tests["pass"],
        "no_forbidden_downstream_files": not forbidden_files & present,
    }
    return {"schema_version": "vesta.sds3.u5-es-mat.independent-verifier.v0.1",
            "status": "MATCH" if all(checks.values()) else "MISMATCH", "checks": checks,
            "n_checks": len(checks), "n_pass": sum(checks.values()), "issuer_module_imported": False,
            "frozen_es4_used": True, "frozen_es2_used_via_es4": True,
            "implementation_pin_checks": implementation_matches,
            "recomputed_counts": {"candidates": len(candidates), "complete_units": len(units),
                                  "incomplete": len(incomplete), "relations": len(relations), "sets": len(sets)}}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args(); report = audit(args.result_root.resolve())
    put(args.result_root / "independent_verifier_report.json", report)
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
