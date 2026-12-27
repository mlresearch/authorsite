---
layout: referia
permalink: /03_normalise/
# =============================================================================
# PMLR author database — 03 normalise names at appearance grain
# =============================================================================
#
# Stores
# ------
#   inherit       02_authorships.md along output (authorships.json.gz)
#   output        _data/corpus/normalised.json.gz (appearance grain; read by
#                                                  04_candidates)
#
# normalise_name decodes LaTeX left in the citeproc names (Kot\polishlowski),
# repairs babel shorthand that lost its backslash (L"ahner), replaces no-break
# spaces, spaces run-together initials (C.H.), restores names YAML read as
# booleans (family "No"), and builds a blocking key from the folded family
# name and first initial. The raw given/family/prefix/suffix stay in
# authorships.json.gz; this stage writes only the derived fields. name_flags
# lists what it changed or could not resolve, for review in 07_name_forms and 09_name_review.
# A non-person name (a consortium or team) gets no block key; it gets a
# group_name and group_key instead, and 04_candidates clusters it as a group.
# =============================================================================

referia_config_version: 2
title: "PMLR names — normalise"
description: >
  Assess. Inherit the appearances from 02_authorships and write a tidy
  Unicode name, a blocking key and review flags for each to
  _data/corpus/normalised.json.gz.
date: 2026-12-24
seq: 4

inherit:
  directory: .
  filename: 02_authorships.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

output:
  type: json
  filename: normalised.json.gz
  directory: _data/corpus
  compress: gzip
  index: appearance
  strict_columns: false
  columns:
    - appearance
    - given_norm
    - family_norm
    - prefix_norm
    - suffix_norm
    - name_norm
    - block_key
    - name_flags
    - group_name
    - group_key

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The appearances written by `02_authorships`
      (`_data/corpus/authorships.json.gz`), one row per name on a paper.

      **Assess.** `normalise_name` tidies each published name and sets
      `name_flags` for anything it changed or could not resolve: decoded
      LaTeX, repaired umlauts, booleans read by YAML, missing given names,
      affiliations inside a name, and non-person authors such as
      consortia. **Save** writes the derived fields to
      `_data/corpus/normalised.json.gz`; the published name is not changed.

      **Address.** None. Flagged names are reviewed in `07_name_forms` and `09_name_review`; fixes are made at source in the volume repositories.

  - liquid: |
      ## `{{ appearance }}` ({{ role }}, {{ year }})

      - Published: given `{{ given }}`, prefix `{{ prefix }}`, family `{{ family }}`, suffix `{{ suffix }}`
      - Normalised: **{{ name_norm }}** — block `{{ block_key }}`
      - Flags: {{ name_flags | join: ", " }}

compute:
  - function: normalise_name
    field:
      - given_norm
      - family_norm
      - prefix_norm
      - suffix_norm
      - name_norm
      - block_key
      - name_flags
      - group_name
      - group_key
    refresh: true
    row_args:
      given: given
      family: family
      prefix: prefix
      suffix: suffix

review:
  - type: SaveButton
---

# PMLR names — normalise

Assess. Tidy each published name to Unicode, flag what could not be
resolved, and build the blocking key used by `04_candidates`.
