---
id: "2026-12-25_stage-07-authors"
title: "Stage 13: stable author IDs"
status: "Completed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-27"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-05-06-review-authors"]
tags:
- backlog
- dods
---

# Task: Stage 13: stable author IDs

## Description

Implement `13_authors.md`: resolve review decisions from `06_review` plus high-confidence automatic clusters from `04_candidates` into stable author IDs, name variants, paper counts and co-author lists, and the appearance-to-author map.

## Acceptance Criteria

- [x] Every appearance maps to exactly one author ID (or is explicitly unresolved)
- [x] Adding a volume to the fixture leaves existing IDs and decisions unchanged
- [x] Stale decisions are reported, not silently applied

## Implementation Notes

Follow `tenets/dods/`. Stage 13 inherits `06_review.md`; it needs the cluster records from 04 at cluster grain, read-only.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-25
Task created on branch `cip0001-author-database`.

### 2026-12-25 (renumbered)
Renumbered from stage 10 to stage 13: stages 10 to 12 now hold the group records, group pages and group notes.

### 2026-12-27
Implemented on branch `cip0001-author-ids`: `13_authors.md`, `_compute/authors.py` and `tests/test_authors.py`. The stage inherits `06_review.md` and reads the `04_candidates` row as constants. Stage 04 now also writes each appearance's name form, place and normalised name; its clusters are unchanged. The registry and the appearance map share one store, `authors.json.gz`. Co-author lists move to stage 14.

Run on the full corpus: 70,622 authors hold 206,070 of 385,715 appearances, and each of the others has a reason. Incremental runs are tested on small fixtures in `tests/test_authors.py`. They were also checked once on the full corpus by holding back v340 onwards and then adding it: no existing ID moved. The end-to-end fixture that runs every stage through `save_flows` (CIP-0001, Testing Strategy) is still to be written. Whether to accept medium clusters, and where to keep the registry, are open questions 8 and 9 in CIP-0001.
