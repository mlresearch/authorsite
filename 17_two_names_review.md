---
layout: referia
permalink: /17_two_names_review/
# =============================================================================
# PMLR author database — 17 review people DBLP lists under two names
# =============================================================================
#
# Stores
# ------
#   inherit       16_two_names.md along output (two_names.json.gz)
#   output        _data/corpus/same_person.yml (one row per DBLP person;
#                                               committed; read by 18_people)
#   cache         _data/corpus/_two_names_pdf_cache.yml.gz (gitignored)
#
# A reviewer says whether the names are one person. record_same_person stores
# the choice as author IDs, stamped with the evidence, when the stage is next
# run or loaded. If the names or IDs
# compared change later, the decision shows as stale but stays in force until
# the reviewer chooses again or ticks Reconfirm. Setting it back to undecided
# removes its effect. wrong_in_volume notes that a volume prints a name
# wrongly; the correction is made in the volume, not here.
# =============================================================================

referia_config_version: 2
title: "PMLR authors — is this one person?"
description: >
  Address. Decide whether the names DBLP gives to one person are one person,
  and write the decisions to _data/corpus/same_person.yml.
date: 2026-12-28
seq: 18

inherit:
  directory: .
  filename: 16_two_names.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute
    - constants
    - parameters

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append
  detail_fields:
    - evidence
  detail_markdown: true

filters:
  - field: likelihood
    type: categorical
    label: How likely
    values:
      - 1 very likely
      - 2 likely
      - 3 probable
      - 4 check
      - 5 on one paper
  - field: review_status
    type: categorical
    label: Status
    values: [undecided, current, stale]

output:
  type: yaml
  filename: same_person.yml
  directory: _data/corpus
  index: dblp_pid
  strict_columns: false
  columns:
    - dblp_pid
    - same_person
    - wrong_in_volume
    - reviewer
    - note
    - reconfirm
    - decided_choice
    - decided_people
    - decided_fingerprint
    - decided_on
    - review_status

cache:
  type: yaml
  filename: _two_names_pdf_cache.yml.gz
  directory: _data/corpus
  index: dblp_pid
  compress: gzip
  strict_columns: false
  columns:
    - dblp_pid
    - pdf_status

localpdf:
  - field: pdf_file_1
    directory: files/pdf
    name: "PDF A"
  - field: pdf_file_2
    directory: files/pdf
    name: "PDF B"
  - field: pdf_file_3
    directory: files/pdf
    name: "PDF C"

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The people from `16_two_names`, likeliest first.

      **Assess.** Open **Evidence** under a row to see DBLP's page, the
      co-authors in common, and each name's papers with links. **Fetch
      PDFs** downloads one paper for each name to `files/pdf/`, which is
      not committed.

      **Address.** Choose whether they are the **same person**, and
      **Save** to `_data/corpus/same_person.yml`. Tick **A name is wrong in
      the volume** if a paper prints it wrongly, such as with the family name
      first by mistake. This only records it for later. To undo a decision,
      set it back to `undecided`.

      To apply your decisions, **Save**, stop this server, and run these
      two in turn. The second needs `--refresh`, or it keeps its old result.

      ```bash
      referia run --root . --only 17_two_names_review --compute-profile development --yes
      ```

      ```bash
      referia run --root . --only 18_people --compute-profile development --yes --refresh
      ```

compute:
  - function: record_same_person
    field:
      - decided_choice
      - decided_people
      - decided_fingerprint
      - decided_on
      - review_status
      - reconfirm
    refresh: true
    row_args:
      choice: same_person
      compared_ids: compared_ids
      fingerprint: fingerprint
      decided_choice: decided_choice
      decided_people: decided_people
      decided_fingerprint: decided_fingerprint
      decided_on: decided_on
      reconfirm: reconfirm

review:
  - type: Dropdown
    field: same_person
    args:
      description: Same person?
      options_field: decision_options
  - type: Checkbox
    field: wrong_in_volume
    args:
      description: A name is wrong in the volume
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
  - type: SaveButton
---

# PMLR authors — is this one person?

Address. Say whether the names DBLP gives to one person belong to one person.
