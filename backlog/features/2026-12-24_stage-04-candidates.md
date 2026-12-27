---
id: "2026-12-24_stage-04-candidates"
title: "Stage 04: candidate author clusters"
status: "Completed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-25"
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

- [x] Clusters cover every appearance
- [x] Thresholds live in parameters.yml
- [x] Cluster-size and ambiguity counts recorded in CIP-0001

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

### 2026-12-25
Implemented `04_candidates.md` and `_compute/candidates.py`. The stage inherits `03_normalise.md` at the same grain and runs `author_candidates` once through a `grain: corpus` PopulateButton listed in `execute:`. It writes one row to `_data/corpus/candidates.json.gz` (`index: Name`, `select: corpus`). The thresholds `min_shared_coauthors`, `editor_coauthors` and `homonym_min_papers` live in `_data/04_candidates/parameters.yml`. The full run covered all 385,715 appearances in 74,827 candidates: 70,632 high, 3,947 medium, 246 ambiguous and 2 unblocked. Rerunning after a change needs `referia run --refresh`.
