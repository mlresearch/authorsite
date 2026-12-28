---
layout: referia
permalink: /15_authors/
# =============================================================================
# PMLR author database — 15 stable author IDs
# =============================================================================
#
# Stores
# ------
#   inherit       14_review.md, same grain (review_queue.json.gz joined with
#                 the decisions in decisions.yml, by cluster_id)
#   constants     _data/corpus/candidates.json.gz and
#                 _data/corpus/dblp_matches.json.gz (the corpus rows written
#                 by 04_candidates and 06_dblp_match, read only)
#   parameters    _data/15_authors/parameters.yml (select pmlr-v1)
#   output        _data/corpus/authors.json.gz (one corpus row: authorships,
#                 authors, and links between authors who are one person)
#
# resolve_authors takes the reviewer's decision first, then DBLP's evidence
# (CIP-0002), then the clustering: a cluster DBLP says nothing about gets an
# ID if its band is in accept_bands. Anything else is left unresolved with a
# reason. The function is given what this stage saved last time (previous_*),
# as 14_review is given its earlier stamps, so an ID is stored, not
# recomputed. An authorship (one author on one paper) has a permanent ID and
# is what an author is attached to, so a corrected name moves nothing. Two
# authors who are one person are linked, not merged. Accepting a band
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
  filename: 14_review.md
  along: output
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
  type: hstack
  specifications:
    - type: json
      filename: candidates.json.gz
      directory: _data/corpus
      compress: gzip
      index: Name
      select: corpus
    - type: json
      filename: dblp_matches.json.gz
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
    - authorships
    - authors
    - links
    - mapped_appearances
    - authorship_ids
    - author_ids
    - attributions
    - issues
    - n_authorships
    - n_authors
    - n_people
    - n_resolved
    - n_unresolved
    - attribution_counts
    - status_counts
    - issue_counts

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The clusters from `04_candidates`, the decisions from
      `14_review`, DBLP's signatures from `06_dblp_match` and the IDs this
      stage has already given.

      **Assess.** A reviewer's decision comes first. Otherwise DBLP says
      who signed each paper it has. Where DBLP says nothing, a cluster in an
      accepted band is one author. An ID already given stays where it is
      unless a decision moves it.

      **Address.** **Resolve authors**, then **Save** to write one corpus
      row to `_data/corpus/authors.json.gz`. To change an identity, change
      the decision in `14_review` and run this stage again.

  - watch:
      - n_authors
      - attribution_counts
      - status_counts
      - issue_counts
      - issues
    liquid: |
      ## Authors

      {% if n_authors %}
      {{ n_people }} people, under {{ n_authors }} author IDs, hold
      {{ n_resolved }} of {{ n_authorships }} authorships.
      {{ n_unresolved }} are unresolved.

      | Authorships settled by | Count |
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
          - authorships
          - authors
          - links
          - mapped_appearances
          - authorship_ids
          - author_ids
          - attributions
          - issues
          - n_authorships
          - n_authors
          - n_people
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
          shared_titles: shared_titles
          previous_authorships: authorships
          previous_authors: authors
          previous_links: links
          accept_bands: accept_bands
          matched_appearances: matched_appearances
          matched_pids: matched_pids
          matched_people: matched_people
          paper_orcids: paper_orcids
          matched_release: matched_release
          min_dblp_coverage: min_dblp_coverage

  - type: SaveButton
---

# PMLR authors — stable author IDs

Address. Give every accepted or decided cluster an ID that later runs keep,
and say why each remaining appearance has none.
