# VESTA-PIDS-HI4 Baseline Fidelity / Fair-Comparator Bifurcation Charter Review Packet

## 1. Work-order identity and authorization

`vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1`; charter-only authority; canonical target `CADETS_E3`.

## 2. Immutable Claim Ledger

HI3A-v0.1 accepted failure, HI3A-R1 success, HI3R semantic blocker, and parked U5 conclusions remain immutable.

## 3. HI1/HI2/HI3/HI3A-v0.1/HI3A-R1/HI3R/U5 pins

All direct pins and 59/64/53/45/33-entry sealed manifests MATCH with zero missing and zero mismatch.

## 4. Official ORTHRUS Ground Truth dependency evidence

E1: evaluator before tracing; E2: node evaluation reads GT before seal; E3: depimpact reads GT inside reconstruction. Source hashes match HI3R.

## 5. Why environment wrapping is insufficient

Delaying, removing, or replacing these official dependency points changes reconstruction semantics; it is a semantic change, not an environment wrapper.

## 6. Track N identity and native-fidelity purpose

Track N is `ORTHRUS-NATIVE-FIDELITY`, the official pinned ORTHRUS path, for faithful native reproduction only.

## 7. Track N Ground Truth role and claim ceiling

GT is reconstruction-visible as official. Claim ceiling: native fidelity and descriptive baseline only.

## 8. Track N fair-comparison ineligibility

Track N is not fair VESTA A/B eligible because reconstruction-visible GT creates information asymmetry.

## 9. Track F independent system identity

Track F is `ORTHRUS-DERIVED-GT-BLIND-COMPARATOR`, a new non-official system identity; it must never be called bare or official ORTHRUS.

## 10. Track F Ground-Truth-blind visibility contract

GT is evaluator-only after native/shared output seal; no attack labels or evaluator outputs enter reconstruction.

## 11. Track F semantic-divergence requirements

A future implementation must register exact replacements for all three official GT dependencies and disclose semantic divergence.

## 12. Track F future fair-comparison prerequisites

Implementation/freeze, integration, visibility and budget parity, held-out benchmark charter, and held-out execution are all required.

## 13. VESTA future visibility restatement

VESTA remains unimplemented here and uses evaluator-only GT after output seal.

## 14. Comparator eligibility matrix

Track N: descriptive yes/fair A-B no. Track F: fair A-B only after future gates. VESTA: not implemented.

## 15. Object-separation extension

OfficialNativeSystemState, DerivedGTBlindComparatorState, VESTAReconstructionState, and GroundTruthEvaluation are distinct objects.

## 16. HT1 dependency resequencing

HT1 no longer depends on Track N execution or metrics; it depends on Track F identity/visibility contracts and HI1 object separation.

## 17. Future work-order registry

HI4N, HI4F, and HT1 are separately requestable on SUCCESS-A. HM1/HB/superiority/U6/Authority/R1.3/R3.0 remain fenced.

## 18. Requestability versus authorization

HI4N, HI4F, and HT1 are requestable but not authorized. Owner must issue separate authority.

## 19. No-execution/no-patch/no-implementation evidence

Native runs=0; source/semantic patches=0; Track F/VESTA/HT1 implementations=0; metrics and comparisons=0; GT dataset content reads=0.

## 20. Independent verifier/replay/TDD/regression/lint

Independent verification is isolated from compiler/runtime; canonical replay MATCH; 32 mandatory tests and authorized regressions PASS; antipattern lint PASS.

## 21. Explicit nonclaims

No ORTHRUS validity/performance conclusion; no fair A/B; no superiority; no HT1/Authority/U6 authorization; no U5 credit reuse.

## 22. Decision block

SUCCESS-A; `VESTA_PIDS_HI4_GATE=PASS_BASELINE_TRACKS_BIFURCATED_READY_FOR_SEPARATE_REQUESTS`.

OFFICIAL NATIVE-FIDELITY AND GT-BLIND FAIR-COMPARATOR TRACKS SUCCESSFULLY BIFURCATED — NO IMPLEMENTATION OR EXECUTION PERFORMED

## 23. SHA inventory

Canonical byte inventory is sealed in `sha256sums.json` (self-excluded); all generated JSON uses sorted-key canonical serialization.

```text
WORK_ORDER: vesta-pids-hi4-baseline-fidelity-fair-comparator-bifurcation-charter-v0.1
SUCCESS_CRITERION: SUCCESS-A
VESTA_PIDS_HI4_GATE: PASS_BASELINE_TRACKS_BIFURCATED_READY_FOR_SEPARATE_REQUESTS
TRACK_N_SYSTEM_ID: ORTHRUS-NATIVE-FIDELITY
TRACK_N_FAIR_VESTA_A_B_ELIGIBLE: false
TRACK_F_SYSTEM_ID: ORTHRUS-DERIVED-GT-BLIND-COMPARATOR
TRACK_F_IMPLEMENTED: false
TRACK_F_FAIR_VESTA_A_B_ELIGIBLE_NOW: false
HI4N_REQUESTABLE: true; AUTHORIZED: false
HI4F_REQUESTABLE: true; AUTHORIZED: false
HT1_REQUESTABLE: true; AUTHORIZED: false
FULL_NATIVE_PIPELINE_EXECUTED: false
GROUND_TRUTH_DATA_CONTENT_READ: false
COMPARATIVE_SUPERIORITY_RUN: false
GIT: no commit/push/PR
REQUEST: Reviewer #1 accept | request_revision | reject
```
