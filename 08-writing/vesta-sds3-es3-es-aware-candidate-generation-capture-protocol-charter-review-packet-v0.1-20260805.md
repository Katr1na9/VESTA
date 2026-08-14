# VESTA SDS.3-ES3 ES-aware Candidate Generation / Capture Protocol Charter — Review Packet v0.1

日期：2026-08-05  
提交：Codex → Cursor Reviewer #1  
工单：`vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-v0.1`

## 1. 审查结论

```text
SUCCESS_CRITERION = SUCCESS-A
SDS3_ES3_GATE = PASS_READY_FOR_ES4_GENERATOR
```

该 gate 只表示 ES-aware candidate generation 与未来 capture 的协议章程已经冻结、可供后续 ES4 工单使用。它不授权 ES4、不授权 U5 capture、不授权 stack freeze、authority/witness、SDS/SAT/CARD_SHRINK 或任何效果主张。

## 2. Entry pins

工单规定的 15 个只读入口锚点全部复验：

```text
PIN_COUNT = 15
MATCH = 15
MISMATCH = 0
STATUS = MATCH
```

完整逐项 expected/actual SHA-256 见 `pin_validation.json`。ES2、ES1、Q1、CS2、POSTRI-EXEC、POST-RI stack manifest、science contract 与 U4 raw 均未改字节。

## 3. 冻结对象

### 3.1 Generation-time schema

协议身份冻结为：

```text
protocol_id = VESTA-ES-AWARE-CANDIDATE-GENERATION-v1
version = 1.0.0
```

ES1 的 16 个 required fields 全部继承，并增加 `provenance_record_refs`。全部 17 字段必须在 generation time 写入。`candidate_id` 仅为指针，batch/protocol 共现不构成 rivalry。

旧 `VESTA-QCTRL-PUBLIC-TRACE-HYPOTHESIS-v1` 保持冻结，只作为 diagnostic/regression/incompleteness fixture；其 11 个 legacy candidates 未被重贴或提升为 ES-complete，也不得作为 ES-aware confirmatory denominator。

### 3.2 Field provenance and derivation

17/17 字段均具有逐字段：

- allowed sealed sources；
- derivation function class；
- forbidden inference list；
- `INCOMPLETE_FAIL_CLOSED` 行为。

`slot_kind` / `slot_identity` 只能来自 sealed explanatory intent 或 sealed structural annotation；event ordinal 本身不提供 slot authority。`EXACTLY_ONE` / `AT_MOST_ONE` 必须有显式 sealed basis。joint truth 与 relation targets 不可由 batch identity 推断。所有 source pointers 仅能指向 sealed public bytes。

禁止从 SAT、channel applicability、CARD_SHRINK、authority/witness、GT、attack label、evaluator oracle 或 future shrink foresight 推断语义字段。

### 3.3 Future capture authority

未来 confirmatory ES-aware capture 必须遵守：

```text
DECLARED_GOVERNANCE_TIMESTAMPS_PRIMARY
T0 stack/protocol freeze < T1 capture-protocol freeze < T2 capture < T3 seal
```

若 capture 发生在 ES-aware protocol freeze 之前，则对 confirmatory ES-aware claims 明确为 `FORBIDDEN`。未来 capture 还必须 pin generation protocol、ES1 schema、competition protocol、sensor/coverage/retention 与 block partition protocol。

### 3.4 Competition-set preconditions

ES3 不构造 competition sets。后续 `N_COMPETITION_SETS > 0` 至少要求两个 ES2-complete units 共享 scope、slot identity，并具有显式 rival-capable cardinality/joint-truth 语义。singleton set 禁止。零 complete units 与零 sets 都是诚实且有效的未来结果。

### 3.5 Anti-default / anti-shopping / anti-retrofit

以下已显式禁止：slot/cardinality/joint-truth/mutex silent defaults；为最大化未来 CARD_SHRINK 选择字段；用 ES2 incompleteness reason 伪造字段；把 shared batch 当 rivalry；U4 retrofit；ES-aware generation 前建设 authority；ES4 + stack freeze 前授权 U5。

