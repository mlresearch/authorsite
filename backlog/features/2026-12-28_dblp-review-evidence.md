---
id: "2026-12-28_dblp-review-evidence"
title: "Show DBLP evidence in review and queue only what is left"
status: "In Progress"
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
- [x] People DBLP lists under two names can be reviewed, likeliest first, and a decision can be undone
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

Built the review of people under two names on branch `cip0002-review-page`: stages `16_two_names`, `17_two_names_review` and `18_people`. There are 466: 279 share a co-author and have a name DBLP gives to nobody else, 35 share one but DBLP knows namesakes, 130 share none, 21 share none and have namesakes, and one pair is on the same paper. Tried in a browser on a copy: a decision links two IDs and clearing it restores them. The changes to `06_review` are still to do. The page also has a box for names that are wrong in the volume, for the volume corrections task.
