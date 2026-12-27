---
layout: referia
permalink: /15_authors/
# =============================================================================
# PMLR author database — 15 stable author IDs
# =============================================================================
#
# Stores
# ------
#   inherit       06_review.md, same grain (review_queue.json.gz joined with
#                 the decisions in decisions.yml, by cluster_id)
#   constants     _data/corpus/candidates.json.gz (the corpus row written by
#                 04_candidates, read only)
#   parameters    _data/15_authors/parameters.yml (select pmlr-v1)
#   output        _data/corpus/authors.json.gz (one corpus row; the ID
#                 registry and the appearance-to-ID map)
#
# resolve_authors gives an ID to every cluster in accept_bands and to every
# cluster a reviewer has decided. Anything else is left unresolved with a
# reason. The function is given the registry this stage saved last time
# (previous_authors), as 06_review is given its earlier stamps, so an ID is
# stored, not recomputed, and later volumes do not move it. Accepting a band
# is one way: taking it out of accept_bands later stops new IDs but keeps the
# ones already given.
# =============================================================================

referia_config_version: 2
title: "PMLR authors — stable author IDs"
description: >
  Address. Resolve accepted clusters and review decisions into stable author
  IDs and write the registry and the appearance map to
  _data/corpus/authors.json.gz.
date: 2026-12-27
seq: 16

inherit:
  directory: .
  filename: 06_review.md
  ignore:
    - viewer
    - review
    - display
    - compute
    - cache
    - localpdf

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

constants:
  type: json
  filename: candidates.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus

parameters:
  type: yaml
  directory: _data/15_authors
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: authors.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - authors
    - mapped_appearances
    - author_ids
    - attributions
    - issues
    - n_authors
    - n_resolved
    - n_unresolved
    - attribution_counts
    - status_counts
    - issue_counts

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The clusters from `04_candidates`, the decisions from
      `06_review` and the IDs this stage has already given.

      **Assess.** A cluster in an accepted band, or one a reviewer has
      decided, is one author. An ID already given stays where it is unless
      a decision moves it.

      **Address.** **Resolve authors**, then **Save** to write one corpus
      row to `_data/corpus/authors.json.gz`. To change an identity, change
      the decision in `06_review` and run this stage again.

  - watch:
      - n_authors
      - attribution_counts
      - status_counts
      - issue_counts
      - issues
    liquid: |
      ## Authors

      {% if n_authors %}
      {{ n_authors }} authors hold {{ n_resolved }} appearances;
      {{ n_unresolved }} appearances are unresolved.

      | Appearances settled by | Count |
      |---|---|
      {% for c in attribution_counts %}| {{ c[0] }} | {{ c[1] }} |
      {% endfor %}

      | ID status | IDs |
      |---|---|
      {% for c in status_counts %}| {{ c[0] }} | {{ c[1] }} |
      {% endfor %}

      ## Needs attention

      {% for i in issues limit: 100 %}- **{{ i.kind }}** `{{ i.cluster_id }}`: {{ i.detail }}
      {% else %}Nothing to report.
      {% endfor %}
      {% else %}
      _Not resolved yet. Click **Resolve authors**, then **Save**._
      {% endif %}

execute:
  - resolve_authors

review:
  - type: PopulateButton
    field: resolve_authors
    args:
      grain: corpus
      description: Resolve authors
      target: n_authors
      compute:
        function: resolve_authors
        field:
          - authors
          - mapped_appearances
          - author_ids
          - attributions
          - issues
          - n_authors
          - n_resolved
          - n_unresolved
          - attribution_counts
          - status_counts
          - issue_counts
        refresh: true
        column_args:
          decision_clusters: cluster_id
          decisions: decision
          decided_fingerprints: decided_fingerprint
        row_args:
          appearance_ids: appearance_ids
          cluster_ids: cluster_ids
          appearance_forms: appearance_forms
          appearance_places: appearance_places
          appearance_names: appearance_names
          clusters: clusters
          previous_authors: authors
          accept_bands: accept_bands

  - type: SaveButton
---

# PMLR authors — stable author IDs

Address. Give every accepted or decided cluster an ID that later runs keep,
and say why each remaining appearance has none.