## 4. 零物化与 claim preservation

```text
N_ES_AWARE_CANDIDATES_MATERIALIZED = 0
N_CAPTURES_PERFORMED = 0
N_EXPLANATION_UNITS_MATERIALIZED = 0
N_COMPETITION_SETS_MATERIALIZED = 0
N_U4_CANDIDATES_RELABELED = 0
ES4_GENERATOR_EXECUTED = false
U5_CAPTURE = false
```

冻结结论保持：

```text
ES2 = PASS_DIAGNOSTIC_INCOMPLETE_NO_DEFAULTS
      11/11 INCOMPLETE_FAIL_CLOSED; COMPLETE_UNIT=0; competition sets=0
CS2 = E_UNCLASSIFIABLE_FAIL_CLOSED; unresolved=11/11
POSTRI-EXEC = PASS_NO_CARD_SHRINK; SAT 11→11
```

ES3 不生成自然证据，不证明自然 competition 存在，不改变自然性天花板。

## 5. TDD、replay 与独立审计

TDD 顺序：

```text
RED   = 1 passed, 7 failed
        失败均由 ES3 issuer/auditor 尚不存在导致
GREEN = 8 passed
```

授权回归：

```text
CS1 + CS2 + ES1 + ES2 + ES3 = 40 passed
```

确定性验证：

```text
in-memory dual build = MATCH
isolated filesystem run1 files = 16
isolated filesystem run2 files = 16
SHA delta = 0
REPLAY = MATCH
```

独立 auditor 不导入 issuer：

```text
issuer_module_imported = false
checks = 94
passed = 94
failed = 0
status = MATCH
```

负测将 `N_CAPTURES_PERFORMED` 篡改为 1 时，auditor 必须并已在单测中返回 `MISMATCH`。

## 6. 交付物与 SHA

完整逐文件 byte count 与 SHA-256 收录在：

`09-experiments/results/VESTA_SDS3_ES3_ES_AWARE_CANDIDATE_GENERATION_CAPTURE_PROTOCOL_CHARTER_v0.1/sha256sums.json`

该清单覆盖 governance、issuer、独立 auditor、测试、审查包及全部结果 JSON；最终复验要求为 0 mismatch。

## 7. 非声称与后续门

本结果不声称或授权：ES4 implementation、ES-aware stack freeze、U5 capture/isolation/confirmatory EXEC、authority/witness、U4 retrofit、R1.3、R3.0、C3、superiority、commit/push/PR。

合法下一步仅为 Owner 另发 ES4 generator 工单。即使未来 ES4 verifier-ready，也必须先由新工单冻结 ES-aware stack；只有该 stack freeze 被接受后，才可另请 U5 held-out capture。

## 8. Decision block

```text
WORK_ORDER: vesta-sds3-es3-es-aware-candidate-generation-capture-protocol-charter-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ES2_PINNED: true
ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED: true
CS2_E_PRESERVED: true
EXEC_NARROW_NEGATIVE_PRESERVED: true
ES_AWARE_CANDIDATE_SCHEMA_FROZEN: true
FIELD_PROVENANCE_RULES_FROZEN: true
CAPTURE_PROTOCOL_EXTENSIONS_FROZEN: true
ANTI_SILENT_DEFAULT_EXPLICIT: true
ANTI_SHRINK_SHOPPING_EXPLICIT: true
ZERO_COMPLETE_UNITS_HONESTY_EXPLICIT: true
N_ES_AWARE_CANDIDATES_MATERIALIZED: 0
N_CAPTURES_PERFORMED: 0
N_EXPLANATION_UNITS_MATERIALIZED: 0
N_COMPETITION_SETS_MATERIALIZED: 0
N_U4_CANDIDATES_RELABELED: 0
ES4_GENERATOR_EXECUTED: false
AUTHORITY_WITNESS_BUILT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
SDS3_ES3_GATE: PASS_READY_FOR_ES4_GENERATOR
ES4_AUTHORIZED_BY_THIS_RESULT: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```

完成后停在 Reviewer #1 审查，不启动 ES4 或 U5。
