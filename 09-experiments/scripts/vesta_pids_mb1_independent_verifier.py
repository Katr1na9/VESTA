from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


WORK_ORDER = "vesta-pids-mb1-matched-input-downstream-mechanism-comparison-after-mu1-v0.1"
BLOCKER = "BLOCKED_ARM_OUTPUT_NOT_JOINABLE_FROM_MU1_SURFACE"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--result-root", required=True, type=Path)
    parser.add_argument("--orthrus-root", required=True, type=Path)
    args = parser.parse_args()
    repo, out, orthrus = args.repo_root.resolve(), args.result_root.resolve(), args.orthrus_root.resolve()
    checks = []

    def check(check_id: str, condition: bool, observed: Any) -> None:
        checks.append({"check_id": check_id, "status": "PASS" if condition else "FAIL", "observed": observed})

    pins = load(out / "entry_pin_validation.json")
    consume = load(out / "mu1_consume_attestation.json")
    identity = load(out / "identity_joinability_audit.json")
    absence = load(out / "runtime_absence_report.json")
    manifest = load(out / "phase0_freeze_manifest.json")
    mu1 = repo / "09-experiments/results/VESTA_PIDS_MU1_MATCHED_UPSTREAM_EVIDENCE_SURFACE_FREEZE_v0.1"
    table = load(mu1 / "per_object_classification_table.json")
    contract = load(mu1 / "common_upstream_evidence_surface_contract.json")
    nb1 = repo / "09-experiments/results/VESTA_PIDS_NB1_CADETS_E3_NATURAL_COMMON_CORPUS_PROTOCOL_BRIDGE_v0.1"
    join = load(nb1 / "output_join_contract.json")
    evaluator = load(nb1 / "common_evaluator_contract.json")

    check("PINS", pins["status"] == "MATCH" and pins["n_mismatch"] == 0, pins["n_mismatch"])
    check("MU1_CONSUME", consume["surface_id_match"] and consume["upstream_evidence_object_count"] == 16 and not consume["mu1_surface_mutated"], consume["upstream_evidence_object_count"])
    upstream = [row for row in table["rows"] if row["class"] == "UPSTREAM_EVIDENCE" and row["included_in_common_surface"]]
    names = {row["native_object"] for row in upstream}
    check("MU1_OBJECT_SET", len(upstream) == 16 and "graph node key/index_id" in names and "edge.event_uuid" in names, sorted(names))
    graph_text = " ".join(contract["components"]["EvidenceGraph"])
    check("NO_ENTITY_UUID_IN_MU1_CONTRACT", "entity_uuid" not in graph_text and "canonical_entity_uuid" not in graph_text, graph_text)
    check("NB1_REQUIRES_ENTITY_UUID", "canonical_entity_uuid" in join["join_keys"], join["join_keys"])
    check("NB1_HEURISTIC_FORBIDDEN", join["identity_normalization"] == "LOWERCASE_CANONICAL_UUID_NO_PID_OR_PATH_HEURISTIC_JOIN", join["identity_normalization"])
    check("ZERO_IMPUTATION_FORBIDDEN", evaluator["zero_imputation"] == "FORBIDDEN" and not join["imputed_zeros"], evaluator["zero_imputation"])

    source = (orthrus / "src/graph_construction/build_orthrus_graphs.py").read_text(encoding="utf-8")
    ast.parse(source)
    check("PINNED_SOURCE_USES_INDEX_ID", "graph.add_node(" in source and "src_index_id" in source and "dst_index_id" in source, True)
    check("PINNED_SOURCE_HASHED_LABEL_CONFIG", "use_hashed_label" in (orthrus / "config/orthrus.yml").read_text(encoding="utf-8"), True)
    check("PINNED_SOURCE_EVENT_UUID", "event_uuid=edge['event_uuid']" in source, True)
    check("BLOCKER_EXACT", identity["blocker"] == BLOCKER and not identity["arm_output_joinable_from_mu1_surface_only"], identity["blocker"])
    check("NO_COERCION", identity["index_id_as_uuid_would_be_silent_semantic_coercion"] and not identity["heuristic_join_allowed"], True)
    check("NO_SURFACE_EXPANSION", identity["database_uuid_map_would_expand_mu1_surface"] and identity["raw_tar_uuid_would_expand_mu1_surface"], True)
    check("NO_ARM_OUTPUTS", all(not (out / name).exists() for name in ("arm_n_orthrus_reconstruction_output_seal.json", "arm_v_vesta_downstream_output_seal.json", "joined_output_seal.json", "paired_downstream_comparison_table.json")), True)
    zero = absence["n_orthrus_reconstruction_from_mu1"] == absence["n_vesta_downstream_from_mu1"] == absence["n_evaluator_paired_runtime_invocations"] == 0
    check("ZERO_RUNTIME", zero and not absence["detection_rerun"] and not absence["experiment_b_comparison_executed"], absence)
    check("NO_HISTORICAL_OUTPUT_REUSE", not absence["np4_results_pth_used_as_arm_n"] and not absence["historical_to1_score_reused"], True)
    check("NO_TW_MAX_LOSS", not absence["tw_with_max_loss_fed"], absence["tw_with_max_loss_fed"])
    manifest_ok = all(sha(out / row["path"]) == row["sha256"] for row in manifest["documents"])
    check("FREEZE_MANIFEST", manifest["status"] == "FROZEN_BLOCKED" and not manifest["phase0_pass_for_runtime"] and manifest_ok, manifest["status"])
    failed = [row["check_id"] for row in checks if row["status"] != "PASS"]
    report = {"work_order": WORK_ORDER, "verifier_independent": True, "issuer_module_imported": False,
              "n_checks": len(checks), "n_failed": len(failed), "failed": failed, "checks": checks,
              "status": "MATCH" if not failed else "MISMATCH"}
    (out / "independent_verifier_report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": len(checks), "failed": failed}, sort_keys=True))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
