# VESTA-PIDS-HI4F ORTHRUS-Derived GT-Blind Comparator Mechanism Charter — Review Packet v0.1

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

使用冻结 stack `VESTA-HT2-HYPOTHESIS-COMPETITION-STACK-v1` / `7ffe3011c5da71bd44b5b00b2b527028fe66dd15475e7b0e7e0ede9811b99367`。top-level、slot、hypothesis 合计 51 个映射字段，accounted=100%，silent drops/defaults=0。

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
WORK_ORDER: vesta-pids-hi4f-orthrus-derived-gt-blind-comparator-mechanism-charter-v0.1
SUCCESS_CRITERION: SUCCESS-A
TRACK_ID: F
TRACK_F_SYSTEM_ID: ORTHRUS-DERIVED-GT-BLIND-COMPARATOR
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
VESTA_PIDS_HI4F_GATE: PASS_TRACK_F_GT_BLIND_MECHANISM_CHARTER_FROZEN_READY_FOR_IMPLEMENTATION_REQUEST
HI4F_IMPLEMENTATION_REQUESTABLE: true
HI4F_IMPLEMENTATION_AUTHORIZED_BY_THIS_RESULT: false
REQUEST: Reviewer #1 accept | request_revision | reject
```

完整机器可读 decision block：`vesta_pids_hi4f_gate_decision.json`。

## 31. SHA inventory

治理文件 SHA-256：`4afcf754cf7842a5207919421ac1d169a515588581c370dcb6bd83b073945c7a`。完整清单见 `sha256sums.json`（self-excluded）；关键 SHA 在完成回传中列出。
