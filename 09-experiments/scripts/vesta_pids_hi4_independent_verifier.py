from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


RESULT_REL = Path("09-experiments/results/VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_BIFURCATION_CHARTER_v0.1")
GOV_REL = Path("09-experiments/governance/gate2-vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1.json")
TRACK_N = "ORTHRUS-NATIVE-FIDELITY"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
PASS_GATE = "PASS_BASELINE_TRACKS_BIFURCATED_READY_FOR_SEPARATE_REQUESTS"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(root: Path) -> dict[str, Any]:
    out = root / RESULT_REL
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append({"check_id": check_id, "status": "PASS" if condition else "FAIL", "detail": detail})

    governance = read_json(root / GOV_REL)
    pins = read_json(out / "entry_pin_validation.json")
    for row in pins["direct_pins"]:
        path = root / row["path"]
        check(f"PIN-{row['pin_id']}", path.is_file() and sha256(path) == row["expected_sha256"], row["path"])
    for name, row in pins["manifest_validation"].items():
        check(f"MANIFEST-{name}", row["match"] and not row["missing"] and not row["mismatch"], f"entries={row['observed_entries']}")
    for row in pins["source_validation"]:
        check(f"SOURCE-{row['evidence_id']}", row["match"], row["path"])
    check("GOVERNANCE-FROZEN-BEFORE-DECISIONS", governance.get("new_charter_results_observed_before_freeze") is False and governance.get("downstream_decisions_observed_before_freeze") is False, "freeze flags")

    evidence = read_json(out / "official_orthrus_gt_dependency_evidence.json")
    conflict = read_json(out / "official_semantic_conflict_restatement.json")
    evidence_ids = {row["evidence_id"] for row in evidence["evidence"]}
    check("OFFICIAL-EVIDENCE-THREE-POINTS", evidence_ids == {"E1", "E2", "E3"}, str(sorted(evidence_ids)))
    check("OFFICIAL-GT-ROLE", conflict.get("OFFICIAL_ORTHRUS_GT_ROLE") == "RECONSTRUCTION_VISIBLE_AS_OFFICIAL", "official role disclosed")
    check("WRAPPER-INSUFFICIENT", conflict.get("ENVIRONMENT_WRAPPER_SUFFICIENT") is False and conflict.get("REMOVING_OR_DELAYING_GT_ACCESS_CLASSIFICATION") == "SEMANTIC_CHANGE", "semantic boundary")

    registry = read_json(out / "track_registry.json")
    n = read_json(out / "track_n_orthrus_native_fidelity_charter.json")
    nv = read_json(out / "track_n_visibility_contract.json")
    ne = read_json(out / "track_n_claim_eligibility.json")
    f = read_json(out / "track_f_gt_blind_comparator_charter.json")
    fv = read_json(out / "track_f_visibility_contract.json")
    fn = read_json(out / "track_f_identity_and_naming_rules.json")
    fp = read_json(out / "track_f_future_implementation_prerequisites.json")
    matrix = read_json(out / "baseline_and_comparator_eligibility_matrix.json")
    check("TRACK-IDENTITIES-DISTINCT", n["SYSTEM_ID"] == TRACK_N and f["SYSTEM_ID"] == TRACK_F and TRACK_N != TRACK_F and registry["TRACK_BIFURCATION_COMPLETE"] is True, "N/F identities")
    check("TRACK-N-OFFICIAL-FIDELITY", n["OFFICIAL_ORTHRUS"] is True and n["official_semantics_preserved"] is True, "official semantics preserved")
    check("TRACK-N-GT-DISCLOSED", nv["GROUND_TRUTH_VISIBILITY"] == "RECONSTRUCTION_VISIBLE_AS_OFFICIAL" and nv["GROUND_TRUTH_EVALUATOR_ONLY"] is False, "GT-visible official path")
    check("TRACK-N-DESCRIPTIVE-ONLY", ne["DESCRIPTIVE_BASELINE_ELIGIBLE"] is True and ne["FAIR_VESTA_A_B_ELIGIBLE"] is False and ne["SUPERIORITY_EVIDENCE_ELIGIBLE"] is False, "claim ceiling")
    check("TRACK-F-NONOFFICIAL", f["OFFICIAL_ORTHRUS"] is False and f["NEW_SYSTEM_IDENTITY"] is True and fn["bare_orthrus_name_forbidden"] is True, "naming rules")
    check("TRACK-F-GT-BLIND", fv["GROUND_TRUTH_VISIBILITY"] == "EVALUATOR_ONLY_AFTER_NATIVE_AND_SHARED_OUTPUT_SEAL" and fv["reconstruction_time_gt"] is False and fv["attack_labels_received"] is False and fv["evaluator_outputs_received"] is False, "visibility contract")
    check("TRACK-F-FUTURE-GATED", fp["implemented_now"] is False and fp["fair_ab_eligible_now"] is False and len(fp["required_gates"]) >= 6, "future gates")
    expected_matrix = [(TRACK_N, True, False), (TRACK_F, False, False), ("VESTA", False, False)]
    observed_matrix = [(r["system_id"], r["descriptive_eligible"], r["fair_ab_eligible_now"]) for r in matrix["rows"]]
    check("ELIGIBILITY-MATRIX-EXACT", observed_matrix == expected_matrix, str(observed_matrix))

    objects = read_json(out / "hi4_object_separation_extension.json")
    check("OBJECT-SEPARATION", len(objects["objects"]) == 4 and objects["shared_policy_state_claimed"] is False, "four distinct object classes")
    ht1 = read_json(out / "ht1_dependency_resequencing_charter.json")
    check("HT1-RESEQUENCED", ht1["depends_on_track_n_execution"] is False and ht1["depends_on_track_n_metrics"] is False and ht1["depends_on_track_f_implementation"] is False and ht1["depends_on_track_f_identity_and_visibility_contract"] is True and ht1["imports_track_n_gt_visible_state"] is False, "contract dependency only")

    requests = read_json(out / "downstream_requestability_policy.json")
    auth = read_json(out / "downstream_authorization_fence.json")
    check("REQUESTABILITY-HONEST", requests["HI4N_REQUESTABLE"] and requests["HI4F_REQUESTABLE"] and requests["HT1_REQUESTABLE"] and not requests["HA1_REQUESTABLE"] and not requests["HM1_REQUESTABLE"] and not requests["HB_REQUESTABLE"], "requestability flags")
    check("NO-AUTO-AUTH", all(value is False for value in auth.values()), "all authorization flags false")

    native = read_json(out / "native_execution_absence_report.json")
    patch = read_json(out / "source_patch_absence_report.json")
    gt = read_json(out / "ground_truth_data_nonread_report.json")
    impl = read_json(out / "implementation_absence_report.json")
    comp = read_json(out / "comparative_run_absence_report.json")
    u5 = read_json(out / "claim_ledger_immutability_report.json")
    check("NO-NATIVE-EXEC", native["FULL_NATIVE_PIPELINE_EXECUTED"] is False and native["N_NATIVE_RUNS_COMPLETED"] == 0 and native["HI2_REAL_PATH_ADAPTER_RUN"] is False, "execution absent")
    check("NO-SOURCE-PATCH", patch["SOURCE_PATCH_PERFORMED"] is False and patch["SEMANTIC_PATCH_PERFORMED"] is False, "patch absent")
    check("NO-GT-CONTENT-READ", gt["GROUND_TRUTH_DATA_CONTENT_READ"] is False and gt["GROUND_TRUTH_ASSET_SEMANTIC_READ"] is False, "sealed metadata/source only")
    check("NO-IMPLEMENTATION", all(impl[k] is False for k in ["TRACK_F_IMPLEMENTED", "VESTA_POLICY_IMPLEMENTED", "HT1_TRACE_SCHEMA_IMPLEMENTED", "HA1_ACTION_CATALOG_IMPLEMENTED", "HM1_MECHANISM_IMPLEMENTED"]), "all implementations absent")
    check("NO-COMPARATIVE-RUN", comp["COMPARATIVE_SUPERIORITY_RUN"] is False and comp["VESTA_ARM_EXECUTED"] is False and comp["TRACK_F_COMPARATIVE_ARM_EXECUTED"] is False, "comparative execution absent")
    check("U5-PARKED", u5["U5_NARROW_NEGATIVE_PRESERVED"] is True and u5["U5_USED_AS_HI4_EVIDENCE"] is False and u5["U5_REWRITTEN"] is False, "U5 immutable")

    replay = read_json(out / "replay_report.json")
    lint = read_json(out / "antipattern_lint_report.json")
    decision = read_json(out / "vesta_pids_hi4_gate_decision.json")
    check("CANONICAL-REPLAY", replay["status"] == "MATCH" and replay["run1_digest"] == replay["run2_digest"], "deterministic charter")
    check("ANTIPATTERN-LINT", lint["status"] == "PASS" and lint["failed"] == 0 and len(lint["checks"]) == 14, "14 lint rules")
    check("GATE-DECISION", decision["SUCCESS_CRITERION"] == "SUCCESS-A" and decision["VESTA_PIDS_HI4_GATE"] == PASS_GATE, "success A")

    failed = [row for row in checks if row["status"] != "PASS"]
    return {
        "schema_version": "vesta.pids.hi4.independent-verifier.v0.1",
        "status": "MATCH" if not failed else "MISMATCH",
        "issuer_module_imported": False,
        "native_runtime_module_imported": False,
        "ground_truth_asset_content_read": False,
        "checks_total": len(checks),
        "checks_passed": len(checks) - len(failed),
        "checks_failed": len(failed),
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    root = args.root.resolve()
    report = verify(root)
    path = root / RESULT_REL / "independent_verifier_report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "checks": report["checks_total"], "failed": report["checks_failed"]}, sort_keys=True))
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
