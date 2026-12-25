---
layout: referia
permalink: /01_papers/
# =============================================================================
# PMLR author database — 01 explode each volume's citeproc.yaml to papers
# =============================================================================
#
# Stores
# ------
#   inherit       00_fetch.md (volumes.yml + volume_status.yml + constants)
#   input         files/citeproc/*.yaml  (read-only; one row per volume file,
#                                         joined on citeproc_file)
#   output        _data/corpus/papers.json.gz (paper grain; read by 02_authorships)
#
# A paper is keyed by its volume file and its 1-based place in that file
# (`v362.yaml:1`). The citeproc `id` is not unique: 17 records repeat an id
# within the same volume, so it cannot be the key.
# =============================================================================

referia_config_version: 2
title: "PMLR papers — explode citeproc records"
description: >
  Access. Read every fetched citeproc.yaml inherited from 00_fetch and explode
  its records to one row per paper in _data/corpus/papers.json.gz.
date: 2026-12-24
seq: 2

inherit:
  directory: .
  filename: 00_fetch.md
  ignore:
    - viewer
    - review
    - execute
    - display

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

input:
  type: yaml_directory
  source:
    - directory: files/citeproc
      glob: "*.yaml"
      payload_field: records
  store_fields:
    filename: citeproc_file
    directory: citeproc_directory
    root: citeproc_root
  index: citeproc_file
  "on": citeproc_file

output:
  type: json
  filename: papers.json.gz
  directory: _data/corpus
  compress: gzip
  index: paper
  strict_columns: false
  explode:
    field: records
    position: record
    key:
      - citeproc_file
      - record
    index: paper
    inherit:
      - citeproc_file
      - description
  columns:
    - paper
    - citeproc_file
    - record
    - description
    - id
    - title
    - volume
    - container-title
    - issued
    - page
    - firstpage
    - lastpage
    - URL
    - PDF
    - edit
    - author
    - editor

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Each volume's `citeproc.yaml` under `files/citeproc/`,
      fetched by `00_fetch` and joined to its volume row on `citeproc_file`.
      **Save** explodes the records of every file to one row per paper in
      `_data/corpus/papers.json.gz`, which `02_authorships` inherits.

      **Assess.** None at this stage. Records that repeat an `id` within a
      volume are kept as separate papers; they are visible by their
      `record` position.

      **Address.** None.

  - liquid: |
      ## Volume file `{{ citeproc_file }}`

      - **{{ description }}** — {{ records | size }} records

review:
  - type: SaveButton
---

# PMLR papers — explode citeproc records

Access. Explode each fetched `citeproc.yaml` to one row per paper. The paper
key is `<volume file>:<position>`, because citeproc `id` repeats within some
volumes.
