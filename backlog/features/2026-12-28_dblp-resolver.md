---
id: "2026-12-28_dblp-resolver"
title: "Resolve authors with DBLP evidence and found the ID registry again"
status: "Proposed"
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

- [ ] The order of authority is reviewer, DBLP, clustering, with a test for each disagreement
- [ ] A cluster with several DBLP people is split by paper
- [ ] Matches on ambiguous DBLP pages settle nothing
- [ ] The 0.8 coverage threshold has been tested by hiding known matches, and the error rate is recorded in CIP-0002
- [ ] DBLP attributions are marked with their source and never moved; a paper that DBLP moves later is reported as a conflict
- [ ] Each author record carries `external_ids`, and conflicting ORCIDs are all kept
- [ ] The hold-out check moves no ID, both for new volumes and for a newer DBLP snapshot
- [ ] The registry is founded again, and none of the 531 high clusters that hold papers of two or more DBLP people (CIP-0002; 408 of them have no paper on an ambiguous page) has a single ID unless a reviewer confirmed it

## Implementation Notes

Work on a copy of `authors.json.gz` until the results have been checked. Where to keep the registry (CIP-0001, open question 9) must be settled before any ID is published.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.
