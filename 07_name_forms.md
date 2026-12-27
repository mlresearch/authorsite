---
layout: referia
permalink: /07_name_forms/
# =============================================================================
# PMLR author database — 07 flagged name forms at corpus grain
# =============================================================================
#
# Stores
# ------
#   inherit       03_normalise.md, same grain (a side branch from the chain
#                 that 04_candidates continues)
#   parameters    _data/07_name_forms/parameters.yml (select pmlr-v1)
#   output        _data/corpus/name_forms.json.gz (one corpus row; inherited
#                                                   by 08_name_queue)
#
# flagged_forms reads the whole appearance table through column_args and
# groups the appearances that carry a name flag by the name as published.
# Each form lists example papers (volume/id) and the edit link of each post,
# so a reviewer can open the paper and check the name against the PDF. The
# published names are not changed here or anywhere downstream: a correction
# is made at source in the volume repository and arrives with the next fetch.
# =============================================================================

referia_config_version: 2
title: "PMLR names — flagged name forms"
description: >
  Address. Collect the published name forms that carry a flag, with example
  papers to check, and write one corpus row to
  _data/corpus/name_forms.json.gz.
date: 2026-12-25
seq: 8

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
  directory: _data/07_name_forms
  filename: parameters.yml
  index: index
  select: pmlr-v1

output:
  type: json
  filename: name_forms.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - form_items
    - n_forms
    - flag_counts

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** Every appearance from `02_authorships` with the flags set
      by `03_normalise`.

      **Assess.** Appearances whose name carries a flag (a university in a
      name, an all-caps surname, a YAML boolean, a stray quote, a missing
      given name, a non-person) are grouped by the name as published. Flags
      listed in the `ignore_flags` parameter are skipped.

      **Address.** **Find flagged forms**, then **Save** to write one corpus
      row to `_data/corpus/name_forms.json.gz`. `09_name_review` records
      what to do about each form.

  - watch:
      - n_forms
      - flag_counts
    liquid: |
      ## Flagged forms

      {% if n_forms %}
      {{ n_forms }} published name forms carry a flag.

      | Flag | Forms |
      |---|---|
      {% for f in flag_counts %}| {{ f[0] }} | {{ f[1] }} |
      {% endfor %}
      {% else %}
      _Not computed yet. Click **Find flagged forms**, then **Save**._
      {% endif %}

execute:
  - find_flagged_forms

review:
  - type: PopulateButton
    field: find_flagged_forms
    args:
      grain: corpus
      description: Find flagged forms
      target: n_forms
      compute:
        function: flagged_forms
        field:
          - form_items
          - n_forms
          - flag_counts
        refresh: true
        column_args:
          papers: paper
          paper_ids: id
          citeproc_files: citeproc_file
          edits: edit
          pdfs: PDF
          givens: given
          families: family
          prefixes: prefix
          suffixes: suffix
          name_norms: name_norm
          name_flags: name_flags
          group_names: group_name
          titles: title
          venues: container-title
          years: year
        row_args:
          ignore_flags: ignore_flags
          example_papers: example_papers

  - type: SaveButton
---

# PMLR names — flagged name forms

Address. Collect the published name forms that carry a flag, with example
papers to check, ready for `08_name_queue` and `09_name_review`.
