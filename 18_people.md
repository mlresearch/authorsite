---
layout: referia
permalink: /18_people/
# =============================================================================
# PMLR author database — 18 people
# =============================================================================
#
# Stores
# ------
#   inherit       17_two_names_review.md (per-person rows; decisions reach
#                 resolve_people as column_args)
#   constants     authors.json.gz (read-only: authorships, authors and the
#                 links 15_authors made)
#   output        _data/corpus/people.json.gz (one corpus row: a record per
#                 person, and every link in force)
#
# resolve_people adds the reviewer's links to those of 15_authors. It changes
# no author ID and no attribution, so clearing a decision and running this
# again restores what was there. Everything downstream that shows a person
# reads this stage.
# =============================================================================

referia_config_version: 2
title: "PMLR authors — people"
description: >
  Address. Combine the links of 15_authors with the decisions of
  17_two_names_review into one record per person in
  _data/corpus/people.json.gz.
date: 2026-12-28
seq: 19

inherit:
  directory: .
  filename: 17_two_names_review.md
  along: output
  ignore:
    - viewer
    - review
    - display
    - compute
    - filters
    - cache
    - localpdf

display:
  layout: inline_list
  list_page_size: 10
  list_paging: append

constants:
  type: json
  filename: authors.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus

output:
  type: json
  filename: people.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - people
    - person_links
    - person_issues
    - n_persons
    - n_linked_by_reviewer

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The author IDs and links from `15_authors`, and the
      decisions from `17_two_names_review`.

      **Address.** **Combine**, then **Save** to write one corpus row to
      `_data/corpus/people.json.gz`. To change who is one person, change
      the decision and run this stage again.

  - watch:
      - n_persons
      - n_linked_by_reviewer
      - person_issues
    liquid: |
      ## People

      {% if n_persons %}
      {{ n_persons }} people. Reviewers made {{ n_linked_by_reviewer }}
      of the links.

      ## Needs attention

      {% for i in person_issues limit: 100 %}- **{{ i.kind }}** `{{ i.dblp_pid }}`: {{ i.detail }}
      {% else %}Nothing to report.
      {% endfor %}
      {% else %}
      _Not combined yet. Click **Combine**, then **Save**._
      {% endif %}

execute:
  - resolve_people

review:
  - type: PopulateButton
    field: resolve_people
    args:
      grain: corpus
      description: Combine
      target: n_persons
      compute:
        function: resolve_people
        field:
          - people
          - person_links
          - person_issues
          - n_persons
          - n_linked_by_reviewer
        refresh: true
        column_args:
          decided_pids: dblp_pid
          choices: same_person
          decided_choices: decided_choice
          decided_people: decided_people
          decided_on: decided_on
        row_args:
          authorships: authorships
          authors: authors
          author_ids: author_ids
          links: links

  - type: SaveButton
---

# PMLR authors — people

Address. Say which author IDs are one person, from the resolver's links and
the reviewer's decisions.
