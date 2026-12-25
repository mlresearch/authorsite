---
layout: referia
permalink: /06_review/
# =============================================================================
# PMLR author database — 06 review clusters at cluster grain
# =============================================================================
#
# Stores
# ------
#   inherit       05_clusters.md along output (review_queue.json.gz)
#   output        _data/corpus/decisions.yml (cluster grain; committed; read
#                                             by 07_authors)
#
# A reviewer picks a decision for each cluster — join it to one of the
# clusters it fits, keep it separate, confirm a medium merge, split its
# forms, mark a homonym, or defer — and records a handle and a note.
# record_decision stamps the decision with the evidence fingerprint from
# 05_clusters. When later volumes change the evidence the fingerprint moves
# and the decision shows as stale until the reviewer ticks Reconfirm.
# decisions.yml holds only the decision fields, keyed by cluster id; the
# evidence stays in review_queue.json.gz. High-band clusters are accepted
# automatically in 07_authors and never appear here.
# =============================================================================

referia_config_version: 2
title: "PMLR names — review clusters"
description: >
  Address. Decide each ambiguous or sampled cluster from 05_clusters and
  write the decisions, stamped with their evidence fingerprint, to
  _data/corpus/decisions.yml.
date: 2026-12-25
seq: 7

inherit:
  directory: .
  filename: 05_clusters.md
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
  filename: decisions.yml
  directory: _data/corpus
  index: cluster_id
  strict_columns: false
  columns:
    - cluster_id
    - decision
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

      **Access.** The clusters selected by `05_clusters`
      (`_data/corpus/review_queue.json.gz`), with their forms, the clusters
      they could join, their papers and coauthors.

      **Assess.** The reviewer reads the evidence below.

      **Address.** Choose a decision, give your handle and a note, and
      **Save** to `_data/corpus/decisions.yml`. A stale decision was made
      against older evidence: check it and tick **Reconfirm**.

  - liquid: |
      ## {{ name }} — `{{ cluster_id }}` ({{ band }}, {{ selected_by }})

      - Status: **{{ review_status }}**{% if decided_on %} (decided {{ decided_on }}){% endif %}
      - Reasons: {{ reasons | join: ", " }}
      - Variants: {{ variants | join: "; " }}
      - Forms: {{ forms | join: "; " }}
      {% if fits.size > 0 %}- Could join: {{ fits | join: "; " }}
      {% endif %}- {{ n_papers }} papers, {{ n_appearances }} appearances, {{ n_volumes_edited }} volumes edited
      - Frequent coauthors: {{ coauthors | join: "; " }}
      - Evidence fingerprint: `{{ fingerprint }}`

      {% for p in papers limit: 20 %}[{{ p }}](https://proceedings.mlr.press/{{ p }}.html){% unless forloop.last %} · {% endunless %}{% endfor %}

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
      options_field: decision_options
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

# PMLR names — review clusters

Address. Decide whether each flagged cluster is one person, should join
another cluster, or is several people, and record the decision against the
evidence it was made on.
