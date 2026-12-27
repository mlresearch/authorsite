---
layout: referia
permalink: /09_name_review/
# =============================================================================
# PMLR author database — 09 review flagged name forms at form grain
# =============================================================================
#
# Stores
# ------
#   inherit       08_name_queue.md along output (name_queue.json.gz)
#   output        _data/corpus/name_fixes.yml (form grain; committed)
#
# A reviewer opens an example paper (PDF or proceedings page), compares the
# name with the published form and records what should happen: fix it at
# source, mark it as not a person, leave it, or defer. For a fix the reviewer
# types the correct given and family names. name_fixes.yml is a worklist for
# the volume repositories: the published names are corrected there, the next
# fetch picks the correction up and the form drops out of the queue. Nothing
# in this pipeline rewrites a name. record_decision stamps each decision with
# the evidence fingerprint from 07_name_forms.
# =============================================================================

referia_config_version: 2
title: "PMLR names — review flagged forms"
description: >
  Address. Check each flagged name form against its paper and record the
  correction to make at source in _data/corpus/name_fixes.yml.
date: 2026-12-25
seq: 10

inherit:
  directory: .
  filename: 08_name_queue.md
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
  detail_fields:
    - evidence
  detail_markdown: true

output:
  type: yaml
  filename: name_fixes.yml
  directory: _data/corpus
  index: form_id
  strict_columns: false
  columns:
    - form_id
    - decision
    - correct_given
    - correct_family
    - group_name
    - reviewer
    - note
    - reconfirm
    - decided_fingerprint
    - decided_on
    - basis
    - review_status

cache:
  type: yaml
  filename: _name_review_pdf_cache.yml.gz
  directory: _data/corpus
  index: form_id
  compress: gzip
  strict_columns: false
  columns:
    - form_id
    - pdf_status

localpdf:
  - field: pdf_file_1
    directory: files/pdf
    name: "PDF 1"
  - field: pdf_file_2
    directory: files/pdf
    name: "PDF 2"
  - field: pdf_file_3
    directory: files/pdf
    name: "PDF 3"

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The flagged name forms selected by `07_name_forms`
      (`_data/corpus/name_queue.json.gz`), with example papers.

      **Assess.** Open **Evidence** under each row for the reason it was
      flagged and the links to its papers (they open in a new tab).
      **Fetch PDFs** downloads the example papers to `files/pdf/`, which is
      not committed, and shows them in viewers under the row. Compare the
      name in the PDF with the published form.

      **Address.** Choose a decision. Type the correct names when the form
      needs a fix. For a consortium or team choose `group` and give its
      canonical name; a blank name accepts the suggested group, and
      spellings given the same name become one group. Give your handle and
      a note, and **Save** to `_data/corpus/name_fixes.yml`. The correction itself is made in the
      volume repository (the *edit* link opens the post).

compute:
  - function: record_decision
    field:
      - decided_fingerprint
      - decided_on
      - basis
      - review_status
      - reconfirm
    refresh: true
    row_args:
      decision: decision
      fingerprint: fingerprint
      decided_fingerprint: decided_fingerprint
      decided_on: decided_on
      reconfirm: reconfirm

review:
  - type: PopulateButton
    field: _fetch_pdfs
    args:
      description: Fetch PDFs
      target: pdf_status
      compute:
        function: fetch_pdfs
        field:
          - pdf_status
        refresh: true
        row_args:
          pdf_urls: pdf_urls
          root: root
  - type: Dropdown
    field: decision
    args:
      description: Decision
      options_field: fix_options
  - type: Text
    field: correct_given
    args:
      description: Correct given names
  - type: Text
    field: correct_family
    args:
      description: Correct family name
  - type: Text
    field: group_name
    args:
      description: Group name (for a group decision; blank accepts the suggestion)
  - type: Text
    field: reviewer
    args:
      description: Reviewer handle
  - type: Textarea
    field: note
    args:
      description: Note
  - type: Checkbox
    field: reconfirm
    args:
      description: Reconfirm against current evidence
  - type: SaveButton
---

# PMLR names — review flagged forms

Address. Check each flagged name form against its paper and record the
correction to make at source.
