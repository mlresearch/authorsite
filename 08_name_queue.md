---
layout: referia
permalink: /08_name_queue/
# =============================================================================
# PMLR author database — 08 flagged name forms at form grain
# =============================================================================
#
# Stores
# ------
#   inherit       07_name_forms.md along output (the corpus row of
#                 name_forms.json.gz)
#   output        _data/corpus/name_queue.json.gz (form grain; inherited by
#                                                  09_name_review)
#
# Save explodes the list of flagged forms to one row per published form,
# keyed by form id (given|family|prefix|suffix, empty tails dropped).
# =============================================================================

referia_config_version: 2
title: "PMLR names — flagged forms for review"
description: >
  Assess. Write one row per flagged name form from 07_name_forms to
  _data/corpus/name_queue.json.gz.
date: 2026-12-25
seq: 9

inherit:
  directory: .
  filename: 07_name_forms.md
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
  filename: name_queue.json.gz
  directory: _data/corpus
  compress: gzip
  index: form_id
  strict_columns: false
  explode:
    field: form_items
    index: form_id
  columns:
    - form_id
    - title
    - description
    - evidence
    - given
    - family
    - prefix
    - suffix
    - published
    - name_norm
    - suggestion
    - flags
    - priority
    - n_appearances
    - n_papers
    - examples
    - edit_urls
    - pdf_urls
    - pdf_file_1
    - pdf_file_2
    - pdf_file_3
    - suggested_group
    - group_papers
    - fix_options
    - fingerprint

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The corpus row written by `07_name_forms`
      (`_data/corpus/name_forms.json.gz`).

      **Assess.** Nothing to compute: **Save** writes one row per flagged
      form to `_data/corpus/name_queue.json.gz`.

      **Address.** None. Corrections are recorded in `09_name_review`.

review:
  - type: SaveButton
---

# PMLR names — flagged forms for review

Assess. One row per flagged name form, with its example papers, ready for
`09_name_review`.
