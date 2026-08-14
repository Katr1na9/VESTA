from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = (
    "vesta-pids-op1-orthrus-reconstruction-time-gt-visibility-"
    "parity-charter-v0.1"
)
TRACKS = {
    "ORTHRUS-NATIVE-FIDELITY",
    "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR",
    "VESTA-ORACLE-ASSISTED",
}
ALLOWED_CLASSES = {
    "RAW_GT",
    "DERIVED_GT_LABEL",
    "GT_SELECTED_IDENTITY",
    "OTHER_EXPLICITLY_NAMED",
}


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parity_key(item: dict[str, Any]) -> tuple[Any, ...]:
    return (
        item["object_id"],
        tuple(item["exact_fields_objects"]),
        item["first_available_stage"],
        item["exposure_class"],
    )


def verify(repo: Path, out: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(check_id: str, condition: bool, detail: str) -> None:
        checks.append(
            {
                "check_id": check_id,
                "status": "PASS" if condition else "FAIL",
                "detail": detail,
            }
        )

    pins = load(out / "entry_pin_validation.json")
    census = load(out / "orthrus_gt_dependency_census.json")
    manifest = load(out / "orthrus_gt_visibility_manifest.json")
    parity = load(out / "vesta_track_o_parity_exposure_contract.json")
    identity = load(out / "track_o_system_identity_charter.json")
    ledger = load(out / "study_ledger_bifurcation_freeze.json")
    blind = load(out / "outcome_blind_freeze_attestation.json")
    schema = load(out / "gt_schema_inventory_boundary_report.json")
    runtime = load(out / "runtime_absence_report.json")
    source = load(out / "source_static_analysis_report.json")
    items = manifest["visibility_items"]
    exposures = parity["exposures"]

    check("OP1-V-01", pins["all_match"] is True, "all entry pins match")
    check(
        "OP1-V-02",
        census["n_unclassified"] == 0
        and all(row["classified"] for row in census["rows"]),
        "static census complete",
    )
    check(
        "OP1-V-03",
        len(items) == 5
        and all(
            item["object_id"]
            and item["exact_fields_objects"]
            and item["first_available_stage"]
            and item["orthrus_consumers"]
            and item["exposure_class"] in ALLOWED_CLASSES
            for item in items
        ),
        "every visibility item has exact object/stage/consumer/class",
    )
    check(
        "OP1-V-04",
        sorted(parity_key(row) for row in items)
        == sorted(parity_key(row) for row in exposures)
        and parity["set_equality"] is True
        and parity["no_more"] is True
        and parity["no_less"] is True,
        "Track O exposure set equals ORTHRUS manifest",
    )
    check(
        "OP1-V-05",
        {
            identity["TRACK_N_SYSTEM_ID"],
            identity["TRACK_F_SYSTEM_ID"],
            identity["SYSTEM_ID"],
        }
        == TRACKS
        and identity["implemented"] is False,
        "N/F/O identities are distinct and O is not implemented",
    )
    study_a = ledger["STUDY_A_GT_BLIND"]
    check(
        "OP1-V-06",
        ledger["TRACK_F_CHANGED"] is False
        and ledger["C2_PRESERVED"] is True
        and study_a["c2_success_criterion"] == "SUCCESS-B"
        and study_a["contract_owner"] == "NO_SAFE_ALIGNMENT_EXISTS"
        and study_a["EI1_REQUESTABLE"] is False
        and study_a["HI4F_T_R3_REQUESTABLE"] is False,
        "Study A and C2 are preserved",
    )
    check(
        "OP1-V-07",
        blind["visibility_frozen_before_comparative_outcome"] is True
        and blind["N_VS_O_COMPARATIVE_RECONSTRUCTION_OUTCOMES_OBSERVED"] == 0
        and blind["results_observed_before_freeze"] is False,
        "outcome-blind freeze",
    )
    check(
        "OP1-V-08",
        schema["ground_truth_artifact_content_read"] is False
        and schema["ground_truth_records_read"] == 0,
        "schema-only boundary",
    )
    check(
        "OP1-V-09",
        all(
            runtime[key] == 0
            for key in (
                "N_ORTHRUS_RUNTIME_INVOCATIONS",
                "N_TRACK_O_RUNTIME_INVOCATIONS",
                "N_TRACK_F_RUNTIME_INVOCATIONS",
                "N_C1_RUNTIME_INVOCATIONS",
                "N_HT2_RUNTIME_INVOCATIONS",
                "N_F7_RUNTIME_INVOCATIONS",
                "N_F8_RUNTIME_INVOCATIONS",
            )
        ),
        "no scientific runtime",
    )
    check(
        "OP1-V-10",
        source["depimpact_direct_gt_read_before_run"] is True
        and source["gt_passed_to_depimpact_constructor_or_run"] is False
        and source["y_true_controls_task_selection"] is False,
        "E3 narrowed without erasure",
    )
    check(
        "OP1-V-11",
        all(item["traversal_control"] is False for item in items),
        "visibility is not misreported as traversal control",
    )
    result = {
        "work_order": WORK_ORDER,
        "verifier_independent": True,
        "issuer_module_imported": False,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": sum(row["status"] == "PASS" for row in checks),
        "n_fail": sum(row["status"] == "FAIL" for row in checks),
        "status": (
            "MATCH" if all(row["status"] == "PASS" for row in checks) else "MISMATCH"
        ),
        "manifest_sha256": sha(out / "orthrus_gt_visibility_manifest.json"),
        "parity_contract_sha256": sha(
            out / "vesta_track_o_parity_exposure_contract.json"
        ),
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = (
        args.out.resolve()
        if args.out
        else repo
        / "09-experiments/results/"
        "VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_"
        "PARITY_CHARTER_v0.1"
    )
    report = args.report.resolve() if args.report else out / "independent_verifier_report.json"
    result = verify(repo, out)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(canonical_bytes(result))
    print(result["status"])
    return 0 if result["status"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
