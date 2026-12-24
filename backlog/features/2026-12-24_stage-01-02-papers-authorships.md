---
id: "2026-12-24_stage-01-02-papers-authorships"
title: "Stages 01 and 02: papers and author/editor appearances"
status: "Completed"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-00-volumes", "2026-12-24_lynguine-nested-explode"]
tags:
- backlog
- dods
---

# Task: Stages 01 and 02: papers and author/editor appearances

## Description

Implement `01_papers.md` (explode volume→paper from the citeproc records) and `02_authorships.md` (explode paper→appearance with `role`, `position`, `given`, `family`, `edit`). Stage 02's output is the authoritative published record; no later stage writes it.

## Acceptance Criteria

- [x] One row per paper with `id`, `volume`, `issued` year, `container-title`, `edit`
- [x] One row per appearance, author order preserved, editors tagged by `role`
- [x] Appearance count on three sample volumes matches the published pages
- [x] Architecture test and an upstream-unchanged end-to-end check pass

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

### 2026-12-24 (later)
In Progress, then implemented. `01_papers.md` reads `files/citeproc/*.yaml` with `payload_field: records` (lynguine CIP-0036), joined to `00_fetch` on `citeproc_file`, and writes 40,725 papers to `_data/corpus/papers.json.gz`, keyed `<file>:<position>` because 17 records repeat an `id` within a volume. `02_authorships.md` inherits along output, computes `year` with `issued_year` (`_compute/papers.py`) in a top-level `compute:` block, and writes 385,715 appearances (177,041 author, 208,674 editor) to `_data/corpus/authorships.json.gz`. Every appearance has a year (1995–2026). Upstream stores were byte-identical after both runs.

Stores are gzip JSON, not parquet, because the parquet writer rejects columns that mix integers and strings (`volume`, `firstpage`, `lastpage`).

A `type: precompute` review hook only runs on the focused row, so a year computed there reached one paper only; whole-frame computes belong in top-level `compute:`.

Spot check against the published volume pages: v362 (22 papers, 101 authors), r16 (104, 355) and v184 (28, 128) match paper by paper, with names in order, once a name is rendered as given, prefix, family. The parquet gap is raised as lawrennd/lynguine#144. Completed.
