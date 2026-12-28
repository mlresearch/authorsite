---
layout: referia
permalink: /16_two_names/
# =============================================================================
# PMLR author database — 16 people DBLP lists under two names
# =============================================================================
#
# Stores
# ------
#   inherit       15_authors.md along output (the corpus row of
#                 authors.json.gz)
#   constants     candidates.json.gz (titles and links of papers) and
#                 dblp_matches.json.gz, both read-only
#   parameters    _data/16_two_names/parameters.yml (select pmlr-v1)
#   output        _data/corpus/two_names.json.gz (one row per DBLP person;
#                                                 inherited by
#                                                 17_two_names_review)
#
# two_names_queue finds every DBLP person whose papers are held by author IDs
# that are not linked, because the names are too different for 15_authors to
# link them itself. Rows are in order of likelihood: a shared co-author
# first, then whether DBLP knows other people of the name. The queue does not
# depend on the decisions, so a decided row stays where it can be changed.
# =============================================================================

referia_config_version: 2
title: "PMLR authors — people DBLP lists under two names"
description: >
  Assess. List the people DBLP has under several names of ours, with their
  papers and co-authors, likeliest first, in
  _data/corpus/two_names.json.gz.
date: 2026-12-28
seq: 17

inherit:
  directory: .
  filename: 15_authors.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute
    - execute
    - constants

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

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

parameters:
  type: yaml
  directory: _data/16_two_names
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: two_names.json.gz
  directory: _data/corpus
  compress: gzip
  index: dblp_pid
  strict_columns: false
  explode:
    field: two_names
    index: dblp_pid
  columns:
    - dblp_pid
    - title
    - description
    - likelihood
    - evidence
    - compared_ids
    - n_shared_coauthors
    - pdf_urls
    - pdf_file_1
    - pdf_file_2
    - pdf_file_3
    - decision_options
    - fingerprint

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The author IDs from `15_authors`, DBLP's matches from
      `06_dblp_match`, and paper titles and links from `04_candidates`.

      **Assess.** `two_names_queue` lists the people DBLP has under
      several author IDs of ours that are not linked. **Save** writes one
      row for each to `_data/corpus/two_names.json.gz`.

      **Address.** None. Decisions are made in `17_two_names_review`.

  - liquid: |
      ## People to review

      {{ n_two_names }} people.

      | How likely to be one person | People |
      |---|---|
      {% for c in likelihood_counts %}| {{ c[0] }} | {{ c[1] }} |
      {% endfor %}

compute:
  - function: two_names_queue
    field:
      - two_names
      - n_two_names
      - likelihood_counts
    refresh: true
    row_args:
      authorships: authorships
      authors: authors
      author_ids: author_ids
      authorship_ids: authorship_ids
      matched_pids: matched_pids
      matched_people: matched_people
      clusters: clusters
      max_papers: max_papers

review:
  - type: SaveButton
---

# PMLR authors — people DBLP lists under two names

Assess. List the people whose names differ too much for a rule to link them,
ready for `17_two_names_review`.
