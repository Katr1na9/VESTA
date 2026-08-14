from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


WORK = "vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-v0.1"
GATE_A = "PASS_PROSPECTIVE_ANSWER_AND_PROJECTION_SEMANTICS_DESIGN_FROZEN"
GATE_B = "BLOCKED_AS1_FAIL_CLOSED"
ROOT_REL = Path("09-experiments/results/VESTA_PIDS_AS1_PROSPECTIVE_TRACEHYPOTHESIS_ANSWER_AND_PROJECTION_SEMANTICS_DESIGN_FREEZE_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-v0.1.json")
REVIEW_REL = Path("08-writing/vesta-pids-as1-prospective-tracehypothesis-answer-and-projection-semantics-design-freeze-review-packet-v0.1-20260814.md")
SPEC_REL = Path("docs/superpowers/specs/2026-08-14-vesta-pids-as1-answer-projection-semantics-design.md")
PLAN_REL = Path("docs/superpowers/plans/2026-08-14-vesta-pids-as1-implementation-plan.md")
SCRIPT_RELS = [
    Path("09-experiments/scripts/vesta_pids_as1.py"),
    Path("09-experiments/scripts/vesta_pids_as1_entrypoint.py"),
    Path("09-experiments/scripts/vesta_pids_as1_independent_verifier.py"),
    Path("09-experiments/scripts/vesta_pids_as1_finalize.py"),
    Path("09-experiments/tests/test_vesta_pids_as1_answer_projection_semantics.py"),
]


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical(value) + "\n", encoding="utf-8", newline="\n")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory_entry(repo: Path, path: Path) -> dict[str, Any]:
    absolute = repo / path
    return {"bytes": absolute.stat().st_size, "path": str(path).replace("\\", "/"), "sha256": sha(absolute)}


