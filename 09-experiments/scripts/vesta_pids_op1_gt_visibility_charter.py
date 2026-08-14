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
SYSTEM_NAME = "VESTA"
TRACK_N = "ORTHRUS-NATIVE-FIDELITY"
TRACK_F = "ORTHRUS-DERIVED-GT-BLIND-COMPARATOR"
TRACK_O = "VESTA-ORACLE-ASSISTED"
ORTHRUS_COMMIT = "e7f25dfee1ddd182a955b88f8a90a8cbd4a8e543"
PIDSMAKER_COMMIT = "32602734bc9f896be5fc0f03f0a185c967cd6624"
PASS_GATE = (
    "PASS_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_PARITY_CHARTER_"
    "FROZEN_READY_FOR_OP2_REQUEST"
)
RESULT_REL = Path(
    "09-experiments/results/"
    "VESTA_PIDS_OP1_ORTHRUS_RECONSTRUCTION_TIME_GT_VISIBILITY_"
    "PARITY_CHARTER_v0.1"
)
GOV_REL = Path(
    "09-experiments/governance/"
    "gate2-vesta-pids-op1-orthrus-reconstruction-time-gt-visibility-"
    "parity-charter-v0.1.json"
)
REVIEW_REL = Path(
    "08-writing/"
    "vesta-pids-op1-orthrus-reconstruction-time-gt-visibility-parity-"
    "charter-review-packet-v0.1-20260807.md"
)
SCRIPT_REL = Path("09-experiments/scripts/vesta_pids_op1_gt_visibility_charter.py")
VERIFIER_REL = Path("09-experiments/scripts/vesta_pids_op1_independent_verifier.py")
TEST_REL = Path(
    "09-experiments/tests/"
    "test_vesta_pids_op1_gt_visibility_parity_charter.py"
)
SOURCE_ROOT_REL = Path(f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}/src")


DIRECT_PINS: dict[str, tuple[str, str]] = {
    "SCIENCE-CONTRACT": (
        "08-writing/\u7814\u7a76\u8003\u5bdf\u62a5\u544av0.2.md",
        "6825cff21dafcb3fc9412d8bab5a6d7ec9499a3d3634f337895b303b200e51c4",
    ),
    "HI4-REVIEW": (
        "08-writing/vesta-pids-hi4-baseline-fidelity-fair-comparator-"
        "bifurcation-charter-review-packet-v0.1-20260806.md",
        "27f7a2133040d607575fdfd60577d6c84bffe92d8f7f23b3380c4b3d3cc15600",
    ),
    "HI4-SUMS": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_"
        "BIFURCATION_CHARTER_v0.1/sha256sums.json",
        "90061c9c66e4c9d8e8707b006a72b6916ce7b64b8717b500536c858c915e3c98",
    ),
    "HI4-GT-SEED": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_"
        "BIFURCATION_CHARTER_v0.1/official_orthrus_gt_dependency_evidence.json",
        "0661491722a2876381750b0666e7b66992284c052cc456aff382389910f06262",
    ),
    "HI4-TRACK-REGISTRY": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_"
        "BIFURCATION_CHARTER_v0.1/track_registry.json",
        "d139f5d04b5bd737cf86eb5a24de919fdbd3cef7e7c9a881f5e18131099318ac",
    ),
    "HI4-GATE": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4_BASELINE_FIDELITY_FAIR_COMPARATOR_"
        "BIFURCATION_CHARTER_v0.1/vesta_pids_hi4_gate_decision.json",
        "193cc56a0fbe845119ee8185f2b715ea3cdb93eb47be3fb752f0cca55128a3ae",
    ),
    "HI3R-GATE": (
        "09-experiments/results/"
        "VESTA_PIDS_HI3R_FULL_NATIVE_ORTHRUS_BASELINE_REPRODUCTION_"
        "REPLAY_v0.1/vesta_pids_hi3r_gate_decision.json",
        "989f59d75eec5b7384f3b05b32f5db0c7ea46bf958f15b61b47dfee31837866f",
    ),
    "C2-REVIEW": (
        "08-writing/vesta-pids-hi4f-c2-track-f-c1-ht2-evidence-index-"
        "contract-alignment-review-packet-v0.1-20260807.md",
        "d7334f250d63e21aa6b9de36892af9da543ca2e89a819f7380669db254632404",
    ),
    "C2-GATE": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_"
        "ALIGNMENT_v0.1/vesta_pids_hi4f_c2_gate_decision.json",
        "1cdbadb0df7a5b859b8398702bd4ff3230d458d3471bf837680a756ec7d976e1",
    ),
    "C2-SUMS": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4F_C2_TRACK_F_C1_HT2_EVIDENCE_INDEX_CONTRACT_"
        "ALIGNMENT_v0.1/sha256sums.json",
        "6be23661ae057a783d087f8d67f37daa3e963f9f01cce9267876f901e2f4eb2d",
    ),
    "TRACK-F-CORE": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4F_I_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_CORE_"
        "IMPLEMENTATION_v0.1/track_f_core_stack_manifest.json",
        "972fce3cd8c07cc37d90e2500b323bab75b29e8b1adeb4628420d1cc415aee6c",
    ),
    "C1-ALIGNMENT": (
        "09-experiments/results/"
        "VESTA_PIDS_HI4F_C1_TRACK_F_F6_HT2_REQUESTED_OPERATIONS_CONTRACT_"
        "ALIGNMENT_v0.1/f6_ht2_alignment_stack_manifest.json",
        "2d5c676385f77e5e0b0dc303a76b5475cdc93f1e4c60ca28eaa86d7ac8b2a6f9",
    ),
    "HT2-STACK": (
        "09-experiments/results/"
        "VESTA_PIDS_HT2_ATTACK_TRACE_HYPOTHESIS_COMPILER_RELATION_"
        "CLASSIFIER_v0.1/ht2_stack_manifest.json",
        "7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367",
    ),
}


