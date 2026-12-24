---
id: "2026-12-24_stage-03-normalise"
title: "Stage 03: name normalisation"
status: "Proposed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-01-02-papers-authorships"]
tags:
- backlog
- dods
---

# Task: Stage 03: name normalisation

## Description

Implement `03_normalise.md`: Unicode and LaTeX tidying of names, reusing papersite's replacement table, and a normalised blocking key. Raw names stay in their published columns.

## Acceptance Criteria

- [ ] Every replacement has a regression case
- [ ] Raw `given`/`family` unchanged
- [ ] Report of names the tidying could not resolve

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
