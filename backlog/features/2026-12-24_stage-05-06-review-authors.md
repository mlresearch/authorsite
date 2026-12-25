---
id: "2026-12-24_stage-05-06-review-authors"
title: "Stages 05 and 06: review decisions and stable author IDs"
status: "Proposed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-04-candidates"]
tags:
- backlog
- dods
---

# Task: Stages 05 and 06: review decisions and stable author IDs

## Description

Implement `05_review.md` (referia review of ambiguous clusters, decisions in their own store) and `06_authors.md` (stable author IDs and the appearance→author map). Settle the decision keying (CIP-0001 open question 2) and the privacy policy for decision records (open question 3) first.

## Acceptance Criteria

- [ ] Decisions record automatic/human, who, when, evidence
- [ ] Adding a volume to the fixture leaves existing IDs and decisions unchanged
- [ ] Changed-evidence decisions are flagged for re-review

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