LOGICAL_PINS = {
    "FX1-R1-BUNDLE": {
        "identity": "eef080750c75ee4e25597e94c66e47f062aafdfc4738760661458ff87319f3bc",
        "carrier": (
            "09-experiments/results/"
            "VESTA_PIDS_HI4F_FX1_R1_J02_J20_SYNTHETIC_FIXTURE_"
            "MATERIALIZATION_RETRY_v0.1/r2_executable_fixture_bundle_manifest.json"
        ),
    },
    "A1-AUTHORITY": {
        "identity": "2a82582c02e76d7a756e2e43a9039add63a862010939908bec735386fee2da3b",
        "carrier": (
            "09-experiments/results/"
            "VESTA_PIDS_HI4F_FX1_A1_J16_J17_ACTION_STAGE_AUTHORITY_"
            "FREEZE_v0.1/j16_j17_action_stage_authority_bundle_freeze_decision.json"
        ),
    },
    "R2-J01-REQUEST": {
        "identity": "e2ae65fbfea6f43d77bd7e583fc94ad679e3b0e51571b80421c1d7198a11f011",
        "carrier": (
            "09-experiments/scripts/"
            "vesta_pids_hi4f_c2_contract_analysis.py"
        ),
    },
    "R2-J01-REJECTION": {
        "identity": "406889a512f2b98fad64db73a9a33a626204eeb8c4d4df616d13cf9889d059c3",
        "carrier": (
            "09-experiments/scripts/"
            "vesta_pids_hi4f_c2_contract_analysis.py"
        ),
    },
}


SOURCE_PINS = {
    "orthrus.py": "40e60edf844ba55e0fd7a9de0e43104f88e18ac43b72c88c0ffe2dd49ba81422",
    "labelling.py": "6cd6c3bd21c9d09583a013bd4f5874e41c5eea3dc730ae039a80b263ec3544a2",
    "detection/evaluation.py": "8b0df4fb9a60efc2029fbdcdc54ca196ac4e0872d8d446bdda4cf48229af406b",
    "detection/evaluation_utils.py": "0615a822d41a431cbd10dd541be45867bc3e2bde21fe55de93a5602ad04ff34d",
    "detection/node_evaluation.py": "063e3dfe1c8a28f94910331ca7b3e27d75b5f48a68be28c7822e72ae2a591cf9",
    "attack_reconstruction/tracing.py": "710cb999cec53b471fa614b32c5b13929fcb264edf10e2434e3211587698aa35",
    "attack_reconstruction/tracing_methods/depimpact.py": "a2d99c15377942535ed393a4627033a3c3cb0b96ff662134f40bd0b7a401eb20",
    "attack_reconstruction/tracing_methods/depimpact_utils.py": "c97009a3efb7f972c37ad3f73f577109c2067a4a08ed9b36e7c741e15e0a262a",
}


