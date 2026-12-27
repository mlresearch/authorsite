---
id: "2026-12-28_openalex-orcid-evidence"
title: "Add OpenAlex and ORCID as supporting evidence"
status: "Proposed"
priority: "Low"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0002"]
owner: "Neil Lawrence"
dependencies: ["2026-12-28_dblp-sample-check"]
tags:
- backlog
- dods
- identity
---

# Task: Add OpenAlex and ORCID as supporting evidence

## Description

For papers DBLP does not have, mostly from 2026, add OpenAlex authors and ORCIDs as evidence for reviewers. They never assign an ID.

## Acceptance Criteria

- [ ] Papers match on title, year and author list, and uncertain matches are left out
- [ ] OpenAlex authors and ORCIDs appear in the review evidence and in `external_ids`
- [ ] Nothing is assigned, joined or split on OpenAlex or ORCID evidence alone
- [ ] Disagreements between sources are flagged
- [ ] The API key is read from the environment and never committed

## Implementation Notes

Needs a free OpenAlex API key, which the maintainer creates. Check first how far DBLP has caught up with the 2026 volumes, since that may make this smaller.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.
