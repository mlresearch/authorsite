---
id: "2026-12-24_stage-00-volumes"
title: "Stage 00: snapshot the volume list and fetch citeproc files"
status: "Completed"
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

Implement `00_fetch.md`. Input is a read-only snapshot `volumes.yml` of https://proceedings.mlr.press/proceedings.yaml (volume, url, yaml, description). The stage fetches each volume's `citeproc.yaml` into `files/citeproc/` and writes status, bytes, sha256 and retrieval date to `volume_status.yml`. It never writes `volumes.yml`. Refreshing the snapshot itself is a deliberate, committed edit.

## Acceptance Criteria

- [x] All listed volumes (353 on 2026-12-24) appear in `volume_status.yml`
- [x] Failed fetches are recorded with a status, never skipped
- [x] Re-running with unchanged sources leaves hashes unchanged
- [x] Architecture test passes for the stage

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

### 2026-12-24 (completed)
Implemented as `00_fetch.md` (renamed from `00_volumes` to match dods-pub-dialogue). Ran headlessly: `referia run --root . --only 00_fetch --compute-profile development --candidate-path _compute/fetch.py --allow-partial --yes`. All 353 volumes returned `ok` (40,725 records in total). `volumes.yml` is the committed read-only input snapshot, taken from `proceedings.yaml` on 2026-12-24; refreshing it is a deliberate committed edit. `volume_status.yml` and `files/citeproc/` are regenerable and git-ignored. Tests in `tests/test_fetch_candidates.py` use `file://` URLs.