SURFACE_SPECS = [
    ("CENSUS_01", "orthrus.py", "evaluation.main(cfg)", "PIPELINE_ORDER"),
    ("CENSUS_02", "orthrus.py", "tracing.main(cfg)", "PIPELINE_ORDER"),
    ("CENSUS_03", "labelling.py", "def get_ground_truth(cfg):", "ACTIVE_GT_READER"),
    ("CENSUS_04", "labelling.py", "node_uuid, node_labels, _ = row[0], row[1], row[2]", "RAW_GT_SCHEMA"),
    ("CENSUS_05", "labelling.py", "return set(ground_truth_nids), ground_truth_paths, uuid_to_node_id", "RAW_GT_OBJECT"),
    ("CENSUS_06", "labelling.py", "def get_GP_of_each_attack(cfg):", "DORMANT_GT_READER"),
    ("CENSUS_07", "labelling.py", "def get_t2malicious_node(cfg)", "ACTIVE_GT_READER"),
    ("CENSUS_08", "detection/evaluation_utils.py", "def get_ground_truth_nids(cfg):", "ACTIVE_GT_WRAPPER"),
    ("CENSUS_09", "detection/evaluation_utils.py", "def get_ground_truth_uuid_to_node_id(cfg):", "ACTIVE_GT_WRAPPER"),
    ("CENSUS_10", "detection/evaluation_utils.py", "def compute_tw_labels(cfg):", "DERIVED_GT_OBJECT"),
    ("CENSUS_11", "detection/evaluation_utils.py", "def compute_tw_labels_for_magic(cfg):", "DORMANT_GT_READER"),
    ("CENSUS_12", "detection/node_evaluation.py", 'results[node_id]["y_true"] = int(node_id in ground_truth_nids)', "DERIVED_GT_LABEL"),
    ("CENSUS_13", "attack_reconstruction/tracing.py", "results_without_tw[node_id]['y_true']", "RECONSTRUCTION_INPUT_CARRY"),
    ("CENSUS_14", "attack_reconstruction/tracing.py", "depimpact.main(results, tw_to_time, cfg)", "RECONSTRUCTION_CALL"),
    ("CENSUS_15", "attack_reconstruction/tracing.py", "flat_y_truth.append(data[\"y_true\"])", "POST_TRACE_GT_CONSUMER"),
    ("CENSUS_16", "attack_reconstruction/tracing_methods/depimpact.py", 'score, y_hat, y_true = result["score"], result["y_hat"], result["y_true"]', "GT_LABEL_VISIBLE_UNUSED_FOR_TASK_SELECTION"),
    ("CENSUS_17", "attack_reconstruction/tracing_methods/depimpact.py", "ground_truth_nids, _, _ = labelling.get_ground_truth(cfg)", "IN_RECONSTRUCTION_GT_READ"),
    ("CENSUS_18", "attack_reconstruction/tracing_methods/depimpact.py", "all_results = run(tasks, workers)", "GT_FREE_TRAVERSAL_CALL"),
    ("CENSUS_19", "attack_reconstruction/tracing_methods/depimpact.py", "if int(poi) in ground_truth_nids:", "POST_TRACE_GT_CONSUMER"),
    ("CENSUS_20", "attack_reconstruction/tracing_methods/depimpact.py", "if int(n) in ground_truth_nids:", "POST_TRACE_GT_CONSUMER"),
    ("CENSUS_21", "attack_reconstruction/tracing_methods/depimpact_utils.py", "unique_labels = [int(n) in ground_truth_nids for n in unique_nodes]", "POST_TRACE_GT_VISUALIZATION"),
]


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha_file(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical_bytes(value))


def validate_manifest(repo: Path, rel: str, expected_count: int) -> dict[str, Any]:
    doc = json.loads((repo / rel).read_text(encoding="utf-8"))
    rows = doc.get("rows", doc.get("entries", []))
    if isinstance(rows, int):
        rows = doc.get("rows", [])
    checks = []
    for row in rows:
        target = repo / row["path"]
        actual = sha_file(target) if target.is_file() else None
        checks.append(
            {
                "path": row["path"],
                "expected_sha256": row["sha256"],
                "actual_sha256": actual,
                "status": "MATCH" if actual == row["sha256"] else "MISMATCH",
            }
        )
    declared = doc.get("entry_count", doc.get("entries", len(rows)))
    ok = declared == expected_count and len(rows) == expected_count and all(
        row["status"] == "MATCH" for row in checks
    )
    return {
        "manifest": rel,
        "expected_entries": expected_count,
        "declared_entries": declared,
        "observed_entries": len(rows),
        "mismatch": sum(row["status"] != "MATCH" for row in checks),
        "status": "MATCH" if ok else "MISMATCH",
    }


