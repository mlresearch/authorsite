---
layout: referia
permalink: /11_group_pages/
# =============================================================================
# PMLR author database — 11 one page per group
# =============================================================================
#
# Stores
# ------
#   inherit       10_groups.md along output (the corpus row of
#                 groups.json.gz)
#   output        _data/corpus/group_pages.json.gz (group grain)
#
# Save explodes the list of groups to one row per group, keyed by group id
# (the folded canonical name). Each row carries the page markdown: the
# spellings the group was published under and its papers with links.
# =============================================================================

referia_config_version: 2
title: "PMLR groups — group pages"
description: >
  Assess. Write one row per group from 10_groups, with its page, to
  _data/corpus/group_pages.json.gz.
date: 2026-12-25
seq: 12

inherit:
  directory: .
  filename: 10_groups.md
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

output:
  type: json
  filename: group_pages.json.gz
  directory: _data/corpus
  compress: gzip
  index: group_id
  strict_columns: false
  explode:
    field: group_items
    index: group_id
  columns:
    - group_id
    - title
    - description
    - name
    - status
    - spellings
    - forms
    - n_papers
    - papers
    - page

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The corpus row written by `10_groups`
      (`_data/corpus/groups.json.gz`).

      **Assess.** Nothing to compute: **Save** writes one row per group,
      with its page, to `_data/corpus/group_pages.json.gz`.

      **Address.** None. `12_group_notes` shows the pages. To change a
      group, change the decisions or group names in `09_name_review` and
      rerun `10_groups`.

review:
  - type: SaveButton
---

# PMLR groups — group pages

Assess. One row per group, with the spellings it was published under and its
papers, ready for `12_group_notes`.