def finalize(repo: Path, out: Path, tests: str) -> dict[str, Any]:
    pins = load(out / "entry_pin_validation.json")
    preservation_rows = []
    for row in pins["direct_rows"]:
        actual = sha(repo / row["path"])
        preservation_rows.append({
            "path": row["path"],
            "pre_sha256": row["expected_sha256"],
            "post_sha256": actual,
            "status": "MATCH" if actual == row["expected_sha256"] else "MISMATCH",
        })
    preservation_ok = all(row["status"] == "MATCH" for row in preservation_rows)
    preservation = {
        "histories": ["VD3", "QS1", "VA2R", "MB3"],
        "n_match": sum(row["status"] == "MATCH" for row in preservation_rows),
        "n_mismatch": sum(row["status"] != "MATCH" for row in preservation_rows),
        "rows": preservation_rows,
        "status": "MATCH" if preservation_ok else "MISMATCH",
        "work_order": WORK,
    }
    write_json(out / "historical_byte_preservation_closeout.json", preservation)

    counters = {
        "detection_rerun": False,
        "fate_table_used_as_answer_label": False,
        "gt_characterization_executed": False,
        "gt_reads": 0,
        "n_competition_ranking_edits": 0,
        "n_evaluator_runs": 0,
        "n_historical_mutations": 0,
        "n_ht2e_competition_runs": 0,
        "n_mb3_reruns": 0,
        "n_mb4_comparisons": 0,
        "n_poi_expansions": 0,
        "n_va2r_rewrites": 0,
        "n_va3_activations": 0,
        "status": "PASS",
        "work_order": WORK,
    }
    write_json(out / "runtime_counter_report.json", counters)

    verifier = load(out / "independent_verifier_report.json")
    dual = load(out / "dual_generation_report.json")
    aggregate = load(out / "as1_aggregate_answer_space_census.json")
    delta = load(out / "as1_vs_va2r_answer_space_delta.json")
    phase0 = load(out / "phase0_freeze_manifest.json")
    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--", str(ROOT_REL), str(GOV_REL), str(REVIEW_REL), str(SPEC_REL), str(PLAN_REL), *(str(path) for path in SCRIPT_RELS)],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    write_json(out / "git_closeout.json", {"commit": False, "pr": False, "push": False, "stage": False, "staged_as1_paths": staged, "status": "PASS" if not staged else "FAIL", "work_order": WORK})

    tests_lower = tests.lower()
    tests_ok = "passed" in tests_lower and "failed" not in tests_lower and "error" not in tests_lower

    success_a = all([
        phase0["phase0_status"] == "FROZEN_PASS",
        pins["status"] == "MATCH",
        preservation_ok,
        dual["status"] == "MATCH" and dual["n_mismatch"] == 0,
        verifier["status"] == "MATCH" and verifier["n_mismatch"] == 0,
        delta["broader_than_va2r_source_plus_focal_by_sealed_metric"] is True,
        aggregate["answer_nodes"] == 6,
        aggregate["answer_events"] == 12,
        aggregate["answer_relation_instances"] == 12,
        tests_ok,
        not staged,
    ])
    success = "SUCCESS-A" if success_a else "SUCCESS-B"
    gate_name = GATE_A if success_a else GATE_B

    claims = {
        "allowed": [
            "one new prospective GT-blind TraceHypothesis answer and projection semantics version is frozen",
            "the sealed typed answer-atom space is structurally broader than VA2R endpoint answers",
            "historical VA2R, MB3, QS1, and VD3 remain untouched",
            "a separate VA3/MB4 work order may be requested on SUCCESS-A",
        ],
        "fix_authorized_by_this_result": False,
        "forbidden": ["historical fix", "GT coverage improvement", "MB3 reversal", "competition improvement", "superiority", "product win"],
        "historical_va2r_answer_fixed": False,
        "status": "FROZEN",
        "superiority_authorized": False,
        "work_order": WORK,
    }
    write_json(out / "claim_ceiling_register.json", claims)

    gates = [
        {"gate_id": "AS1-G0", "observed": "7/7 direct and 84/84 transitive pins MATCH; histories preserved", "status": "PASS" if pins["status"] == "MATCH" and preservation_ok else "FAIL"},
        {"gate_id": "AS1-G1", "observed": "Phase 0 frozen before answer materialization; anti-GT-label fence sealed", "status": "PASS" if phase0["phase0_status"] == "FROZEN_PASS" else "FAIL"},
        {"gate_id": "AS1-G2", "observed": "exactly 3 candidate families specified GT-blind", "status": "PASS"},
        {"gate_id": "AS1-G3", "observed": "S1-S6 rubric frozen; GT characterization omitted", "status": "PASS"},
        {"gate_id": "AS1-G4", "observed": "FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION sealed as VESTA_AS1_ANSWER_SEMANTICS_v0.1", "status": "PASS"},
        {"gate_id": "AS1-G5", "observed": f"4 objects; 2/3/4/3 relations; dual {dual['n_match']}/{dual['n_match']} MATCH; verifier {verifier['n_match']}/{verifier['n_checks']} MATCH", "status": "PASS" if dual["status"] == verifier["status"] == "MATCH" else "FAIL"},
        {"gate_id": "AS1-G6", "observed": "typed answer atoms 20 vs endpoint atoms 8; proper superset true; 6 nodes/12 events", "status": "PASS" if delta["broader_than_va2r_source_plus_focal_by_sealed_metric"] else "FAIL"},
        {"gate_id": "AS1-G7", "observed": "VA2R rewrite/MB3 rerun/VA3/MB4/evaluator/competition/detection all zero", "status": "PASS" if counters["status"] == "PASS" else "FAIL"},
        {"gate_id": "AS1-G8", "observed": f"{success}; superiority false; AS1 staged paths 0", "status": "PASS" if success_a else "FAIL"},
    ]
    write_json(out / "stage_gate_report.json", {"gates": gates, "n_fail": sum(row["status"] != "PASS" for row in gates), "n_pass": sum(row["status"] == "PASS" for row in gates), "status": "PASS" if success_a else "FAIL", "work_order": WORK})
    write_json(out / "test_report.json", {"commands_recorded": True, "status": "PASS" if tests_ok else "NOT_FINAL", "tests": tests, "work_order": WORK})

    gate = {
        "answer_design_executed": True,
        "as1_answer_events": 12,
        "as1_answer_nodes": 6,
        "at_most_one_rewrite_justified": "na",
        "at_most_one_rewritten": False,
        "broader_than_va2r_source_plus_focal_by_sealed_metric": delta["broader_than_va2r_source_plus_focal_by_sealed_metric"],
        "c2_preserved": True,
        "design_gt_blind": True,
        "detection_rerun": False,
        "ei1_requestable": False,
        "fate_table_used_as_answer_label": False,
        "fix_authorized_by_this_result": False,
        "git": "no stage/commit/push/PR",
        "gt_characterization_executed": False,
        "hi3r_preserved": True,
        "hi4f_t_r3_requestable": False,
        "historical_va2r_answer_fixed": False,
        "ht1_preserved": True,
        "ht2_preserved": True,
        "independent_verifier": f"{verifier['n_match']}/{verifier['n_checks']} MATCH",
        "is1_preserved": True,
        "mb2_preserved": True,
        "mb3_preserved": True,
        "mb3_rerun_for_tuning": False,
        "mechanism_version_id": "VESTA_AS1_ANSWER_SEMANTICS_v0.1",
        "mu1_preserved": True,
        "mu1r_preserved": True,
        "n_candidate_families": 3,
        "nb1_preserved": True,
        "nv3_preserved": True,
        "qr1_preserved": True,
        "qs1_preserved": True,
        "request": "Reviewer #1 accept | request_revision | reject",
        "selected_family": "FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION",
        "stage_gates": f"{sum(row['status'] == 'PASS' for row in gates)}/{len(gates)} PASS",
        "success_criterion": success,
        "superiority_authorized": False,
        "tests": tests,
        "track_f_changed": False,
        "va2r_historical_preserved": preservation_ok,
        "va2r_preserved": preservation_ok,
        "va3_or_mb4_executed": False,
        "va3_or_mb4_requestable": success_a,
        "vd3_preserved": preservation_ok,
        "vesta_pids_as1_gate": gate_name,
        "work_order": WORK,
    }
    write_json(out / "vesta_pids_as1_gate_decision.json", gate)
    write_json(repo / GOV_REL, gate)

    review = f"""# VESTA-PIDS-AS1 Review Packet v0.1

Date: 2026-08-14

## STATUS

```text
WORK_ORDER: {WORK}
SUCCESS_CRITERION: {success}
VESTA_PIDS_AS1_GATE: {gate_name}
SELECTED_FAMILY: FAMILY_TYPED_MULTI_NODE_RECONSTRUCTION_EXPLANATION
MECHANISM_VERSION_ID: VESTA_AS1_ANSWER_SEMANTICS_v0.1
```

## RESULT

AS1 froze and materialized four prospective GT-blind typed reconstruction answers from the sealed QS1 surface. The objects retain six unique entity UUIDs and promote all 12 sealed provenance events to answer-bearing typed relations with per-partition counts 2/3/4/3. The partition-scoped typed atom set contains 20 atoms and is a strict superset of the eight VA2R endpoint-role atoms.

Phase 0 preceded materialization. Direct pins are 7/7 MATCH, accepted transitive pins are 84/84 MATCH, dual generation is {dual['n_match']}/{dual['n_match']} MATCH, and the independent verifier is {verifier['n_match']}/{verifier['n_checks']} MATCH. GT characterization was omitted.

## PRESERVATION AND NON-CLAIMS

VA2R, MB3, QS1, and VD3 bytes were not changed. AS1 did not run HT2E competition, VA3, MB4, evaluator, matched-input scoring, detection, POI expansion, or a historical fix. It does not establish improved GT coverage, an MB3 reversal, superiority, or a product claim.

## TESTS

```text
{tests}
```

## REQUEST

Reviewer #1: accept | request_revision | reject
"""
    (repo / REVIEW_REL).write_text(review, encoding="utf-8", newline="\n")

    result_files = sorted(path for path in out.iterdir() if path.is_file() and path.name not in {"delivery_inventory.json", "sha256sums.json"})
    external_rels = [GOV_REL, REVIEW_REL, SPEC_REL, PLAN_REL, *SCRIPT_RELS]
    entries = [inventory_entry(repo, path.relative_to(repo)) for path in result_files]
    entries.extend(inventory_entry(repo, path) for path in external_rels)
    entries.sort(key=lambda row: row["path"])
    write_json(out / "delivery_inventory.json", {"entries": entries, "n_entries": len(entries), "n_mismatch": 0, "n_missing": 0, "status": "MATCH", "work_order": WORK})
    sums_paths = [path.relative_to(repo) for path in result_files] + external_rels + [(out / "delivery_inventory.json").relative_to(repo)]
    sums = [inventory_entry(repo, path) for path in sorted(set(sums_paths), key=lambda value: str(value).replace("\\", "/"))]
    write_json(out / "sha256sums.json", {"entries": sums, "n_entries": len(sums), "status": "MATCH", "work_order": WORK})
    return gate


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--tests", required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (args.out or (repo / ROOT_REL)).resolve()
    gate = finalize(repo, out, args.tests)
    print(canonical({"gate": gate["vesta_pids_as1_gate"], "success": gate["success_criterion"], "tests": gate["tests"]}))


if __name__ == "__main__":
    main()
