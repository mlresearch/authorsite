---
layout: referia
permalink: /13_dblp_fetch/
# =============================================================================
# PMLR author database — 13 take a snapshot of DBLP's PMLR author signatures
# =============================================================================
#
# Stores
# ------
#   parameters    _data/13_dblp_fetch/parameters.yml (select pmlr-v1)
#   input         _data/13_dblp_fetch/sources.yml    (read-only: the endpoint)
#   output        _data/corpus/dblp_status.yml       (committed: which DBLP
#                                                     release, when, checksum)
#
# Access only (Fynesse). fetch_dblp asks DBLP's public SPARQL service for the
# author signatures of every record with a proceedings.mlr.press page and
# writes them to files/dblp/signatures.json.gz, which is not committed and is
# read by 14_dblp_match. A failed or incomplete fetch is a status and leaves
# the last good snapshot in place. DBLP's data is CC0. The requests carry no
# personal detail (CIP-0002).
# =============================================================================

referia_config_version: 2
title: "DBLP — fetch PMLR author signatures"
description: >
  Access. Take one snapshot of DBLP's author signatures for PMLR papers and
  record its release, date and checksum in _data/corpus/dblp_status.yml.
date: 2026-12-28
seq: 14

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

parameters:
  type: yaml
  directory: _data/13_dblp_fetch
  filename: parameters.yml
  index: index
  select: pmlr-v1

input:
  type: yaml
  filename: sources.yml
  directory: _data/13_dblp_fetch
  index: source
  mapping: {}

output:
  type: yaml
  filename: dblp_status.yml
  directory: _data/corpus
  index: source
  strict_columns: false
  columns:
    - status
    - fetch_note
    - release
    - retrieved
    - sha256
    - n_papers
    - n_signatures
    - n_people
    - n_people_with_orcid
    - n_ambiguous
    - local_file

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** **Fetch snapshot** takes about a minute. It asks DBLP for
      every author signature on a PMLR paper and writes them under
      `files/dblp/`. **Save** records what was fetched.

      **Assess.** None. A fetch that failed or was cut short has a status
      other than `ok`, and the last good snapshot stays on disk.

      **Address.** None. Signatures are matched to our papers in
      `14_dblp_match`.

  - watch:
      - status
      - fetch_note
      - release
      - n_papers
    liquid: |
      ## Snapshot

      - **Status:** `{{ status | default: "not fetched yet" }}`{% if fetch_note %} ({{ fetch_note }}){% endif %}
      - **DBLP release:** {{ release | default: "—" }}, retrieved {{ retrieved | default: "—" }}
      - **Papers:** {{ n_papers | default: "—" }} · signatures: {{ n_signatures | default: "—" }}
      - **People:** {{ n_people | default: "—" }}, of whom {{ n_people_with_orcid | default: "—" }} have an ORCID and {{ n_ambiguous | default: "—" }} are ambiguous pages

execute:
  - fetch_snapshot

review:
  - type: PopulateButton
    field: fetch_snapshot
    args:
      description: Fetch snapshot
      target: local_file
      compute:
        function: fetch_dblp
        field:
          - status
          - fetch_note
          - release
          - retrieved
          - sha256
          - n_papers
          - n_signatures
          - n_people
          - n_people_with_orcid
          - n_ambiguous
          - local_file
        refresh: true
        row_args:
          endpoint: endpoint
          root: root

  - type: SaveButton
---

# DBLP — fetch PMLR author signatures

Access. Take one snapshot of what DBLP says about the authors of PMLR papers,
to be matched to our own records in `14_dblp_match`.
