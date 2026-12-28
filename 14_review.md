---
layout: referia
permalink: /14_review/
# =============================================================================
# PMLR author database — 14 review clusters at cluster grain
# =============================================================================
#
# Stores
# ------
#   inherit       13_clusters.md along output (review_queue.json.gz)
#   output        _data/corpus/decisions.yml (cluster grain; committed; read
#                                             by 15_authors)
#
# A reviewer picks a decision for each cluster — join it to one of the
# clusters it fits, keep it separate, confirm a medium merge, split its
# forms, mark a homonym, or defer — and records a handle and a note.
# record_decision stamps the decision with the evidence fingerprint from
# 13_clusters. When later volumes change the evidence the fingerprint moves
# and the decision shows as stale until the reviewer ticks Reconfirm.
# decisions.yml holds only the decision fields, keyed by cluster id; the
# evidence stays in review_queue.json.gz. High-band clusters are accepted
# automatically in 15_authors and never appear here.
# =============================================================================

referia_config_version: 2
title: "PMLR names — review clusters"
description: >
  Address. Decide each ambiguous or sampled cluster from 13_clusters and
  write the decisions, stamped with their evidence fingerprint, to
  _data/corpus/decisions.yml.
date: 2026-12-25
seq: 15

inherit:
  directory: .
  filename: 13_clusters.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append
  detail_fields:
    - evidence
  detail_markdown: true

filters:
  - field: band
    type: categorical
    label: Band
    values: [medium, ambiguous]
  - field: dblp_says
    type: categorical
    label: DBLP says
    values: [nothing, shared page, one person, several people]
  - field: review_status
    type: categorical
    label: Status
    values: [undecided, current, stale]

output:
  type: yaml
  filename: decisions.yml
  directory: _data/corpus
  index: cluster_id
  strict_columns: false
  columns:
    - cluster_id
    - decision
    - reviewer
    - note
    - reconfirm
    - decided_fingerprint
    - decided_on
    - basis
    - review_status

cache:
  type: yaml
  filename: _review_pdf_cache.yml.gz
  directory: _data/corpus
  index: cluster_id
  compress: gzip
  strict_columns: false
  columns:
    - cluster_id
    - pdf_status

localpdf:
  - field: pdf_file_1
    directory: files/pdf
    name: "PDF 1"
  - field: pdf_file_2
    directory: files/pdf
    name: "PDF 2"
  - field: pdf_file_3
    directory: files/pdf
    name: "PDF 3"

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The clusters selected by `13_clusters`
      (`_data/corpus/review_queue.json.gz`), with their forms, the clusters
      they could join, their papers and coauthors.

      **Assess.** Open **Evidence** under each row: why it was flagged or
      merged, what DBLP says, and each paper with its proceedings page, PDF and edit links
      (they open in a new tab). **Fetch PDFs** downloads the first three
      papers to `files/pdf/`, which is not committed, and shows them in
      viewers under the row.

      Clusters DBLP settles are not here. To overrule DBLP on one, add its id
      to `always_review` in `_data/13_clusters/parameters.yml` and run
      `13_clusters` again.

      **Address.** Choose a decision, give your handle and a note, and
      **Save** to `_data/corpus/decisions.yml`. A stale decision was made
      against older evidence: check it and tick **Reconfirm**.

compute:
  - function: record_decision
    field:
      - decided_fingerprint
      - decided_on
      - basis
      - review_status
      - reconfirm
    refresh: true
    row_args:
      decision: decision
      fingerprint: fingerprint
      decided_fingerprint: decided_fingerprint
      decided_on: decided_on
      reconfirm: reconfirm

review:
  - type: PopulateButton
    field: _fetch_pdfs
    args:
      description: Fetch PDFs
      target: pdf_status
      compute:
        function: fetch_pdfs
        field:
          - pdf_status
        refresh: true
        row_args:
          pdf_urls: pdf_urls
          root: root
  - type: Dropdown
    field: decision
    args:
      description: Decision
      options_field: decision_options
  - type: Text
    field: reviewer
    args:
      description: Reviewer handle
  - type: Textarea
    field: note
    args:
      description: Note
  - type: Checkbox
    field: reconfirm
    args:
      description: Reconfirm against current evidence
  - type: SaveButton
---

# PMLR names — review clusters

Address. Decide whether each flagged cluster is one person, should join
another cluster, or is several people, and record the decision against the
evidence it was made on.
