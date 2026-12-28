---
layout: referia
permalink: /04_candidates/
# =============================================================================
# PMLR author database — 04 candidate authors at corpus grain
# =============================================================================
#
# Stores
# ------
#   inherit       03_normalise.md, same grain (authorships.json.gz joined
#                 with normalised.json.gz on appearance)
#   parameters    _data/04_candidates/parameters.yml (select pmlr-v1)
#   output        _data/corpus/candidates.json.gz (one corpus row; inherited
#                                                   by 13_clusters)
#
# author_candidates reads the whole appearance table through column_args and
# groups appearances inside each block (folded family name + first initial)
# into candidate authors. Compatible given-name forms merge on shared
# coauthors; a form that fits exactly one group merges on name alone; a form
# that fits several stays apart and is flagged ambiguous. Each cluster gets a
# confidence band (high, medium, ambiguous, unblocked, or group for a
# consortium clustered on its group key rather than as a person), its member forms, the
# clusters an ambiguous form fits, its papers and its most frequent coauthors,
# for review in 14_review. The button runs once on the first row (grain: corpus).
# =============================================================================

referia_config_version: 2
title: "PMLR names — candidate authors"
description: >
  Address. Group the normalised appearances into candidate authors with
  confidence bands and write one corpus row to
  _data/corpus/candidates.json.gz.
date: 2026-12-25
seq: 5

inherit:
  directory: .
  filename: 03_normalise.md
  ignore:
    - viewer
    - review
    - display
    - compute

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

parameters:
  type: yaml
  directory: _data/04_candidates
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: candidates.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - appearance_ids
    - cluster_ids
    - appearance_forms
    - appearance_places
    - appearance_names
    - clusters
    - shared_titles
    - n_appearances
    - n_clusters
    - band_counts
    - size_counts

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Every appearance from `02_authorships` with its normalised
      name and block key from `03_normalise`.

      **Assess.** Within each block, given-name forms are compared: an
      initial agrees with any name of that letter, and middle names are
      compared where both forms have them.

      **Address.** **Find candidates** merges compatible forms that share
      coauthors, then forms that fit exactly one group. **Save** writes one
      corpus row to `_data/corpus/candidates.json.gz`. Ambiguous clusters
      are resolved in `14_review`.

  - watch:
      - n_clusters
      - band_counts
      - size_counts
    liquid: |
      ## Candidates

      {% if n_clusters %}
      {{ n_appearances }} appearances in {{ n_clusters }} candidate authors.

      | Band | Clusters |
      |---|---|
      {% for b in band_counts %}| {{ b[0] }} | {{ b[1] }} |
      {% endfor %}

      | Appearances per cluster | Clusters |
      |---|---|
      {% for s in size_counts %}| {{ s[0] }} | {{ s[1] }} |
      {% endfor %}
      {% else %}
      _Not computed yet. Click **Find candidates**, then **Save**._
      {% endif %}

execute:
  - find_candidates

review:
  - type: PopulateButton
    field: find_candidates
    args:
      grain: corpus
      description: Find candidates
      target: n_clusters
      compute:
        function: author_candidates
        field:
          - appearance_ids
          - cluster_ids
          - appearance_forms
          - appearance_places
          - appearance_names
          - clusters
          - shared_titles
          - n_appearances
          - n_clusters
          - band_counts
          - size_counts
        refresh: true
        column_args:
          appearances: appearance
          papers: paper
          paper_ids: id
          citeproc_files: citeproc_file
          roles: role
          given_norms: given_norm
          name_norms: name_norm
          block_keys: block_key
          group_keys: group_key
          group_names: group_name
          edits: edit
          pdfs: PDF
          titles: title
        row_args:
          min_shared_coauthors: min_shared_coauthors
          editor_coauthors: editor_coauthors
          homonym_min_papers: homonym_min_papers
          top_coauthors: top_coauthors

  - type: SaveButton
---

# PMLR names — candidate authors

Address. Group appearances into candidate authors with a confidence band
for each, ready for review in `14_review`.
