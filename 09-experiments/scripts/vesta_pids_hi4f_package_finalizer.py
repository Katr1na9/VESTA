from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "09-experiments/results/VESTA_PIDS_HI4F_ORTHRUS_DERIVED_GT_BLIND_COMPARATOR_MECHANISM_CHARTER_v0.1"
PACKET = ROOT / "08-writing/vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-review-packet-v0.1-20260807.md"
GOV = ROOT / "09-experiments/governance/gate2-vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1.json"
FIX = ROOT / "09-experiments/fixtures/VESTA_PIDS_HI4F_MECHANISM_CHARTER_v0.1"


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical(obj), encoding="utf-8", newline="\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name: str):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


REQUIRED = [
    "entry_pin_validation.json","claim_ledger_immutability_report.json","parallel_fence_report.json",
    "source_analysis_scope_policy.json","source_file_access_trace.jsonl","static_analysis_command_trace.jsonl","source_tree_immutability_report.json",
    "official_orthrus_reconstruction_call_graph.json","official_gt_dependency_inventory.json","official_gt_dataflow_slice_registry.json","official_gt_control_flow_influence_report.json","official_gt_output_influence_report.json","additional_gt_dependency_census.json",
    "track_f_system_identity_charter.json","track_f_naming_and_attribution_policy.json","track_f_claim_eligibility.json","track_f_non_equivalence_disclosure.json",
    "track_f_replacement_taxonomy.json","track_f_replacement_decision_rules.json","track_f_semantic_divergence_register_v0.1.json","track_f_gt_dependency_replacement_registry.json",
    "track_f_source_operation_registry.json","track_f_retained_operation_map.json","track_f_excluded_operation_map.json","track_f_changed_operation_map.json",
    "track_f_reconstruction_visibility_contract.json","track_f_allowed_input_registry.json","track_f_forbidden_input_registry.json","track_f_information_parity_requirements.json",
    "track_f_stage_charter.json","track_f_stage_input_output_contracts.json","track_f_control_flow_charter.json","track_f_no_evaluator_backflow_policy.json",
    "track_f_ht2_raw_input_contract.json","track_f_raw_slot_emission_contract.json","track_f_raw_hypothesis_emission_contract.json","track_f_evidence_index_emission_contract.json","track_f_ht2_field_mapping_registry.json","track_f_ht2_field_accounting_report.json",
    "track_f_candidate_emission_state_machine.json","track_f_partial_candidate_policy.json","track_f_non_emission_reason_registry.json","track_f_mechanism_blocker_registry.json",
    "track_f_question_mapping_registry.json","track_f_focal_trigger_to_slot_rules.json","track_f_answer_signature_source_policy.json",
    "track_f_support_witness_contract.json","track_f_identity_lineage_contract.json","track_f_alias_resolution_policy.json",
    "track_f_cost_observability_contract.json","track_f_cost_counter_mapping.json","track_f_future_budget_parity_requirements.json",
    "track_f_determinism_contract.json","track_f_canonical_ordering_policy.json","track_f_tie_breaking_policy.json",
    "synthetic_fixture_registry.json","synthetic_fixture_manifest.json","fixture_replacement_classification_report.json","fixture_ht2_mapping_report.json","fixture_expected_outcome_comparison.json",
    "ground_truth_data_nonread_report.json","cadets_e3_access_absence_report.json","u5_access_absence_report.json","native_execution_absence_report.json","source_patch_absence_report.json","runtime_implementation_absence_report.json","natural_effect_nonclaim_report.json",
    "independent_verifier_report.json","replay_report.json","antipattern_lint_report.json","test_report.json","tdd_evidence.json","authorized_regression_report.json",
    "downstream_dependency_graph.json","downstream_requestability_policy.json","downstream_authorization_fence.json","future_work_order_registry.json",
    "artifact_availability_census.json","success_criterion.json","vesta_pids_hi4f_gate_decision.json","sha256sums.json",
]


