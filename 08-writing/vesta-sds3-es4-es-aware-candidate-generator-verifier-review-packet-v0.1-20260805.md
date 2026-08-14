# VESTA SDS.3-ES4 ES-aware Candidate Generator + Independent Verifier — Review Packet v0.1

日期：2026-08-05  
提交：Codex → Cursor Reviewer #1  
工单：`vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1`

## 1. 审查结论

```text
SUCCESS_CRITERION = SUCCESS-A
SDS3_ES4_GATE = PASS_READY_FOR_ES_AWARE_STACK_FREEZE
```

该 gate 仅表示 ES-aware generator、严格 ES2 compiler path、ES1 relation/set materializer 与独立 verifier 已达到机制级正确性和诚实性要求。它只使新的 stack-freeze 工单“可请求”，不执行或授权 stack freeze、U5 capture、authority/witness 或自然效果实验。

## 2. Entry pin validation

工单规定的 24 个只读入口锚点全部复验：

```text
PIN_COUNT = 24
MATCH = 24
MISMATCH = 0
STATUS = MATCH
```

逐项 expected/actual SHA-256 见 `pin_validation.json`。ES3、ES2、ES1、CS2、POSTRI-EXEC、CIM、U4 raw、POST-RI stack 与 science contract 均未改写。

## 3. Generator 与 compiler path

实现协议：

```text
protocol_id = VESTA-ES-AWARE-CANDIDATE-GENERATION-v1
version = 1.0.0
```

Generator 只消费 governance 中预先 sealed 的 mechanism fixtures、公开 event bytes 和显式 sealed annotations。完整候选具有 ES3 的 17 个 required fields，并附：

- `provenance_record_refs`；
- 逐字段 `field_provenance_record_refs`；
- sealed public raw SHA/event ordinal；
- deterministic candidate/unit identity；
- outcome-blind canonical semantic signature。

编译路径在运行时先核对 ES2 compiler SHA，再调用已 pin 的 ES2 `adjudicate_candidate` 与 `construct_competition_sets`。ES2 字节未修改，缺字段、非法声明、silent default 和不合法 scope/pointer 规则均未弱化。

## 4. Fixture battery

Fixtures 仅为 `MECHANISM_DIAGNOSTIC_NOT_NATURAL_CONFIRMATORY_EFFECT`。

```text
F1 = PASS_COMPLETE_NONCOMPETITIVE
F2 = PASS_TWO_RIVALS_ONE_SET
F3 = PASS_INCOMPLETE_FAIL_CLOSED
F4 = PASS_SILENT_DEFAULT_REFUSED
F5 = PASS_NONPUBLIC_POINTER_FAIL_CLOSED
F6 = PASS_HONEST_ZERO_INPUT
```

物化计数：

```text
N_FIXTURE_INPUTS = 6
N_FIXTURE_COMPLETE_CANDIDATES = 3
N_FIXTURE_COMPLETE_UNITS = 3
N_FIXTURE_INCOMPLETENESS_RECORDS = 3
N_FIXTURE_INTER_UNIT_RELATIONS = 1
N_FIXTURE_COMPETITION_SETS = 1
F2_SET_MEMBERS = 2
```

F1 为 `NONE_NONCOMPETITIVE / UNCONSTRAINED / INDEPENDENT_OF`，不进入 set。F2A/F2B 使用同一 sealed slot/scope、显式 `AT_MOST_ONE` 与 `MUTUALLY_EXCLUSIVE_WITH`，生成且仅生成一个两成员 competition set。

F3 缺 `slot_kind`，输出 `INCOMPLETE_FAIL_CLOSED`。F4 尝试 silent `EXACTLY_ONE`/mutex default，被 `REJECTED_INVALID`；默认值实际使用数为 0。F5 使用 nonpublic pointer，fail-closed。F6 零输入产生零候选、零 unit、零 set。

## 5. U4 legacy anti-retrofit diagnostic

```text
N_U4_LEGACY_INPUTS = 11
INCOMPLETE_FAIL_CLOSED = 11
N_U4_LEGACY_COMPLETE_UNITS = 0
HIDDEN_DROPS = 0
U4_CANDIDATE_RELABEL_PERFORMED = false
U4_LEGACY_RETROFIT_REFUSED = true
```

旧 QCTRL candidates 没有 sealed ES annotations，ES4 没有从 event ordinal、batch ID 或 ES2 incompleteness reason 发明 slot/cardinality/joint-truth/mutex。

## 6. Provenance、drop 与 default audit

```text
FIELD_PROVENANCE_ROWS = 51
FIELD_PROVENANCE_RECOMPUTE_MATCH = true
FIELD_PROVENANCE_MISMATCH = 0
SILENT_DEFAULTS = 0
SILENT_DEFAULT_ATTEMPTS_REFUSED = 1
HIDDEN_CANDIDATE_DROPS = 0
HIDDEN_RELATION_DROPS = 0
HIDDEN_SET_DROPS = 0
```

