---
id: "2026-12-28_dblp-review-evidence"
title: "Show DBLP evidence in review and queue only what is left"
status: "Completed"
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

Show the DBLP person and ORCID of each paper in `14_review`, and queue only the clusters the rules in CIP-0002 leave over.

## Acceptance Criteria

- [x] The evidence panel shows the DBLP person and ORCID for each paper, with links
- [x] People DBLP lists under two names can be reviewed, likeliest first, and a decision can be undone
- [x] The queue leaves out clusters DBLP settles
- [x] The evidence fingerprint includes the DBLP evidence
- [x] Decisions already made are kept, and are restamped only where their earlier evidence is unchanged
- [x] Decisions that disagree with DBLP are listed

## Implementation Notes

Five decisions existed at acceptance, all `confirm`, and all agree with DBLP. Changing the fingerprint without restamping would mark them stale.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.

Built the review of people under two names on branch `cip0002-review-page`: stages `16_two_names`, `17_two_names_review` and `18_people`. There are 466: 279 share a co-author and have a name DBLP gives to nobody else, 35 share one but DBLP knows namesakes, 130 share none, 21 share none and have namesakes, and one pair is on the same paper. Tried in a browser on a copy: a decision links two IDs and clearing it restores them. The page also has a box for names that are wrong in the volume, for the volume corrections task.

Cluster review done on the same branch. DBLP's stages are now 05 and 06 and cluster review is 13 and 14, because the queue needs the matches. The queue went from 451 clusters to 312: 94 ambiguous and 213 medium that DBLP does not settle, and the five already decided, which are listed in `always_review`. Medium clusters are now all queued instead of a 5% sample. The five decisions were restamped after checking that their earlier evidence was unchanged, and 334 rows with no decision were removed from `decisions.yml`. No author ID or person changed. Decisions that disagree with DBLP are listed by `15_authors` as `dblp_disagrees`; there are none.

Fixed on the way: stages 15 and 18 read decisions through the review queue, so one would have been dropped without notice once its row left the queue. They now read the stored decisions.
