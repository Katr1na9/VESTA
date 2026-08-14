from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_TO1_TRACK_O_CADETS_E3_NATURAL_RUNTIME_EXECUTABLE_"
    "QUALIFICATION_v0.1"
)
EXPECTED_PARTITIONS = ["graph_6", "graph_11", "graph_12", "graph_13"]
EXPECTED_RAW = {
    "09-experiments/external/CADETS_E3/ta1-cadets-e3-official.json.tar.gz":
        "e2a81cb467a3097ba09ebea60db47b2250bd2bb9413b562ed397a41fc871911e",
    "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-1.json.tar.gz":
        "fb5258950521fc0fec6f503480ee690cc779dffd19793cf87e1d62c461f9686e",
    "09-experiments/external/CADETS_E3/ta1-cadets-e3-official-2.json.tar.gz":
        "8d2f090d372cfb0d21bfb72dba6824884ce7870b5c8d24df34e9081b9b09c793",
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha_value(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: Any) -> None:
    path.write_bytes(canonical_bytes(value))


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, evidence: Any) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if condition else "FAIL",
                "evidence": evidence,
            }
        )

    run1 = load(out / "run1" / "run_manifest.json")
    run2 = load(out / "run2" / "run_manifest.json")
    parse1 = load(out / "run1" / "natural_records_parse_report.json")
    parse2 = load(out / "run2" / "natural_records_parse_report.json")
    output1 = load(out / "run1" / "reconstruction_output.json")
    output2 = load(out / "run2" / "reconstruction_output.json")
    gt = load(out / "gt_available_vs_consumed_report.json")
    parity = load(out / "op1_parity_obedience_report.json")
    fence = load(out / "nv2_non_interference_report.json")
    adapter = load(out / "track_o_cadets_e3_natural_adapter_executable_attestation.json")
    migration = load(out / "op1_track_o_implementation_status_migration.json")
    gate = load(out / "vesta_pids_to1_gate_decision.json")

    raw_matches = {}
    for rel, expected in EXPECTED_RAW.items():
        actual = sha_file(repo / rel)
        raw_matches[rel] = actual
        check(f"RAW::{rel}", actual == expected, actual)

    check("FULL-UNIT-1", parse1["member_graph_partitions"] == EXPECTED_PARTITIONS,
          parse1["member_graph_partitions"])
    check("FULL-UNIT-2", parse2["member_graph_partitions"] == EXPECTED_PARTITIONS,
          parse2["member_graph_partitions"])
    check("RAW-ARCHIVES-ALL", parse1["archive_count"] == parse2["archive_count"] == 3,
          [parse1["archive_count"], parse2["archive_count"]])
    check("RAW-MEMBERS-ALL", parse1["member_count"] == parse2["member_count"] == 10,
          [parse1["member_count"], parse2["member_count"]])
    check("NATURAL-PARSE-POSITIVE", parse1["natural_records_parsed"] > 0,
          parse1["natural_records_parsed"])
    check("PARSE-COUNT-MATCH", parse1["natural_records_parsed"] == parse2["natural_records_parsed"],
          [parse1["natural_records_parsed"], parse2["natural_records_parsed"]])
    check("PARTITIONS-NONEMPTY", all(parse1["eligible_event_count_by_partition"].get(p, 0) > 0
                                      for p in EXPECTED_PARTITIONS),
          parse1["eligible_event_count_by_partition"])

    semantic1 = {key: value for key, value in output1.items() if key != "semantic_output_sha256"}
    semantic2 = {key: value for key, value in output2.items() if key != "semantic_output_sha256"}
    recomputed1 = sha_value(semantic1)
    recomputed2 = sha_value(semantic2)
    check("SEMANTIC-SEAL-1", recomputed1 == output1["semantic_output_sha256"], recomputed1)
    check("SEMANTIC-SEAL-2", recomputed2 == output2["semantic_output_sha256"], recomputed2)
    check("DUAL-REPLAY", recomputed1 == recomputed2 == run1["semantic_output_sha256"]
          == run2["semantic_output_sha256"], [recomputed1, recomputed2])

    required_fields = {
        "selected_subgraph", "entry_claims", "impact_claims", "ordered_trace_steps",
        "track_o_status", "output_seal",
    }
    for partition in EXPECTED_PARTITIONS:
        row = output1["partition_outputs"].get(partition, {})
        body = {key: value for key, value in row.items() if key != "output_seal"}
        check(f"OUTPUT-FIELDS::{partition}", required_fields.issubset(row), sorted(row))
        check(f"OUTPUT-SEAL::{partition}", sha_value(body) == row.get("output_seal"),
              row.get("output_seal"))

    check("OP1-AVAILABLE", gt["n_items_available"] == 5, gt["n_items_available"])
    check("OP1-CONSUMED-ZERO", gt["n_items_consumed"] == 0, gt["n_items_consumed"])
    check("OP1-PARITY", parity["status"] == "PASS" and parity["visibility_contract_unchanged"],
          parity["status"])
    check("NV2-PAUSED", fence["nv2_status"] == "PAUSED", fence["nv2_status"])
    check("TRACK-N-ZERO", fence["track_n_comparison_invocations"] == 0,
          fence["track_n_comparison_invocations"])
    check("EVALUATOR-ZERO", fence["paired_evaluator_invocations"] == 0,
          fence["paired_evaluator_invocations"])
    check("NO-SYNTHETIC", parse1["source_class"] == "NATURAL_PINNED_BENCHMARK"
          and parse1["op3_synthetic_used_as_natural"] is False,
          parse1["source_class"])
    check("ADAPTER-MIGRATION", adapter["status"] == "NATURAL_EXECUTABLE"
          and adapter["nb1_bytes_rewritten"] is False, adapter["status"])
    check("OP1-MIGRATION", migration["new_track_o_implemented"] is True
          and migration["parity_exposures_rewritten"] is False, migration["status"])
    check("NO-UPLIFT", gate["N_VS_O_RUNTIME_AUTHORIZED_BY_THIS_RESULT"] is False
          and gate["SUPERIORITY_AUTHORIZED"] is False, "false/false")

    failed = [row for row in checks if row["status"] != "PASS"]
    return {
        "verifier": "INDEPENDENT_STATIC_AND_IDENTITY_REPLAY_NO_BUILDER_IMPORT",
        "checks": checks,
        "n_checks": len(checks),
        "n_fail": len(failed),
        "raw_archive_sha256_replay": raw_matches,
        "semantic_output_sha256": recomputed1,
        "status": "MATCH" if not failed else "MISMATCH",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = repo / RESULT_REL
    report = verify(repo, out)
    write(out / "independent_verifier_report.json", report)
    print(report["status"])
    return 0 if report["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
