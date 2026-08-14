# VESTA

Curated scientific workspace for **VESTA** (provenance-aware attack-trace reconstruction / hypothesis competition), extracted from the Project05 research workspace.

This repository intentionally contains only VESTA-named sealed work products:

- review packets (`08-writing/`)
- experiment results & seals (`09-experiments/results/VESTA_*`)
- activation / freeze scripts & tests (`09-experiments/scripts|tests`)
- gate governance records (`09-experiments/governance/`)
- design specs & implementation plans (`docs/superpowers/`)

## Current scientific tip (2026-08-14)

| WO | Status |
|----|--------|
| AS1 | `SUCCESS-A` / `PASS_PROSPECTIVE_ANSWER_AND_PROJECTION_SEMANTICS_DESIGN_FROZEN` |
| VA3 design | Reviewer **SPEC CONFIRMED** (`VA3_AS1_HT2E_ANCHOR_ENVELOPE_ADAPTER_v0.1`) |
| VA3 execution | not sealed in this extract yet (Phase 0+) |
| MB4 | requestable only after VA3 `SUCCESS-A` |

Hard fences retained from the sealed arc:

- `SUPERIORITY_AUTHORIZED = false`
- no GT-chasing / fate-as-label
- no silent historical byte repair
- no stage/commit/push from sealed WO deliveries unless Owner authorizes

## Layout

```text
08-writing/                  review packets
09-experiments/
  results/VESTA_*/           sealed result directories
  scripts/vesta_*.py         generators / verifiers / finalize
  tests/test_vesta_*.py      regression + WO tests
  governance/gate2-vesta-*   gate records
docs/superpowers/
  specs/                     design freezes
  plans/                     implementation plans
```

## Large files

Files over GitHub's soft limit are tracked with **Git LFS** (notably the MU1R identity binding table).

## Provenance

Extracted from local `Project05-Zotero` dirty working tree without rewriting that repository's history. Path layout is preserved so sealed SHA pins and relative references remain auditable.

Source sibling research repo: https://github.com/Katr1na9/project05-zotero-research
