---
layout: referia
permalink: /00_fetch/
# =============================================================================
# PMLR author database — 00 fetch each published volume's citeproc.yaml
# =============================================================================
#
# Stores
# ------
#   constants     _data/corpus/constants.yml
#   parameters    _data/00_fetch/parameters.yml
#   input         _data/corpus/volumes.yml        (read-only: volumes listed in proceedings.yaml)
#   output        _data/corpus/volume_status.yml  (fetch provenance; inherited by 01_papers)
#
# Access only (Fynesse): downloads each volume's published citeproc.yaml to
# files/citeproc/<volume>.yaml and records status, hash, retrieval time and
# record count in the output store. A failed volume is a status, never a gap.
# Never writes back to volumes.yml (CIP-0001).
# =============================================================================

referia_config_version: 2
title: "PMLR volumes — fetch citeproc.yaml"
description: >
  Access. Download the published citeproc.yaml of every volume listed in
  proceedings.yaml and write fetch provenance to
  _data/corpus/volume_status.yml.
date: 2026-12-24
seq: 1

display:
  layout: inline_list
  list_page_size: 25
  list_paging: append

constants:
  type: yaml
  directory: _data/corpus
  filename: constants.yml
  index: index
  select: pmlr-v1

parameters:
  type: yaml
  directory: _data/00_fetch
  filename: parameters.yml
  index: index
  select: pmlr-v1

input:
  type: yaml
  filename: volumes.yml
  directory: _data/corpus
  index: volume
  mapping: {}

output:
  type: yaml
  filename: volume_status.yml
  directory: _data/corpus
  index: volume
  strict_columns: false
  columns:
    - status
    - bytes
    - sha256
    - retrieved
    - n_records
    - fetch_note
    - local_file
    - citeproc_file
    - fetched
    - refresh

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** `_data/corpus/volumes.yml` is the read-only list of volumes
      published in `proceedings.yaml`. **Fetch** downloads each volume's
      `citeproc.yaml` under `files/citeproc/` and **Save** writes the fetch
      provenance (status, hash, retrieval time, record count) to
      `_data/corpus/volume_status.yml`, which `01_papers` inherits.

      **Assess.** None. A volume that could not be fetched has a status other
      than `ok` and a note; it is not dropped.

      **Address.** None.

  - liquid: |
      ## Volume `{{ volume }}`

      - **{{ description }}** — [volume page]({{ volume_url }}), [citeproc.yaml]({{ citeproc_url }})
      - **Status:** `{{ status | default: "not run in this session" }}` · records: {{ n_records | default: "—" }} · local copy: `{{ local_file | default: "missing" }}`{% if fetch_note %} ({{ fetch_note }}){% endif %}

execute:
  - _fetch
  - _locate

review:
  - type: precompute
    specifications:
      - function: citeproc_presence
        field:
          - local_file
          - citeproc_file
          - fetched
        refresh: true
        row_args:
          volume_url: volume_url
          citeproc_url: citeproc_url
          root: root
          refresh: refresh

  - type: PopulateButton
    field: _fetch
    args:
      description: Fetch
      target: fetched
      once: true
      once_blocked: Already in files/; tick Refresh to re-download.
      refresh_if: refresh
      batch: 10
      compute:
        function: fetch_citeproc
        field:
          - status
          - bytes
          - sha256
          - retrieved
          - n_records
          - fetch_note
          - local_file
          - citeproc_file
          - fetched
          - refresh
        refresh: true
        row_args:
          volume_url: volume_url
          citeproc_url: citeproc_url
          root: root
          refresh: refresh

  - type: PopulateButton
    field: _locate
    args:
      description: Locate
      target: citeproc_file
      once: true
      once_blocked: Local copy already recorded.
      batch: 50
      compute:
        function: citeproc_presence
        field:
          - local_file
          - citeproc_file
          - fetched
        refresh: true
        row_args:
          volume_url: volume_url
          citeproc_url: citeproc_url
          root: root
          refresh: refresh

  - type: Checkbox
    field: refresh
    args:
      description: Refresh (re-download although present)

  - type: SaveButton
---

# PMLR volumes — fetch citeproc.yaml

Access. Fetch the published `citeproc.yaml` of every volume listed in
`proceedings.yaml` into `files/citeproc/`. Static volume URLs are read from
`_data/corpus/volumes.yml`; fetch state is written to
`_data/corpus/volume_status.yml` and inherited by `01_papers`.
