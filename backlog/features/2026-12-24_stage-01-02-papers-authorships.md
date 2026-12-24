---
id: "2026-12-24_stage-01-02-papers-authorships"
title: "Stages 01 and 02: papers and author/editor appearances"
status: "Ready"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-00-volumes", "2026-12-24_lynguine-nested-explode"]
tags:
- backlog
- dods
---

# Task: Stages 01 and 02: papers and author/editor appearances

## Description

Implement `01_papers.md` (explode volume→paper from the citeproc records) and `02_authorships.md` (explode paper→appearance with `role`, `position`, `given`, `family`, `edit`). Stage 02's output is the authoritative published record; no later stage writes it.

## Acceptance Criteria

- [ ] One row per paper with `id`, `volume`, `issued` year, `container-title`, `edit`
- [ ] One row per appearance, author order preserved, editors tagged by `role`
- [ ] Appearance count on three sample volumes matches the published pages
- [ ] Architecture test and an upstream-unchanged end-to-end check pass

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
