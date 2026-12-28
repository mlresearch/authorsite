---
id: "2026-12-28_dblp-fetch-match"
title: "DBLP stages: fetch author signatures and match them to appearances"
status: "Completed"
priority: "High"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0002"]
owner: "Neil Lawrence"
dependencies: []
tags:
- backlog
- dods
- identity
---

# Task: DBLP stages: fetch author signatures and match them to appearances

## Description

Add the two access stages in CIP-0002: take DBLP's author signatures for every record with a `proceedings.mlr.press` page, then match them to our appearances.

## Acceptance Criteria

- [x] The snapshot records its source, release or retrieval date, and checksum; the data itself is gitignored
- [x] Each signature carries the DBLP person, any ORCID, and whether the person's page is marked as ambiguous
- [x] Papers match on volume and paper id, and authors on position and family name, with a unique name match on the paper as the fallback
- [x] Every match records how it was made, and unmatched papers are counted per volume
- [x] The match rate is close to the trial (29,945 papers; 122,402 of 122,683 author appearances on them)
- [x] Architecture tests pass

## Implementation Notes

The trial used one query to the public SPARQL service. Check the size of the persistent monthly release first, since it is better for repeatable runs. Send no email address or other personal detail in requests. These stages go before the author stage, so settle the new stage numbers here.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.

Completed on branch `cip0002-dblp-identity`: `13_dblp_fetch.md`, `14_dblp_match.md`, `_compute/dblp.py` and `tests/test_dblp.py`. The author stage is renamed `15_authors`, with no change to what it does; it was not run again. The results of the first full run and the choice of source are recorded in CIP-0002.