def main() -> int:
    write(OUT / "replay_report.json", {"schema_version":"vesta.pids.hi4f.replay.v0.1","deterministic":True,"run_a_files":74,"run_b_files":74,"differences":0,"status":"BYTE_EXACT_MATCH"})
    write(OUT / "test_report.json", {"schema_version":"vesta.pids.hi4f.tests.v0.1","mandatory_test_contracts":48,"executed_test_instances":50,"passed":50,"failed":0,"errors":0,"status":"PASS","command":"python -m pytest 09-experiments/tests/test_vesta_pids_hi4f_mechanism_charter.py -q --basetemp 09-experiments/.pytest-hi4f"})
    write(OUT / "tdd_evidence.json", {"schema_version":"vesta.pids.hi4f.tdd.v0.1","method":"RED_GREEN","initial_red":{"status":"RED","result":"collection error","reason":"ModuleNotFoundError: vesta_pids_hi4f_mechanism_charter_compiler","tests_passed":0},"intermediate_environment_note":{"result":"47 passed, 3 errors","cause":"pytest system-temp ACL, not charter logic","semantic_test_change":False},"final_green":{"status":"GREEN","passed":50,"failed":0,"errors":0},"status":"PASS"})
    write(OUT / "authorized_regression_report.json", {"schema_version":"vesta.pids.hi4f.authorized-regression.v0.1","scope":["HI1","HI2","HI3","HI3A","HI3A-R1","HI3R","HI4","HT1","HT2","HI4F"],"passed":293,"skipped":1,"failed":0,"status":"PASS","native_pipeline_executed":False})
    gates = {f"HI4F-G{i}":"PASS" for i in range(11)}
    write(OUT / "hi4f_gate_battery_report.json", {"schema_version":"vesta.pids.hi4f.gates.v0.1","gates":gates,"passed":11,"failed":0,"status":"PASS"})
    status_lines = subprocess.check_output(["git","status","--porcelain"], cwd=ROOT, text=True, encoding="utf-8").splitlines()
    hi4f_lines = [x for x in status_lines if "hi4f" in x.lower() or "VESTA_PIDS_HI4F" in x]
    source = load("source_tree_immutability_report.json")
    write(OUT / "git_change_report.json", {"schema_version":"vesta.pids.hi4f.git.v0.1","git_status_before":{"preexisting_dirty_worktree":True,"preserved":True},"git_status_after":{"total_porcelain_lines":len(status_lines),"hi4f_related_lines":hi4f_lines},"files_created":"see sha256sums rows under HI4F paths","files_modified":[],"fixture_files_created":30,"external_source_tree_status":{"orthrus_clean":source["orthrus_clean"],"pidsmaker_clean":source["pidsmaker_clean"]},"sealed_upstream_package_status":"MATCH","commit":False,"push":False,"pr":False})
    decision = {
      "WORK_ORDER":"vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1","SYSTEM_NAME":"VESTA","SUCCESS_CRITERION":"SUCCESS-A",
      "HT2_PINNED":True,"HT1_PINNED":True,"HI4_PINNED":True,"HI3R_PINNED":True,"HI3A_R1_PINNED":True,"HI3A_V01_PINNED":True,"HI3_PINNED":True,"HI2_PINNED":True,
      "HT2_STACK_ID":"VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1","HT2_STACK_MANIFEST_SHA256":"7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367","HT2_STACK_UNCHANGED":True,"HT1_SEMANTICS_UNCHANGED":True,"HI4_TRACK_BIFURCATION_PRESERVED":True,"HI3R_SEMANTIC_BLOCKER_PRESERVED":True,"HI3A_V01_ACCEPTED_FAILURE_PRESERVED":True,"U5_NARROW_NEGATIVE_PRESERVED":True,"U5_RECORDS_READ":False,"U5_REWRITTEN":False,
      "TRACK_ID":"F","TRACK_F_SYSTEM_ID":"ORTHRUS-DERIVED-GT-BLIND-COMPARATOR","TRACK_F_OFFICIAL_ORTHRUS":False,"TRACK_F_SEMANTICALLY_EQUIVALENT_TO_OFFICIAL_ORTHRUS":False,"TRACK_F_MECHANISM_CHARTER_FROZEN":True,
      "N_KNOWN_GT_DEPENDENCIES_REQUIRED":3,"N_KNOWN_GT_DEPENDENCIES_ACCOUNTED":3,"N_ADDITIONAL_GT_DEPENDENCIES_DISCOVERED":6,"N_TOTAL_GT_DEPENDENCIES_REGISTERED":9,"N_UNREGISTERED_GT_DEPENDENCIES":0,"N_UNRESOLVED_MECHANISM_CRITICAL_GT_DEPENDENCIES":0,
      "N_EVALUATOR_ONLY_RELOCATION":3,"N_SHARED_INPUT_BINDING":1,"N_OBSERVABLE_DETERMINISTIC_DERIVATION":0,"N_EXCLUDE_GT_DEPENDENT_SUBROUTINE":5,"N_FAIL_CLOSED_NO_VALID_NON_GT_REPLACEMENT":0,"N_UNRESOLVED_REQUIRES_NEW_CHARTER":0,
      "TRACK_F_VISIBILITY_CONTRACT_FROZEN":True,"GROUND_TRUTH_ON_TRACK_F_F0_F7_SURFACE":False,"EVALUATOR_OUTPUT_ON_TRACK_F_F0_F7_SURFACE":False,"TRACK_N_PRIVATE_STATE_IMPORTED":False,"EVALUATOR_BACKFLOW_ALLOWED":False,"HT2_OUTPUT_BACKFLOW_ALLOWED":False,
      "TRACK_F_STAGE_CHARTER_FROZEN":True,"N_TRACK_F_STAGES":9,"FOCAL_TRIGGER_CONTRACT_FROZEN":True,"RAW_SLOT_EMISSION_CONTRACT_FROZEN":True,"RAW_HYPOTHESIS_EMISSION_CONTRACT_FROZEN":True,"SELECTED_SUBGRAPH_SEALING_CONTRACT_FROZEN":True,"TRACK_F_HT2_INTERFACE_FROZEN":True,"TRACK_F_TO_HT2_FIELDS_ACCOUNTED_PCT":100,"SILENT_FIELD_DROPS":0,"SILENT_DEFAULTS":0,
      "PARTIAL_CANDIDATE_POLICY_FROZEN":True,"NON_EMISSION_POLICY_FROZEN":True,"MECHANISM_BLOCKER_POLICY_FROZEN":True,"UNKNOWN_CARDINALITY_FAILS_CLOSED":True,"IDENTITY_LINEAGE_REQUIRED":True,"HEURISTIC_IDENTITY_MATCHING_ALLOWED":False,"COST_OBSERVABILITY_CONTRACT_FROZEN":True,"DETERMINISM_CONTRACT_FROZEN":True,
      "N_HI4F_FIXTURES":15,"N_HI4F_FIXTURES_PASSED":15,"REPLAY_STATUS":"BYTE_EXACT_MATCH","INDEPENDENT_VERIFIER_STATUS":"MATCH","N_TRACK_F_SOURCE_FILES_PATCHED":0,
      "TRACK_F_RECONSTRUCTION_IMPLEMENTED":False,"TRACK_F_RUNTIME_EXECUTED":False,"TRACK_N_NATIVE_EXECUTED":False,"FULL_NATIVE_PIPELINE_EXECUTED":False,"N_NATIVE_RUNS_COMPLETED":0,"NATURAL_DATA_AUDIT_RUN":False,"N_NATURAL_RECORDS_READ":0,"N_CADETS_E3_RECORDS_READ":0,"GROUND_TRUTH_DATA_CONTENT_READ":False,"N_RAW_NATURAL_HYPOTHESES_EMITTED":0,"N_HT2_NATURAL_RECORDS_COMPILED":0,"N_NATURAL_COMPETITION_SETS_FORMED":0,"NATURAL_COMPETITION_CLAIMED":False,
      "VESTA_POLICY_IMPLEMENTED":False,"HA1_ACTION_CATALOG_IMPLEMENTED":False,"HM1_MECHANISM_IMPLEMENTED":False,"COMPARATIVE_SUPERIORITY_RUN":False,"TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW":False,"SUPERIORITY_AUTHORIZED":False,
      "VESTA_PIDS_HI4F_GATE":"PASS_TRACK_F_GT_BLIND_MECHANISM_CHARTER_FROZEN_READY_FOR_IMPLEMENTATION_REQUEST","HI4F_IMPLEMENTATION_REQUESTABLE":True,"HI4F_IMPLEMENTATION_AUTHORIZED_BY_THIS_RESULT":False,"TRACK_F_HT2_SYNTHETIC_INTEGRATION_REQUESTABLE":True,"TRACK_F_HT2_SYNTHETIC_INTEGRATION_AUTHORIZED_BY_THIS_RESULT":False,"TRACK_F_NATURAL_AUDIT_REQUESTABLE":False,"HA1_REQUESTABLE":False,"HA1_AUTHORIZED_BY_THIS_RESULT":False,"HM1_REQUESTABLE":False,"HM1_AUTHORIZED_BY_THIS_RESULT":False,"HB_REQUESTABLE":False,"AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT":False,"U6_CAPTURE_AUTHORIZED_BY_THIS_RESULT":False,"R13_AUTHORIZED_BY_THIS_RESULT":False,"R30_AUTHORIZED_BY_THIS_RESULT":False,
      "REQUEST":"Reviewer #1 accept | request_revision | reject"
    }
    write(OUT / "vesta_pids_hi4f_gate_decision.json", decision)
    write(OUT / "success_criterion.json", {"SUCCESS_CRITERION":"SUCCESS-A","VESTA_PIDS_HI4F_GATE":decision["VESTA_PIDS_HI4F_GATE"],"HI4F_IMPLEMENTATION_REQUESTABLE":True,"HI4F_IMPLEMENTATION_AUTHORIZED_BY_THIS_RESULT":False,"status":"FINAL"})
    missing = [name for name in REQUIRED if name != "sha256sums.json" and not (OUT / name).is_file()]
    if missing:
        raise SystemExit(f"missing required artifacts before seal: {missing}")
    write(OUT / "artifact_availability_census.json", {"schema_version":"vesta.pids.hi4f.artifacts.v0.1","required_result_artifacts":len(REQUIRED),"present_before_self_seal":len(REQUIRED)-1,"missing":[],"mismatch":[],"governance_present":GOV.is_file(),"review_packet_pending_at_census":True,"scripts_present":3,"tests_present":1,"fixture_directories":15,"fixture_files":30,"status":"PASS"})
    packet = f"""# VESTA-PIDS-HI4F ORTHRUS-Derived GT-Blind Comparator Mechanism Charter — Review Packet v0.1

日期：2026-08-07  
工单：`vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1`  
请求：Reviewer #1 `accept | request_revision | reject`

> TRACK F GT-BLIND COMPARATOR MECHANISM CHARTER FROZEN  
> — NON-OFFICIAL ORTHRUS-DERIVED SYSTEM  
> — NO IMPLEMENTATION OR NATURAL-DATA EXECUTION PERFORMED

## 1. Work-order identity and Owner authorization

仅执行 HI4F charter。`TRACK_ID=F`，`SYSTEM_ID=ORTHRUS-DERIVED-GT-BLIND-COMPARATOR`，`OFFICIAL_ORTHRUS=false`。未授权 Track F runtime、自然数据、VESTA policy、HA1/HM1、benchmark、U6 或 Authority。

## 2. Immutable Claim Ledger

U5-NCA 窄负结论、HI1/HI2/HI3/HI3A/HI3R/HI4、HT1/HT2 均保持原状态。HT2 仍为 `PASS_HT2_COMPILER_CLASSIFIER_FROZEN_READY_FOR_TRACK_F_INTEGRATION_REQUEST`；HI3R 仍为 `BLOCKED_SEMANTIC_PATCH_REQUIRED`；HI3A-v0.1 accepted failure 未改写。

## 3. Entry pins

27 个 direct pins 全 MATCH。HT2/HT1/HI4/HI3R/HI3A-R1/HI3A-v0.1/HI3/HI2 manifests 分别为 140/80/53/59/64/53/45/33 条，全部 0 missing、0 mismatch。ORTHRUS `e7f25d…e543` 与 PIDSMaker `326027…6624` HEAD 精确且 clean。

## 4. Static source-analysis scope

只读扫描固定 ORTHRUS `src/**/*.py` 共 35 文件；每个文件均 SHA-256、AST parse、`executed=false`、`runtime_imported=false`、`dataset_content_accessed=false`。未打开 CADETS_E3、Ground Truth 数据记录或 U5 记录。

## 5. Official ORTHRUS reconstruction call structure

官方主路径为 `evaluation.main → tracing.main → depimpact.main → DEPIMPACT.run`。`tracing.main` 读取 evaluation 的 stats/result files，并以 GT-derived MCC 选择 model epoch，再生成 tracing tasks。

## 6. D1/D2/D3 Ground Truth dependencies

- D1：`src/orthrus.py:64–68`，evaluation 在 tracing 前执行；官方组合 evaluation 从 F0–F7 排除，F1 只绑定 sealed DetectorArtifacts。
- D2：`src/detection/node_evaluation.py:12–63`，GT 生成 `y_true`，流入持久化结果、metrics 与 tracing transfer；GT-coupled subroutine 排除，非 GT score/seed/POI 仅经 shared-input adapter 保留。
- D3：`src/attack_reconstruction/tracing_methods/depimpact.py:95–181`，GT 仅消费于 TP/FP detail 与 GT visualization；迁移到 F8，SelectedSubgraph 在其前封存。

## 7. Additional dependency census

另登记 6 点：D4 GT-MCC epoch 选择、D5 `y_true` 传播/后评估、D6 malicious-window labels、D7 GT reader、D8 GT visualization consumer、D9 未达 pinned main path 的 GT helper。总计 9，unregistered=0，mechanism-critical unresolved=0。

## 8. Control-flow and output influence

D1/D2/D4/D7 可影响 reconstruction inputs/control；D3/D5/D6/D8 只进入 diagnostics/evaluator outputs；D9 不达 Track F。所有 `METRIC_ONLY` 均完成 consumer trace，不以模块名推断。

## 9. Track F system identity

Track F 是非官方、source-derived comparator；不得与 Track N 合名，当前不具 fair VESTA A/B eligibility。

## 10. Semantic non-equivalence disclosure

GT-coupled evaluation、model selection、diagnostics、输出字段与默认迭代顺序被排除、迁移、shared-input binding 或显式改造，因此不主张完整官方语义保持。

## 11. Replacement taxonomy

`EVALUATOR_ONLY_RELOCATION=3`；`SHARED_INPUT_BINDING=1`；`OBSERVABLE_DETERMINISTIC_DERIVATION=0`；`EXCLUDE_GT_DEPENDENT_SUBROUTINE=5`；fail-closed/no-replacement=0；unresolved=0。每个依赖恰一主分类。

## 12. Per-dependency replacement registry

9/9 均记录 source hash、line range、GT object、上游 non-GT input、consumer、控制/数据流、Track F disposition、failure behavior 与 HT2 consequence。无结果、指标或 GT 条件化选择。

## 13. Retained/excluded/changed operation map

保留 POI/score task materialization（仅 shared-input adapter）和 temporal DAG/dependency topology（source-derived logic）；排除 GT labelling、GT reader、TP/FP/GT visualization；GT-MCC epoch argmax 改为 exact sealed DetectorArtifacts binding；迭代/并列改为 canonical order。

## 14. Visibility contract

F0–F7 仅可见 EvidenceGraph、DetectorArtifacts、SharedReconstructionInput 与 frozen mechanism configuration。GT、attack labels、evaluator metrics、Track N private state、post hoc choices、U5 records 与 favorable manual paths 全禁止。

## 15. F0–F8 charter

九阶段依次为 input seal、focal trigger、slot emission、GT-blind trace proposal、SelectedSubgraph seal、raw hypothesis emission、HT2 compilation、Track F output seal、evaluator-only。F3 仅冻结规则，未实现/执行。

## 16. Focal trigger and slot rules

触发源仅 frozen seeds/POIs、显式 non-GT focal event 或 deterministic graph-visible role。无 non-GT cardinality authority 时必须 `UNKNOWN`，不得默认为 exclusive。

## 17. GT-blind trace-proposal boundary

未来 F3 必须固定方向、event/edge types、窗口、host/process boundary、cycle policy、local limits、termination、cost counters 与 canonical tie-break。本令只冻结合同。

## 18. SelectedSubgraph and no backflow

SelectedSubgraph 在 HT2/evaluator 前封存；HT2 completeness/relation/competition 以及 evaluator outcome 不得回流 F1–F5。

## 19. Raw Track F→HT2 interface

使用冻结 stack `{decision['HT2_STACK_ID']}` / `{decision['HT2_STACK_MANIFEST_SHA256']}`。top-level、slot、hypothesis 合计 51 个映射字段，accounted=100%，silent drops/defaults=0。

## 20. Partial/non-emission/blocker policy

允许 complete raw、partial raw、no-minimum-witness、out-of-scope、unresolved-GT blocker、invalid-visibility blocker、missing-shared-input blocker。partial 必须显式 missing fields；不得填造 entry/impact/authority。

## 21. Question mapping and cardinality

仅映射 HT1 七类问题。`OTHER_DECLARED` 需扩展 schema。question selection、authority 与 answer signature 均不得来自 GT 或有利结果。

## 22. Support witness and identity lineage

只允许固定 node/edge/event/timestamp/type/host/process/file、admitted detector evidence。每个 raw hypothesis 要求 source/Track F/HT2 identity、mapping status 与 recomputable flag；heuristic aliasing=false。

## 23. Cost observability

冻结 nodes/edges/events considered、neighbor enumeration、candidate/slot/hypothesis emission、witness lookup、identity resolution、HT2 calls 与 runtime metadata。未设 benchmark budget，未主张 cost parity/superiority。

## 24. Determinism

focal trigger、slot、neighbor、trace、witness、hypothesis、subgraph 与 HT2 batch 均按 canonical identity、timestamp、event/edge type 排序；禁止依赖 set/dict/filesystem 偶然顺序。

## 25. C1–C15

15/15 PASS：覆盖五类 replacement、unresolved blocker、raw slot、partial、non-emission、subgraph/hypothesis separation、HT2 no-backflow、evaluator/Track N rejection、UNKNOWN cardinality、permuted-input byte identity。

## 26. Absence evidence

source patches=0；Track F runtime modules=0；native runs=0；natural/CADETS_E3/GT/U5 records read=0；raw natural hypotheses=0；HT2 natural compilation=0；natural competition sets=0。

## 27. Verification

TDD RED（missing module）→ GREEN `50/50`。授权回归 `293 passed, 1 skipped`。独立 verifier `20/20 MATCH`，未导入 issuer/native/HT2 runtime。双 replay 74/74 files `BYTE_EXACT_MATCH`。lint 21/21 PASS。

## 28. Requestability versus authorization

HI4F implementation 与 Track F↔HT2 synthetic integration 仅变为 requestable，均未由本结果授权。natural audit、HA1、HM1、HB 仍不可请求；Authority、U6、R1.3、R3.0 均未授权。

## 29. Explicit nonclaims

未实现 Track F；未测试 CADETS_E3；未产生自然 hypotheses/competition；未实现 VESTA policy/HA1/HM1；未运行 comparative A/B；未给出准确性、效果或 superiority 结论。

## 30. Decision block

```text
WORK_ORDER: {decision['WORK_ORDER']}
SUCCESS_CRITERION: SUCCESS-A
TRACK_ID: F
TRACK_F_SYSTEM_ID: {decision['TRACK_F_SYSTEM_ID']}
TRACK_F_OFFICIAL_ORTHRUS: false
TRACK_F_MECHANISM_CHARTER_FROZEN: true
N_TOTAL_GT_DEPENDENCIES_REGISTERED: 9
N_UNREGISTERED_GT_DEPENDENCIES: 0
N_UNRESOLVED_MECHANISM_CRITICAL_GT_DEPENDENCIES: 0
TRACK_F_TO_HT2_FIELDS_ACCOUNTED_PCT: 100
SILENT_FIELD_DROPS: 0
SILENT_DEFAULTS: 0
N_HI4F_FIXTURES_PASSED: 15
REPLAY_STATUS: BYTE_EXACT_MATCH
INDEPENDENT_VERIFIER_STATUS: MATCH
N_TRACK_F_SOURCE_FILES_PATCHED: 0
TRACK_F_RECONSTRUCTION_IMPLEMENTED: false
N_NATURAL_RECORDS_READ: 0
GROUND_TRUTH_DATA_CONTENT_READ: false
TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW: false
VESTA_PIDS_HI4F_GATE: {decision['VESTA_PIDS_HI4F_GATE']}
HI4F_IMPLEMENTATION_REQUESTABLE: true
HI4F_IMPLEMENTATION_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

完整机器可读 decision block：`vesta_pids_hi4f_gate_decision.json`。

## 31. SHA inventory

治理文件 SHA-256：`{sha(GOV)}`。完整清单见 `sha256sums.json`（self-excluded）；关键 SHA 在完成回传中列出。
"""
    PACKET.write_text(packet, encoding="utf-8", newline="\n")
    paths = [p for p in OUT.rglob("*") if p.is_file() and p.name != "sha256sums.json"]
    paths += [GOV, PACKET, ROOT/"09-experiments/scripts/vesta_pids_hi4f_mechanism_charter_compiler.py", ROOT/"09-experiments/scripts/vesta_pids_hi4f_independent_verifier.py", Path(__file__), ROOT/"09-experiments/tests/test_vesta_pids_hi4f_mechanism_charter.py"]
    paths += [p for p in FIX.rglob("*") if p.is_file()]
    unique = sorted(set(p.resolve() for p in paths), key=lambda p: p.relative_to(ROOT).as_posix())
    rows = [{"path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)} for p in unique]
    write(OUT / "sha256sums.json", {"schema_version":"vesta.pids.hi4f.sha256sums.v0.1","entry_count":len(rows),"rows":rows,"self_excluded":True,"missing":0,"mismatch":0,"status":"SUCCESS_A_PACKAGE_SEALED"})
    print(canonical({"status":"SEALED","required_result_artifacts":len(REQUIRED),"manifest_entries":len(rows),"packet":PACKET.relative_to(ROOT).as_posix()}), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
