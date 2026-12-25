---
layout: referia
permalink: /12_group_notes/
# =============================================================================
# PMLR author database — 12 group pages with reviewer notes, at group grain
# =============================================================================
#
# Stores
# ------
#   inherit       11_group_pages.md along output (group_pages.json.gz)
#   output        _data/corpus/group_notes.yml (group grain; committed)
#
# One page per group: the spellings it was published under and its papers.
# A reviewer can add what the published names cannot say, the group's
# homepage and a short description. The group itself (its name and members)
# is decided in 09_name_review, not here.
# =============================================================================

referia_config_version: 2
title: "PMLR groups — group pages"
description: >
  Address. Read each group's page and record its homepage and description
  in _data/corpus/group_notes.yml.
date: 2026-12-25
seq: 13

inherit:
  directory: .
  filename: 11_group_pages.md
  along: output
  ignore:
    - viewer
    - review
    - display

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append
  detail_fields:
    - page
  detail_markdown: true

output:
  type: yaml
  filename: group_notes.yml
  directory: _data/corpus
  index: group_id
  strict_columns: false
  columns:
    - group_id
    - homepage
    - group_description
    - reviewer
    - note

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** One row per group from `11_group_pages`
      (`_data/corpus/group_pages.json.gz`).

      **Assess.** Open **Page** under each group for the spellings it was
      published under and its papers, with links to the proceedings pages
      and PDFs. Proposed groups appear only when `include_proposed_groups`
      is set for `10_groups`.

      **Address.** Give the group's homepage and a one-line description,
      your handle and a note, and **Save** to
      `_data/corpus/group_notes.yml`. To rename or merge groups, change the
      decisions in `09_name_review`.

review:
  - type: Text
    field: homepage
    args:
      description: Group homepage
  - type: Text
    field: group_description
    args:
      description: One-line description
  - type: Text
    field: reviewer
    args:
      description: Reviewer handle
  - type: Textarea
    field: note
    args:
      description: Note
  - type: SaveButton
---

# PMLR groups — group pages

Address. One page per group, with its homepage and description recorded by
a reviewer.
