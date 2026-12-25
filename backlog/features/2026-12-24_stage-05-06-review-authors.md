---
id: "2026-12-24_stage-05-06-review-authors"
title: "Stages 05 and 06: review queue and decision store"
status: "Completed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-25"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-04-candidates"]
tags:
- backlog
- dods
---

# Task: Stages 05 and 06: review queue and decision store

## Description

Implement `05_clusters.md` (select the clusters a human should review, one row per cluster with its evidence) and `06_review.md` (referia review of those clusters, decisions in their own store). Settle the decision keying (CIP-0001 open question 2) and the privacy policy for decision records (open question 3) first. Author IDs move to stage 07 (`2026-12-25_stage-07-authors`).

## Acceptance Criteria

- [x] Decisions record basis (human), who, when and the evidence fingerprint
- [x] Changed-evidence decisions are flagged for re-review (`review_status: stale`)
- [x] Every ambiguous cluster and a seeded sample of medium clusters are queued
- [x] Stage chain passes `tests/test_dataflow_architecture.py`

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

Decisions are keyed by cluster id (the most specific name form) with an evidence fingerprint over forms, fits and papers. `decisions.yml` is committed; reviewers are recorded by handle.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

### 2026-12-25
Split into 05_clusters, 06_review and 07_authors. Stage 04 records now carry forms, fits, papers and top coauthors. The full run queues 451 clusters (246 ambiguous, 205 sampled medium at 5%); `decisions.yml` starts with 451 undecided rows. A hand-entered decision round-trips: it is stamped with the current fingerprint and date and reads `current`. Splitting a single-form homonym needs per-appearance decisions and is deferred.
