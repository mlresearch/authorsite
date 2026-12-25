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
    - reviewer
    - note
    - reconfirm
    - decided_fingerprint
    - decided_on
    - basis
    - review_status

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The flagged name forms selected by `07_name_forms`
      (`_data/corpus/name_queue.json.gz`), with example papers.

      **Assess.** Open a paper below and compare the name in the PDF with
      the published form.

      **Address.** Choose a decision, type the correct names when the form
      needs a fix, give your handle and a note, and **Save** to
      `_data/corpus/name_fixes.yml`. The correction itself is made in the
      volume repository (the *edit* link opens the post).

  - liquid: |
      ## {{ published }} — `{{ form_id }}`

      - Status: **{{ review_status }}**{% if decided_on %} (decided {{ decided_on }}){% endif %}
      - Flags: {{ flags | join: ", " }}
      - Given `{{ given }}`, prefix `{{ prefix }}`, family `{{ family }}`, suffix `{{ suffix }}`
      {% if suggestion != "" %}- Normalised: **{{ suggestion }}**
      {% endif %}- {{ n_appearances }} appearances in {{ n_papers }} papers
      - Evidence fingerprint: `{{ fingerprint }}`

      {% for p in examples %}
      - `{{ p }}`: [PDF]({{ pdf_urls[forloop.index0] }}) · [page](https://proceedings.mlr.press/{{ p }}.html)
      {% endfor %}

      {% for u in edit_urls %}[edit post {{ forloop.index }}]({{ u }}){% unless forloop.last %} · {% endunless %}{% endfor %}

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
