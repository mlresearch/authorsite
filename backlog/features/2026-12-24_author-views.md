---
id: "2026-12-24_author-views"
title: "Author pages as views on a separate output branch"
status: "Proposed"
priority: "Low"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-05-06-review-authors"]
tags:
- backlog
- dods
---

# Task: Author pages as views on a separate output branch

## Description

Generate author pages and indexes from the author, map and appearance stores, and publish them to a separate output branch so pipeline data and the generated site stay apart.

## Acceptance Criteria

- [ ] Pages regenerate from stores alone
- [ ] Output branch holds only generated site content
- [ ] Merged identities redirect to their successor

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