独立 verifier 从 governance、sealed fixture bytes 和 annotations 重算 candidate/unit identity、source pointer、17 字段来源、semantic signature、relation 与 competition-set membership；不导入 generator。

```text
generator_module_imported = false
VERIFIER_CHECKS = 85
VERIFIER_PASS = 85
VERIFIER_FAIL = 0
VERIFIER_STATUS = PASS
```

负测篡改首个候选的 `provenance_record_refs` 后，verifier 返回 `FAIL`。

## 7. TDD、回归与 replay

```text
TDD_RED = 1 passed, 9 failed
          failures = missing ES4 generator/verifier
TDD_GREEN = 10 passed
AUTHORIZED_REGRESSION = 50 passed
REGRESSION_SCOPE = CS1 + CS2 + ES1 + ES2 + ES3 + ES4
```

跨进程双 replay：

```text
RUN1_FILES = 20
RUN2_FILES = 20
SHA_DELTA = 0
FIXTURE_DIGEST_RUN1 = 9e0ee886736718c90848d5f22ecee457e9b86acf12b0aa3b459201d3328ca156
FIXTURE_DIGEST_RUN2 = 9e0ee886736718c90848d5f22ecee457e9b86acf12b0aa3b459201d3328ca156
RUN1_INDEPENDENT_VERIFIER = PASS 85/85
RUN2_INDEPENDENT_VERIFIER = PASS 85/85
REPLAY = MATCH
```

## 8. Claim immutability 与自然性天花板

以下保持不变：

```text
ES3 = PASS_READY_FOR_ES4_GENERATOR
ES2 legacy diagnostic = 11/11 INCOMPLETE_FAIL_CLOSED; 0 complete
CS2 = E_UNCLASSIFIABLE_FAIL_CLOSED
POSTRI-EXEC = PASS_NO_CARD_SHRINK; SAT 11→11
```

Fixture positives 只证明机制能在 sealed rivalry semantics 已存在时正确构造 set；不构成自然 competition、自然 CARD_SHRINK 或 confirmatory effect。U4 不作为 ES-aware effect denominator。

## 9. SHA 与交付

治理、generator、独立 verifier、测试、审查包及全部结果文件的 byte count 和 SHA-256 收录在：

`09-experiments/results/VESTA_SDS3_ES4_ES_AWARE_CANDIDATE_GENERATOR_VERIFIER_v0.1/sha256sums.json`

最终复验要求：全部条目 MATCH，mismatch=0。

## 10. Decision block

```text
WORK_ORDER: vesta-sds3-es4-es-aware-candidate-generator-verifier-v0.1
SYSTEM_NAME: VESTA
SUCCESS_CRITERION: SUCCESS-A
ES3_PINNED: true
ES2_PINNED: true
ES1_PINNED: true
GENERATOR_IMPLEMENTED: true
VERIFIER_IMPLEMENTED: true
FIELD_PROVENANCE_RECOMPUTE_MATCH: true
SILENT_DEFAULTS: 0
HIDDEN_CANDIDATE_DROPS: 0
HIDDEN_RELATION_DROPS: 0
HIDDEN_SET_DROPS: 0
N_FIXTURE_COMPLETE_UNITS: 3
N_FIXTURE_COMPETITION_SETS: 1
N_U4_LEGACY_COMPLETE_UNITS: 0
U4_LEGACY_RETROFIT_REFUSED: true
ES2_DIAGNOSTIC_INCOMPLETE_PRESERVED: true
CS2_E_PRESERVED: true
EXEC_NARROW_NEGATIVE_PRESERVED: true
SDS3_ES4_GATE: PASS_READY_FOR_ES_AWARE_STACK_FREEZE
STACK_FREEZE_REQUESTABLE: true
STACK_FREEZE_AUTHORIZED_BY_THIS_RESULT: false
U5_CAPTURE_AUTHORIZED_BY_THIS_RESULT: false
AUTHORITY_WITNESS_AUTHORIZED_BY_THIS_RESULT: false
SDS_ENGINE_RUN: false
SAT_SETS_RESCORED: false
CARD_SHRINK_SCORED: false
R13_AUTHORIZED_BY_THIS_RESULT: false
R30_AUTHORIZED_BY_THIS_RESULT: false
SUPERIORITY_AUTHORIZED: false
SDS_ENGINE_FROZEN: true
STACK_UNCHANGED: true
UPLOAD: Reviewer #1 accept | request_revision | reject
REQUEST: Reviewer #1 accept | request_revision | reject
```

## 11. 明确未执行

未执行：ES-aware stack freeze、U5 capture/isolation/confirmatory EXEC、authority/witness、ORTHRUS reconstruction A/B、SDS/SAT/CARD_SHRINK natural-effect run、R1.3、R3.0、C3、superiority、commit/push/PR。

提交后停在 Reviewer #1 审查。
