---
id: "2026-12-25_stage-07-authors"
title: "Stage 13: stable author IDs"
status: "Proposed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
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

- [ ] Every appearance maps to exactly one author ID (or is explicitly unresolved)
- [ ] Adding a volume to the fixture leaves existing IDs and decisions unchanged
- [ ] Stale decisions are reported, not silently applied

## Implementation Notes

Follow `tenets/dods/`. Stage 13 inherits `06_review.md`; it needs the cluster records from 04 at cluster grain, read-only.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-25
Task created on branch `cip0001-author-database`.

### 2026-12-25 (renumbered)
Renumbered from stage 10 to stage 13: stages 10 to 12 now hold the group records, group pages and group notes.
