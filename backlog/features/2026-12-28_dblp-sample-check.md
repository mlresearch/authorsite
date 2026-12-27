---
id: "2026-12-28_dblp-sample-check"
title: "Check a sample of the automatic DBLP outcomes by hand"
status: "Proposed"
priority: "High"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0002"]
owner: "Neil Lawrence"
dependencies: ["2026-12-28_dblp-resolver", "2026-12-28_dblp-review-evidence"]
tags:
- backlog
- dods
- identity
---

# Task: Check a sample of the automatic DBLP outcomes by hand

## Description

Review a random sample of what the DBLP rules decided, before any ID is published.

## Acceptance Criteria

- [ ] 100 automatic outcomes are sampled with a recorded seed, weighted towards splits and joins
- [ ] A person has judged each one
- [ ] The error rate for each rule is recorded in CIP-0002
- [ ] Any rule with too many errors is changed, or its cases are sent to review

## Implementation Notes

The judgements need a person. Decide what error rate is acceptable before looking at the results.

## Related

- CIP: 0002

## Progress Updates

### 2026-12-28
Task created with Proposed status when CIP-0002 was accepted.
