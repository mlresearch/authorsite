---
id: "2026-12-24_lynguine-nested-explode"
title: "Check lynguine explode for nested citeproc lists"
status: "In Progress"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "infrastructure"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_study-scaffold"]
tags:
- backlog
- dods
---

# Task: Check lynguine explode for nested citeproc lists

## Description

Before writing stages 01 and 02, confirm how lynguine explodes a list field into rows and carries parent columns through `explode.inherit`, and whether a list of mappings (`author: [{given, family}, ...]`) explodes directly or needs a compute step that returns rows. Record the answer in CIP-0001 open question 6.

## Acceptance Criteria

- [ ] A minimal two-stage fixture explodes volume→paper→appearance
- [ ] The answer and any lynguine gap are recorded in CIP-0001
- [ ] Any lynguine gap is raised in lawrennd/lynguine rather than worked around with a bridge script

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

The gap is in lynguine. Explode did not handle a list of keyless mappings: it could not add a source column, a per-parent position, or a composite key. This is now raised as lynguine CIP-0035 and implemented in [lawrennd/lynguine#142](https://github.com/lawrennd/lynguine/pull/142), using `explode.source`, `explode.position` and `explode.key`. The remaining work on this task is the authorsite fixture, plus recording the answer in CIP-0001 once the PR merges.
