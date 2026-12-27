---
layout: referia
permalink: /10_groups/
# =============================================================================
# PMLR author database — 10 groups (consortia and teams) at corpus grain
# =============================================================================
#
# Stores
# ------
#   inherit       09_name_review.md, same grain (name_queue.json.gz joined
#                 with the decisions in name_fixes.yml, by form_id)
#   parameters    _data/10_groups/parameters.yml (select pmlr-v1)
#   output        _data/corpus/groups.json.gz (one corpus row; inherited by
#                                              11_group_pages)
#
# group_pages reads every reviewed form through column_args. A form joins a
# group when its decision is `group`; its group_name (or, when blank, the
# suggested group) is the canonical name, and forms given the same name
# merge. Setting include_proposed_groups also lists undecided forms flagged
# as non-persons, marked as proposed.
# =============================================================================

referia_config_version: 2
title: "PMLR groups — consortia and teams"
description: >
  Address. Merge the name forms confirmed as groups in 09_name_review and
  write one corpus row to _data/corpus/groups.json.gz.
date: 2026-12-25
seq: 11

inherit:
  directory: .
  filename: 09_name_review.md
  ignore:
    - viewer
    - review
    - display
    - compute
    - localpdf

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

parameters:
  type: yaml
  directory: _data/10_groups
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: groups.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - group_items
    - n_groups
    - n_proposed

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The flagged name forms from `08_name_queue` with the
      decisions recorded in `09_name_review`.

      **Assess.** A form is part of a group when its decision is `group`.
      Its group name, or the suggested group when the name is blank, is the
      canonical name, and forms given the same name become one group with
      all their papers. With `include_proposed_groups` set in the
      parameters, undecided non-person forms are listed as proposed groups.

      **Address.** **Collect groups**, then **Save** to write one corpus row
      to `_data/corpus/groups.json.gz`. `11_group_pages` gives each group a
      page.

  - watch:
      - n_groups
      - n_proposed
    liquid: |
      ## Groups

      {% if n_groups or n_proposed %}
      {{ n_groups }} confirmed groups, {{ n_proposed }} proposed.
      {% else %}
      _None yet. Confirm groups in `09_name_review`, or set
      `include_proposed_groups`, then **Collect groups** and **Save**._
      {% endif %}

execute:
  - collect_groups

review:
  - type: PopulateButton
    field: collect_groups
    args:
      grain: corpus
      description: Collect groups
      target: n_groups
      compute:
        function: group_pages
        field:
          - group_items
          - n_groups
          - n_proposed
        refresh: true
        column_args:
          form_ids: form_id
          decisions: decision
          group_names: group_name
          suggested_groups: suggested_group
          publisheds: published
          group_papers: group_papers
        row_args:
          include_proposed_groups: include_proposed_groups

  - type: SaveButton
---

# PMLR groups — consortia and teams

Address. Merge the name forms confirmed as groups and list each group's
papers, ready for `11_group_pages`.
