# VESTA-E.3A Per-Arm Resource Instrumentation — Review Packet

Date: 2026-08-03  
Status: **SUCCESS-A**

The protocol was hash-frozen before the first formal timing. Each public arm ran in a fresh process after one unrecorded warm-up, followed by three measured repetitions in explicitly warm-filesystem mode. Privileged OS cache dropping was unavailable, so no cold-cache claim is made.

| Arm | median wall s | median peak RSS bytes | median bytes scanned | median certificate bytes |
|---|---:|---:|---:|---:|
| A0 | 0.116580 | 22319104 | 7105 | 0 |
| A1 | 0.339999 | 115941376 | 23215804 | 0 |
| A2 | 1.150524 | 336531456 | 78625682 | 0 |
| A3 | 1.146212 | 336613376 | 78625682 | 0 |
| A4 | 2.102504 | 648892416 | 157251364 | 544 |
| M0 | 0.139895 | 28585984 | 2630952 | 0 |
| M1 | 0.142400 | 26984448 | 2630952 | 0 |
| M2 | 0.140243 | 32133120 | 2630952 | 0 |
| M3 | 0.176796 | 31645696 | 2630952 | 1174 |

All 27 measured semantic outputs match their E.2 sealed hashes. Query, certification, verification, and total E2E costs remain physically separated. These descriptive measurements do not authorize an efficiency or scientific-validity ranking.

Validation: lint PASS; replay MATCH; combined regression 61 tests passed. E.2 packet and SHA manifest remain unchanged.

```text
WORK_ORDER: vesta-e3a-cost-instrumentation-v0.1
SUCCESS_CRITERION: SUCCESS-A
E2_REWRITE: false
SEMANTICS_UNCHANGED: true
SUPERIORITY_AUTHORIZED: false
REQUEST: Reviewer #1 accept | request_revision | reject
```
