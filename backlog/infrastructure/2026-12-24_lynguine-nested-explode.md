---
id: "2026-12-24_lynguine-nested-explode"
title: "Check lynguine explode for nested citeproc lists"
status: "Completed"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-27"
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

- [x] A minimal two-stage fixture explodes volume→paper→appearance
- [x] The answer and any lynguine gap are recorded in CIP-0001
- [x] Any lynguine gap is raised in lawrennd/lynguine rather than worked around with a bridge script

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

The gap is in lynguine. Explode did not handle a list of keyless mappings: it could not add a source column, a per-parent position, or a composite key. This is now raised as lynguine CIP-0035 and implemented in [lawrennd/lynguine#142](https://github.com/lawrennd/lynguine/pull/142), using `explode.source`, `explode.position` and `explode.key`. The remaining work on this task is the authorsite fixture, plus recording the answer in CIP-0001 once the PR merges.

### 2026-12-27
Completed. lawrennd/lynguine#142 (CIP-0035) and lawrennd/lynguine#143 (CIP-0036, `payload_field`) are merged, and the answer is recorded in CIP-0001 open question 6. No separate fixture was written: stages `01_papers` and `02_authorships` do the volume→paper→appearance explode on the full corpus (40,725 papers, 385,715 appearances), and three volumes were spot-checked against the published pages (see the stages 01-02 task). The end-to-end fixture in the CIP-0001 testing strategy is still to be written; the stage 13 task needs it for its incremental test.
