---
layout: referia
permalink: /05_clusters/
# =============================================================================
# PMLR author database — 05 clusters for review at cluster grain
# =============================================================================
#
# Stores
# ------
#   inherit       04_candidates.md along output (the corpus row of
#                 candidates.json.gz)
#   parameters    _data/05_clusters/parameters.yml (select pmlr-v1)
#   output        _data/corpus/review_queue.json.gz (cluster grain; inherited
#                                                    by 06_review)
#
# review_queue picks the clusters a human should look at — every ambiguous
# cluster and a seeded sample of medium ones — and lists for each its forms,
# the clusters it could join, its papers and coauthors, the decisions open to
# the reviewer and a fingerprint of that evidence. Save explodes the list to
# one row per cluster, keyed by cluster id (the most specific name form, e.g.
# `lawrence|neil d`).
# =============================================================================

referia_config_version: 2
title: "PMLR names — clusters for review"
description: >
  Assess. Select the ambiguous clusters and a sample of medium ones from
  04_candidates and write one row per cluster, with its evidence, to
  _data/corpus/review_queue.json.gz.
date: 2026-12-25
seq: 6

inherit:
  directory: .
  filename: 04_candidates.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute
    - execute

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

parameters:
  type: yaml
  directory: _data/05_clusters
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: review_queue.json.gz
  directory: _data/corpus
  compress: gzip
  index: cluster_id
  strict_columns: false
  explode:
    field: review_items
    index: cluster_id
  columns:
    - cluster_id
    - title
    - description
    - evidence
    - block_key
    - name
    - variants
    - forms
    - fits
    - band
    - reasons
    - selected_by
    - n_papers
    - n_appearances
    - n_volumes_edited
    - papers
    - paper_edits
    - paper_pdfs
    - pdf_urls
    - pdf_file_1
    - pdf_file_2
    - pdf_file_3
    - coauthors
    - decision_options
    - fingerprint

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The corpus row written by `04_candidates`
      (`_data/corpus/candidates.json.gz`).

      **Assess.** `review_queue` selects every cluster in the
      `review_bands` parameter and a seeded `medium_fraction` of the medium
      clusters, and fingerprints the evidence each decision will rest on.
      **Save** writes one row per selected cluster to
      `_data/corpus/review_queue.json.gz`.

      **Address.** None. Decisions are made in `06_review`.

  - liquid: |
      ## Review queue

      {{ n_review }} clusters selected.

      | Band and reason | Clusters |
      |---|---|
      {% for c in review_counts %}| {{ c[0] }} | {{ c[1] }} |
      {% endfor %}

compute:
  - function: review_queue
    field:
      - review_items
      - n_review
      - review_counts
    refresh: true
    row_args:
      clusters: clusters
      review_bands: review_bands
      medium_fraction: medium_fraction
      sample_seed: sample_seed

review:
  - type: SaveButton
---

# PMLR names — clusters for review

Assess. Pick the clusters that need a human decision and write one row per
cluster, with its evidence, ready for `06_review`.
