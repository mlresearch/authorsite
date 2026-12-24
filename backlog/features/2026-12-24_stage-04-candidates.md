---
id: "2026-12-24_stage-04-candidates"
title: "Stage 04: candidate author clusters"
status: "Proposed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-03-normalise"]
tags:
- backlog
- dods
---

# Task: Stage 04: candidate author clusters

## Description

Implement `04_candidates.md`: block on the normalised key, score pairs on name compatibility and co-author overlap, and reduce to clusters with confidence bands via `column_args` into a `select:` output. Measure cluster sizes and the number of ambiguous clusters to answer CIP-0001 open questions 4 and 5.

## Acceptance Criteria

- [ ] Clusters cover every appearance
- [ ] Thresholds live in parameters.yml
- [ ] Cluster-size and ambiguity counts recorded in CIP-0001

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
