---
layout: referia
permalink: /02_authorships/
# =============================================================================
# PMLR author database — 02 explode each paper's authors and editors
# =============================================================================
#
# Stores
# ------
#   inherit       01_papers.md along output (papers.json.gz at paper grain)
#   output        _data/corpus/authorships.json.gz (appearance grain; read by
#                                                   03_normalise)
#
# An appearance is one name on one paper in one role, keyed
# `<paper>:<role>:<position>` (`v362.yaml:1:author:1`). Editors are repeated on
# every paper of their volume; downstream stages count them per volume.
# The publication year is computed at paper grain by issued_year and carried
# down the explode.
# =============================================================================

referia_config_version: 2
title: "PMLR authorships — explode authors and editors"
description: >
  Access. Inherit the papers from 01_papers and explode each paper's author
  and editor lists to one row per appearance in
  _data/corpus/authorships.json.gz.
date: 2026-12-24
seq: 3

inherit:
  directory: .
  filename: 01_papers.md
  along: output
  ignore:
    - viewer
    - review
    - display

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

output:
  type: json
  filename: authorships.json.gz
  directory: _data/corpus
  compress: gzip
  index: appearance
  strict_columns: false
  explode:
    field:
      - author
      - editor
    source: role
    position: position
    key:
      - paper
      - role
      - position
    index: appearance
    inherit:
      - paper
      - citeproc_file
      - id
      - year
      - title
      - container-title
      - edit
      - PDF
  columns:
    - appearance
    - paper
    - role
    - position
    - given
    - family
    - prefix
    - suffix
    - citeproc_file
    - id
    - year
    - title
    - container-title
    - edit
    - PDF

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The papers written by `01_papers`
      (`_data/corpus/papers.json.gz`), inherited at paper grain. **Save**
      explodes each paper's `author` and `editor` lists to one row per
      appearance in `_data/corpus/authorships.json.gz`, carrying the paper
      key, citeproc `id` and publication year.

      **Assess.** None at this stage. Names are kept as written; matching
      appearances to people starts in `04_candidates`.

      **Address.** None.

  - liquid: |
      ## Paper `{{ paper }}` ({{ year }})

      - **{{ title }}** — {{ author | size }} authors, {{ editor | size }} editors

compute:
  # Paper-grain year, computed on load and carried onto appearances by
  # explode.inherit.
  - function: issued_year
    field:
      - year
    refresh: true
    row_args:
      issued: issued

review:
  - type: SaveButton
---

# PMLR authorships — explode authors and editors

Access. Explode each paper's authors and editors to one row per appearance,
keyed `<paper>:<role>:<position>`.
