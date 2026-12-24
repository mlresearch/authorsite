---
id: "2026-12-24_stage-00-volumes"
title: "Stage 00: snapshot the volume list and fetch citeproc files"
status: "Ready"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_study-scaffold"]
tags:
- backlog
- dods
---

# Task: Stage 00: snapshot the volume list and fetch citeproc files

## Description

Implement `00_volumes.md`. Input is a read-only snapshot `volumes.yml` of https://proceedings.mlr.press/proceedings.yaml (volume, url, yaml, description). The stage fetches each volume's `citeproc.yaml` into `files/citeproc/` and writes status, bytes, sha256 and retrieval date to `volume_status.yml`. It never writes `volumes.yml`. Refreshing the snapshot itself is a deliberate, committed edit.

## Acceptance Criteria

- [ ] All listed volumes (353 on 2026-12-24) appear in `volume_status.yml`
- [ ] Failed fetches are recorded with a status, never skipped
- [ ] Re-running with unchanged sources leaves hashes unchanged
- [ ] Architecture test passes for the stage

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.
