---
id: "2026-12-28_dblp-resolver"
title: "Resolve authors with DBLP evidence and found the ID registry again"
status: "Completed"
priority: "High"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0002"]
owner: "Neil Lawrence"
dependencies: ["2026-12-28_dblp-fetch-match"]
tags:
- backlog
- dods
- identity
---

# Task: Resolve authors with DBLP evidence and found the ID registry again

## Description

Add the DBLP rules of CIP-0002 to `resolve_authors`, then discard the trial registry and found it again. No ID may be published before this is done.

## Acceptance Criteria

- [x] The order of authority is reviewer, DBLP, clustering, with a test for each disagreement
- [x] A cluster with several DBLP people is split by paper
- [x] Matches on ambiguous DBLP pages settle nothing
- [x] The 0.8 coverage threshold has been tested by hiding known matches, and the error rate is recorded in CIP-0002
- [x] DBLP attributions are marked with their source and never moved; a paper that DBLP moves later is reported as a conflict
- [x] Each author record carries `external_ids`, and conflicting ORCIDs are all kept
- [x] The hold-out check moves no ID, both for new volumes and for a newer DBLP snapshot
- [x] The registry is founded again, and none of the 531 high clusters that hold papers of two or more DBLP people (CIP-0002; 408 of them have no paper on an ambiguous page) has a single ID unless a reviewer confirmed it

## Implementation Notes

Work on a copy of `authors.json.gz` until the results have been checked. Where to keep the registry (CIP-0001, open question 9) must be settled before any ID is published.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.

Rules built on branch `cip0002-dblp-identity` in `_compute/dblp_rules.py`, called by `resolve_authors`, with a test for each rule in `tests/test_dblp_rules.py`. Tried on a copy of the study: the results are in CIP-0002. A full pass had become too slow because each new ID copied the set of IDs in use; it now takes seconds. The registry itself has not been founded again.

The amendment to CIP-0002 was accepted the same day and is built: `_compute/authorships.py` gives each authorship a permanent ID and `_compute/links.py` holds the links between author IDs. Merging adds a link and moves nothing. Tried on a copy, with the results in CIP-0002. The registry in the study still has the old layout, which stage 15 can no longer read, so it must be set aside before the stage is next run.

The registry was founded again with stages 04 and 15. It is identical to the trial, a re-run changes nothing, and no person holds papers of two DBLP people. The old registry is kept beside it as `authors.pre-dblp-2026-12-28.json.gz`, which git ignores. Still to settle before any ID is published: where to keep the registry (CIP-0001, open question 9).
