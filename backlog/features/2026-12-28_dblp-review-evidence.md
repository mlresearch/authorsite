---
id: "2026-12-28_dblp-review-evidence"
title: "Show DBLP evidence in review and queue only what is left"
status: "Proposed"
priority: "Medium"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0002"]
owner: "Neil Lawrence"
dependencies: ["2026-12-28_dblp-resolver"]
tags:
- backlog
- dods
- identity
---

# Task: Show DBLP evidence in review and queue only what is left

## Description

Show the DBLP person and ORCID of each paper in `06_review`, and queue only the clusters the rules in CIP-0002 leave over.

## Acceptance Criteria

- [ ] The evidence panel shows the DBLP person and ORCID for each paper, with links
- [ ] The queue leaves out clusters DBLP settles
- [ ] The evidence fingerprint includes the DBLP evidence
- [ ] Decisions already made are kept, and are restamped only where their earlier evidence is unchanged
- [ ] Decisions that disagree with DBLP are listed

## Implementation Notes

Five decisions existed at acceptance, all `confirm`, and all agree with DBLP. Changing the fingerprint without restamping would mark them stale.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.