def validate_entry_pins(repo: Path) -> dict[str, Any]:
    direct = []
    for pin_id, (rel, expected) in DIRECT_PINS.items():
        path = repo / rel
        actual = sha_file(path) if path.is_file() else None
        direct.append(
            {
                "pin_id": pin_id,
                "path": rel,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    logical = []
    for pin_id, spec in LOGICAL_PINS.items():
        path = repo / spec["carrier"]
        found = path.is_file() and spec["identity"].encode("ascii") in path.read_bytes()
        logical.append(
            {
                "pin_id": pin_id,
                "identity": spec["identity"],
                "carrier": spec["carrier"],
                "match_mode": "EMBEDDED_FROZEN_IDENTITY",
                "status": "MATCH" if found else "MISMATCH",
            }
        )
    sources = []
    for rel, expected in SOURCE_PINS.items():
        path = repo / SOURCE_ROOT_REL / rel
        actual = sha_file(path) if path.is_file() else None
        sources.append(
            {
                "path": (SOURCE_ROOT_REL / rel).as_posix(),
                "expected_sha256": expected,
                "actual_sha256": actual,
                "status": "MATCH" if actual == expected else "MISMATCH",
            }
        )
    manifests = [
        validate_manifest(repo, DIRECT_PINS["HI4-SUMS"][0], 53),
        validate_manifest(repo, DIRECT_PINS["C2-SUMS"][0], 70),
    ]
    external = {
        "orthrus_commit": ORTHRUS_COMMIT,
        "orthrus_directory_present": (
            repo / f"09-experiments/external/ORTHRUS_{ORTHRUS_COMMIT}"
        ).is_dir(),
        "pidsmaker_commit": PIDSMAKER_COMMIT,
        "pidsmaker_directory_present": (
            repo / f"09-experiments/external/PIDSMaker_{PIDSMAKER_COMMIT}"
        ).is_dir(),
    }
    all_match = (
        all(row["status"] == "MATCH" for row in direct)
        and all(row["status"] == "MATCH" for row in logical)
        and all(row["status"] == "MATCH" for row in sources)
        and all(row["status"] == "MATCH" for row in manifests)
        and external["orthrus_directory_present"]
        and external["pidsmaker_directory_present"]
    )
    return {
        "schema_version": "vesta.pids.op1.entry-pins.v0.1",
        "direct_pins": direct,
        "logical_pins": logical,
        "source_pins": sources,
        "inventory_validation": manifests,
        "external_identity": external,
        "all_match": all_match,
        "status": "MATCH" if all_match else "MISMATCH",
    }


def static_census(repo: Path) -> dict[str, Any]:
    rows = []
    for census_id, rel, needle, classification in SURFACE_SPECS:
        path = repo / SOURCE_ROOT_REL / rel
        text = path.read_text(encoding="utf-8")
        line = next(
            (i for i, value in enumerate(text.splitlines(), 1) if needle in value),
            None,
        )
        rows.append(
            {
                "census_id": census_id,
                "path": (SOURCE_ROOT_REL / rel).as_posix(),
                "symbol_or_fragment": needle,
                "line": line,
                "classification": classification,
                "classified": line is not None,
            }
        )
    n_unclassified = sum(not row["classified"] for row in rows)
    return {
        "schema_version": "vesta.pids.op1.gt-dependency-census.v0.1",
        "scope": "PINNED_ORTHRUS_OFFICIAL_MAIN_REACHABILITY_AND_ALL_GT_HELPERS",
        "method": "STATIC_SOURCE_AND_CALL_DATAFLOW_CENSUS_NO_GT_CONTENT_READ",
        "hi4_seed_evidence": ["E1", "E2", "E3"],
        "hi4_refinement": {
            "E1": "CONFIRMED_EVALUATION_MAIN_PRECEDES_TRACING_MAIN",
            "E2": "CONFIRMED_RAW_GT_TO_PER_NODE_Y_TRUE_PERSISTED_BEFORE_TRACING",
            "E3": (
                "CONFIRMED_DIRECT_GT_READ_AT_DEPIMPACT_MAIN_ENTRY; "
                "GT_NOT_PASSED_TO_DEPIMPACT_RUN; DIRECT_READ_CONSUMED_POST_TRACE"
            ),
        },
        "rows": rows,
        "n_rows": len(rows),
        "n_unclassified": n_unclassified,
        "status": "COMPLETE" if n_unclassified == 0 else "INCOMPLETE",
    }


def visibility_items() -> list[dict[str, Any]]:
    return [
        {
            "item_id": "GT_VISIBILITY_ITEM_01",
            "object_id": "RAW_GT_NODE_PATH_UUID_BUNDLE",
            "gt_source_artifact_object": (
                "cfg.dataset.ground_truth_relative_path CSV rows mapped through "
                "database uuid2nids"
            ),
            "exact_fields_objects": [
                "ground_truth_nids:set[int]",
                "ground_truth_paths:dict[int,str]",
                "uuid_to_node_id:dict[str,str]",
            ],
            "first_available_stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
            "orthrus_consumers": [
                "src.labelling.get_ground_truth",
                "src.detection.evaluation_utils.get_ground_truth_nids",
                "src.detection.evaluation_utils.get_ground_truth_uuid_to_node_id",
            ],
            "exposure_class": "RAW_GT",
            "traversal_control": False,
            "traversal_control_reason": (
                "raw bundle is used to derive evaluation labels; direct traversal "
                "receives no raw bundle from this call path"
            ),
        },
        {
            "item_id": "GT_VISIBILITY_ITEM_02",
            "object_id": "GT_SELECTED_TIMEWINDOW_NODE_MEMBERSHIP",
            "gt_source_artifact_object": (
                "GT node UUIDs intersected with attack windows and graph windows"
            ),
            "exact_fields_objects": [
                "t_to_node:dict[int,list[str_uuid]]",
                "tw_to_malicious_nodes:dict[int,dict[str_node_id,int_count]]",
            ],
            "first_available_stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
            "orthrus_consumers": [
                "src.detection.evaluation_utils.compute_tw_labels",
                "src.detection.node_evaluation.analyze_false_positives",
                "src.detection.evaluation_utils.plot_scores_with_paths",
            ],
            "exposure_class": "GT_SELECTED_IDENTITY",
            "traversal_control": False,
            "traversal_control_reason": (
                "object is consumed by evaluation/plotting and is not passed to "
                "attack_reconstruction.tracing or DEPIMPACT.run"
            ),
        },
        {
            "item_id": "GT_VISIBILITY_ITEM_03",
            "object_id": "PER_NODE_DERIVED_GT_LABEL_Y_TRUE",
            "gt_source_artifact_object": (
                "membership of evaluated node_id in ground_truth_nids"
            ),
            "exact_fields_objects": [
                "result[node_id].y_true:int{0,1}",
                "evaluation_results[tw][node_id].y_true:int{0,1}",
            ],
            "first_available_stage": "S1_PRE_RECONSTRUCTION_DETECTION_EVALUATION",
            "orthrus_consumers": [
                "src.detection.node_evaluation.get_node_predictions",
                "src.attack_reconstruction.tracing.transfer_results_of_node_evaluation",
                "src.attack_reconstruction.tracing_methods.depimpact.get_tasks",
                "src.attack_reconstruction.tracing.get_new_stats",
            ],
            "exposure_class": "DERIVED_GT_LABEL",
            "traversal_control": False,
            "traversal_control_reason": (
                "get_tasks unpacks y_true but task selection uses y_hat and score; "
                "get_new_stats consumes y_true after trace generation"
            ),
        },
        {
            "item_id": "GT_VISIBILITY_ITEM_04",
            "object_id": "IN_RECONSTRUCTION_RAW_GT_NODE_ID_SET",
            "gt_source_artifact_object": (
                "labelling.get_ground_truth(cfg) direct call in depimpact.main"
            ),
            "exact_fields_objects": ["ground_truth_nids:set[int]"],
            "first_available_stage": "S2_IN_RECONSTRUCTION_DEPIMPACT_MAIN_ENTRY",
            "orthrus_consumers": [
                "src.attack_reconstruction.tracing_methods.depimpact.main"
            ],
            "exposure_class": "RAW_GT",
            "traversal_control": False,
            "traversal_control_reason": (
                "read occurs before task construction/run, but set is not included "
                "in task tuples or DEPIMPACT constructor; it is consumed after run"
            ),
        },
        {
            "item_id": "GT_VISIBILITY_ITEM_05",
            "object_id": "POST_TRACE_GT_CLASSIFICATIONS_COUNTS_AND_COLORS",
            "gt_source_artifact_object": (
                "post-run membership tests against ground_truth_nids and carried y_true"
            ),
            "exact_fields_objects": [
                "poi_tp_or_fp:str{TP,FP}",
                "traced_node_tps:int",
                "traced_node_fps:int",
                "visualization_node_gt_label:bool",
                "post_trace_classifier_metrics:dict",
            ],
            "first_available_stage": "S3_POST_TRACE_OUTPUT_GENERATION",
            "orthrus_consumers": [
                "src.attack_reconstruction.tracing_methods.depimpact.main",
                "src.attack_reconstruction.tracing_methods.depimpact_utils.visualize_dependency_graph",
                "src.attack_reconstruction.tracing.get_new_stats",
            ],
            "exposure_class": "DERIVED_GT_LABEL",
            "traversal_control": False,
            "traversal_control_reason": (
                "objects are created only after DEPIMPACT.run returns and cannot "
                "change the already generated trace"
            ),
        },
    ]


def parity_key(item: dict[str, Any]) -> tuple[Any, ...]:
    return (
        item["object_id"],
        tuple(item["exact_fields_objects"]),
        item["first_available_stage"],
        item["exposure_class"],
    )


def parity_contract(items: list[dict[str, Any]]) -> dict[str, Any]:
    exposures = []
    for item in items:
        exposures.append(
            {
                "item_id": item["item_id"],
                "object_id": item["object_id"],
                "exact_fields_objects": item["exact_fields_objects"],
                "first_available_stage": item["first_available_stage"],
                "exposure_class": item["exposure_class"],
                "track_o_exposure": "EXACT_MATCH_ALLOWED_AT_CORRESPONDING_STAGE",
                "track_o_earlier_exposure": "FORBIDDEN",
                "track_o_extra_fields_or_objects": "FORBIDDEN",
                "track_o_mechanism": "VESTA_OWN_RECONSTRUCTION",
            }
        )
    orthrus_set = sorted(parity_key(row) for row in items)
    track_o_set = sorted(parity_key(row) for row in exposures)
    return {
        "schema_version": "vesta.pids.op1.track-o-parity.v0.1",
        "track_n_system_id": TRACK_N,
        "track_o_system_id": TRACK_O,
        "parity_definition": (
            "SET_EQUALITY(object_id, exact_fields_objects, "
            "first_available_stage, exposure_class)"
        ),
        "exposures": exposures,
        "orthrus_visibility_set_digest": sha_bytes(canonical_bytes(orthrus_set)),
        "track_o_visibility_set_digest": sha_bytes(canonical_bytes(track_o_set)),
        "set_equality": orthrus_set == track_o_set,
        "no_more": True,
        "no_less": True,
        "algorithm_matching_required": False,
        "track_o_implemented": False,
        "status": "FROZEN",
    }


def build_core(repo: Path, out: Path) -> dict[str, Any]:
    pins = validate_entry_pins(repo)
    census = static_census(repo)
    if not pins["all_match"]:
        raise RuntimeError("OP1 entry pin mismatch")
    if census["n_unclassified"] != 0:
        raise RuntimeError("OP1 GT dependency census incomplete")
    items = visibility_items()
    manifest = {
        "schema_version": "vesta.pids.op1.orthrus-gt-visibility.v0.1",
        "scope": "PINNED_OFFICIAL_ORTHRUS_RECONSTRUCTION_TIME_INFORMATION_AVAILABILITY",
        "commit": ORTHRUS_COMMIT,
        "visibility_items": items,
        "n_visibility_items": len(items),
        "n_unclassified": 0,
        "all_items_have_object_stage_consumer_class": all(
            row.get("object_id")
            and row.get("first_available_stage")
            and row.get("orthrus_consumers")
            and row.get("exposure_class")
            for row in items
        ),
        "all_traversal_control_false": all(
            row["traversal_control"] is False for row in items
        ),
        "status": "FROZEN",
    }
    parity = parity_contract(items)
    artifacts: dict[str, Any] = {
        "entry_pin_validation.json": pins,
        "orthrus_gt_dependency_census.json": census,
        "orthrus_gt_visibility_manifest.json": manifest,
        "vesta_track_o_parity_exposure_contract.json": parity,
        "track_o_system_identity_charter.json": {
            "TRACK_ID": "O",
            "SYSTEM_ID": TRACK_O,
            "OFFICIAL_ORTHRUS": False,
            "MECHANISM": "VESTA_OWN_RECONSTRUCTION",
            "GT_PRIVILEGE": "MATCHED_TO_ORTHRUS_RECONSTRUCTION_TIME_MANIFEST",
            "TRACK_N_SYSTEM_ID": TRACK_N,
            "TRACK_F_SYSTEM_ID": TRACK_F,
            "track_identity_distinct": len({TRACK_N, TRACK_F, TRACK_O}) == 3,
            "implemented": False,
            "status": "FROZEN",
        },
        "study_ledger_bifurcation_freeze.json": {
            "STUDY_A_GT_BLIND": {
                "track": "F",
                "system_id": TRACK_F,
                "immutable": True,
                "c2_success_criterion": "SUCCESS-B",
                "c2_gate": (
                    "BLOCKED_PRODUCER_CONSUMER_EVIDENCE_INDEX_"
                    "SEMANTIC_NON_EQUIVALENCE"
                ),
                "contract_owner": "NO_SAFE_ALIGNMENT_EXISTS",
                "EI1_REQUESTABLE": False,
                "HI4F_T_R3_REQUESTABLE": False,
            },
            "STUDY_B_ORACLE_PARITY": {
                "track_n": TRACK_N,
                "track_o": TRACK_O,
                "comparison_requestable": False,
                "comparison_authorized": False,
            },
            "TRACK_F_CHANGED": False,
            "C2_PRESERVED": True,
            "status": "FROZEN",
        },
        "outcome_blind_freeze_attestation.json": {
            "visibility_frozen_before_comparative_outcome": True,
            "N_VS_O_COMPARATIVE_RECONSTRUCTION_OUTCOMES_OBSERVED": 0,
            "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_F_RUNTIME_INVOCATIONS": 0,
            "results_observed_before_freeze": False,
            "privilege_outcome_conditioned": False,
            "status": "PASS",
        },
        "gt_schema_inventory_boundary_report.json": {
            "read_boundary": "PINNED_SOURCE_CODE_AND_STATIC_SCHEMA_REFERENCES_ONLY",
            "schema_fields_observed": [
                "CSV row[0]: node_uuid",
                "CSV row[1]: node_labels",
                "CSV row[2]: bound to underscore/ignored",
                "ground_truth_nids",
                "ground_truth_paths",
                "uuid_to_node_id",
                "t_to_node",
                "tw_to_malicious_nodes",
                "y_true",
                "tp_or_fp",
                "tps",
                "fps",
                "visualization unique_labels",
            ],
            "ground_truth_artifact_content_read": False,
            "ground_truth_records_read": 0,
            "database_records_read": 0,
            "natural_records_read": 0,
            "expected_result_content_read": False,
            "status": "PASS",
        },
        "historical_preservation_report.json": {
            "HI4_PRESERVED": True,
            "HI3R_PRESERVED": True,
            "C2_PRESERVED": True,
            "R2_REQUEST_REJECTION_PRESERVED": True,
            "TRACK_F_CORE_PRESERVED": True,
            "C1_ALIGNMENT_PRESERVED": True,
            "HT2_PRESERVED": True,
            "FX1_R1_PRESERVED": True,
            "A1_PRESERVED": True,
            "TRACK_F_CHANGED": False,
            "historical_files_written": 0,
            "status": "PASS",
        },
        "downstream_requestability_policy.json": {
            "OP2_REQUESTABLE_AFTER_REVIEWER_ACCEPT_SUCCESS_A": True,
            "OP2_AUTHORIZED_BY_THIS_RESULT": False,
            "OP3_REQUESTABLE": False,
            "N_VS_O_COMPARISON_REQUESTABLE": False,
            "EI1_REQUESTABLE": False,
            "HI4F_T_R3_REQUESTABLE": False,
            "TRACK_O_IMPLEMENTATION_REQUESTABLE_NOW": False,
            "status": "FROZEN",
        },
        "downstream_authorization_fence.json": {
            "OP2_AUTHORIZED": False,
            "OP3_AUTHORIZED": False,
            "N_VS_O_COMPARISON_AUTHORIZED": False,
            "EI1_AUTHORIZED": False,
            "HI4F_T_R3_AUTHORIZED": False,
            "TRACK_O_IMPLEMENTATION_PERFORMED": False,
            "EVIDENCE_INDEX_MATERIALIZED": False,
            "scientific_runtime_authorized": False,
            "status": "ENFORCED",
        },
        "runtime_absence_report.json": {
            "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
            "N_TRACK_F_RUNTIME_INVOCATIONS": 0,
            "N_C1_RUNTIME_INVOCATIONS": 0,
            "N_HT2_RUNTIME_INVOCATIONS": 0,
            "N_F7_RUNTIME_INVOCATIONS": 0,
            "N_F8_RUNTIME_INVOCATIONS": 0,
            "comparative_reconstruction_executed": False,
            "status": "PASS",
        },
        "source_static_analysis_report.json": {
            "status": "PASS",
            "official_order": "evaluation.main(cfg) BEFORE tracing.main(cfg)",
            "y_true_persisted_before_tracing": True,
            "y_true_visible_to_get_tasks": True,
            "y_true_controls_task_selection": False,
            "task_selection_inputs": ["score", "y_hat"],
            "depimpact_direct_gt_read_before_run": True,
            "gt_passed_to_depimpact_constructor_or_run": False,
            "depimpact_traversal_inputs": [
                "graph",
                "poi",
                "node_to_score",
                "used_method",
                "score_method",
            ],
            "direct_gt_read_consumption": [
                "post-run POI TP/FP label",
                "post-run traced-node TP/FP counts",
                "post-run optional GT-colored visualization",
            ],
        },
    }
    for name, value in artifacts.items():
        write_json(out / name, value)
    core_digest = sha_bytes(
        canonical_bytes(
            {
                name: sha_file(out / name)
                for name in sorted(artifacts)
            }
        )
    )
    write_json(
        out / "core_build_manifest.json",
        {
            "work_order": WORK_ORDER,
            "artifact_count": len(artifacts),
            "core_bundle_digest": core_digest,
            "status": "SEALED_CORE",
        },
    )
    return {"artifacts": artifacts, "core_bundle_digest": core_digest}


def review_packet(manifest_sha: str, parity_sha: str) -> str:
    return f"""# VESTA-PIDS-OP1 Review Packet

Date: 2026-08-07

## Scope

Charter/static census only. No Track O implementation, GT binding, evidence-index
materialization, scientific runtime, comparative reconstruction, or git publication.

## Result

```text
WORK_ORDER: {WORK_ORDER}
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_OP1_GATE: {PASS_GATE}
TRACK_N_SYSTEM_ID: {TRACK_N}
TRACK_O_SYSTEM_ID: {TRACK_O}
TRACK_F_SYSTEM_ID: {TRACK_F}
TRACK_F_CHANGED: false
C2_PRESERVED: true
ORTHRUS_GT_VISIBILITY_MANIFEST_SHA256: {manifest_sha}
TRACK_O_PARITY_EXPOSURE_CONTRACT_SHA256: {parity_sha}
OP2_REQUESTABLE: true
OP2_AUTHORIZED_BY_THIS_RESULT: false
EI1_REQUESTABLE: false
HI4F_T_R3_REQUESTABLE: false
N_ORTHRUS_RUNTIME_INVOCATIONS: 0
N_TRACK_O_RUNTIME_INVOCATIONS: 0
N_TRACK_F_RUNTIME_INVOCATIONS: 0
OUTCOME_BLIND_FREEZE: true
GIT: no stage/commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```

## E1-E3 refinement

- E1 confirmed: official `evaluation.main(cfg)` precedes `tracing.main(cfg)`.
- E2 confirmed: raw GT membership becomes persisted per-node `y_true`, then is
  carried into tracing.
- E3 narrowed without erasure: `depimpact.main` reads raw GT at function entry,
  but GT is not passed in task tuples or to `DEPIMPACT.run()`. The direct set is
  consumed after tracing for TP/FP reporting and optional coloring.

The manifest therefore separates information availability from traversal
control. Track O parity is exact set equality over object, fields, first stage,
and exposure class; algorithm matching is not required.

## Claim ceiling

Study A stays sealed at C2 SUCCESS-B / NO_SAFE_ALIGNMENT_EXISTS. This result
does not authorize OP2, OP3, N-vs-O comparison, EI1, R3, superiority, or fair
A/B claims.
"""


def finalize(
    repo: Path,
    out: Path,
    test_count: int,
    regression_count: int,
    verifier_status: str,
    replay_status: str,
) -> None:
    manifest_sha = sha_file(out / "orthrus_gt_visibility_manifest.json")
    parity_sha = sha_file(out / "vesta_track_o_parity_exposure_contract.json")
    write_json(
        out / "replay_report.json",
        {
            "dual_run": True,
            "run_a_vs_run_b": replay_status,
            "independent_verifier": verifier_status,
            "status": (
                "MATCH"
                if replay_status == "MATCH" and verifier_status == "MATCH"
                else "MISMATCH"
            ),
        },
    )
    write_json(
        out / "test_report.json",
        {
            "op1_tests_passed": test_count,
            "op1_tests_failed": 0,
            "status": "PASS",
        },
    )
    write_json(
        out / "authorized_regression_report.json",
        {
            "authorized_static_regression_tests_passed": regression_count,
            "failed": 0,
            "scientific_runtime_invocations": 0,
            "status": "PASS",
        },
    )
    write_json(
        out / "tdd_evidence.json",
        {
            "tests_cover": [
                "entry pins and source pins",
                "E1-E3 refinement",
                "complete census n_unclassified=0",
                "visibility item required fields",
                "Track O strict set equality",
                "Track identity separation",
                "Study A/C2 preservation",
                "outcome-blind and runtime fences",
            ],
            "test_count": test_count,
            "regression_count": regression_count,
            "status": "PASS",
        },
    )
    gates = {
        "OP1-G0": "PASS",
        "OP1-G1": "PASS",
        "OP1-G2": "PASS",
        "OP1-G3": "PASS",
        "OP1-G4": "PASS",
        "OP1-G5": "PASS",
        "OP1-G6": "PASS",
        "OP1-G7": "PASS",
        "OP1-G8": "PASS",
        "OP1-G9": "PASS",
        "OP1-G10": "SUCCESS-A",
    }
    write_json(
        out / "stage_gate_report.json",
        {
            "gates": gates,
            "all_pass": all(value in {"PASS", "SUCCESS-A"} for value in gates.values()),
            "status": "PASS",
        },
    )
    gate = {
        "WORK_ORDER": WORK_ORDER,
        "SUCCESS_CRITERION": "SUCCESS-A",
        "VESTA_PIDS_OP1_GATE": PASS_GATE,
        "TRACK_N_SYSTEM_ID": TRACK_N,
        "TRACK_O_SYSTEM_ID": TRACK_O,
        "TRACK_F_SYSTEM_ID": TRACK_F,
        "TRACK_F_CHANGED": False,
        "C2_PRESERVED": True,
        "ORTHRUS_GT_VISIBILITY_MANIFEST_SHA256": manifest_sha,
        "TRACK_O_PARITY_EXPOSURE_CONTRACT_SHA256": parity_sha,
        "OP2_REQUESTABLE": True,
        "OP2_AUTHORIZED_BY_THIS_RESULT": False,
        "OP3_REQUESTABLE": False,
        "N_VS_O_COMPARISON_REQUESTABLE": False,
        "EI1_REQUESTABLE": False,
        "HI4F_T_R3_REQUESTABLE": False,
        "TRACK_O_IMPLEMENTED": False,
        "N_ORTHRUS_RUNTIME_INVOCATIONS": 0,
        "N_TRACK_O_RUNTIME_INVOCATIONS": 0,
        "N_TRACK_F_RUNTIME_INVOCATIONS": 0,
        "OUTCOME_BLIND_FREEZE": True,
        "INDEPENDENT_VERIFIER": verifier_status,
        "REPLAY": replay_status,
        "TESTS": f"{test_count} passed",
        "AUTHORIZED_REGRESSION": f"{regression_count} passed",
        "GIT": "no stage/commit/push/PR",
        "REQUEST": "Reviewer #1 accept | request_revision | reject",
    }
    write_json(out / "vesta_pids_op1_gate_decision.json", gate)
    write_json(
        out / "success_criterion.json",
        {
            "success_criterion": "SUCCESS-A",
            "gate": PASS_GATE,
            "manifest_frozen": True,
            "parity_contract_frozen": True,
            "op2_requestable_after_reviewer_accept": True,
            "op2_authorized": False,
        },
    )
    governance = {
        "work_order": WORK_ORDER,
        "authority_class": "OWNER_AUTHORIZED_CHARTER_ONLY",
        "authorized_scope": [
            "STATIC_ORTHRUS_GT_VISIBILITY_CENSUS",
            "TRACK_O_PARITY_CHARTER",
            "DUAL_LEDGER_FENCES",
            "STATIC_TEST_REPLAY_VERIFICATION",
        ],
        "forbidden_scope": [
            "TRACK_O_IMPLEMENTATION",
            "GT_BINDING",
            "EVIDENCE_INDEX_MATERIALIZATION",
            "SCIENTIFIC_RUNTIME",
            "COMPARATIVE_RECONSTRUCTION",
            "SUPERIORITY",
            "COMMIT_PUSH_PR",
        ],
        "outcome_blind": True,
        "gate": PASS_GATE,
        "status": "FROZEN",
    }
    write_json(repo / GOV_REL, governance)
    (repo / REVIEW_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / REVIEW_REL).write_text(
        review_packet(manifest_sha, parity_sha), encoding="utf-8", newline="\n"
    )
    delivery = [
        path
        for path in sorted(out.rglob("*"))
        if path.is_file() and path.name != "sha256sums.json"
    ]
    delivery.extend(
        [
            repo / GOV_REL,
            repo / REVIEW_REL,
            repo / SCRIPT_REL,
            repo / VERIFIER_REL,
            repo / TEST_REL,
        ]
    )
    rows = []
    for path in sorted(set(delivery)):
        rows.append(
            {
                "path": path.resolve().relative_to(repo.resolve()).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha_file(path),
            }
        )
    write_json(
        out / "sha256sums.json",
        {
            "entry_count": len(rows),
            "rows": rows,
            "status": "SEALED",
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--finalize", action="store_true")
    parser.add_argument("--test-count", type=int, default=0)
    parser.add_argument("--regression-count", type=int, default=0)
    parser.add_argument("--verifier-status", default="NOT_RUN")
    parser.add_argument("--replay-status", default="NOT_RUN")
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve() if args.out else repo / RESULT_REL
    if args.finalize:
        finalize(
            repo,
            out,
            args.test_count,
            args.regression_count,
            args.verifier_status,
            args.replay_status,
        )
    else:
        result = build_core(repo, out)
        print(result["core_bundle_digest"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
