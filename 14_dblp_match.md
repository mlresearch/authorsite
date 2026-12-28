---
layout: referia
permalink: /14_dblp_match/
# =============================================================================
# PMLR author database — 14 match DBLP's signatures to our appearances
# =============================================================================
#
# Stores
# ------
#   inherit       04_candidates.md along output (the corpus row of
#                 candidates.json.gz: each appearance's name form and place)
#   constants     files/dblp/signatures.json.gz (read-only: the snapshot taken
#                 by 13_dblp_fetch)
#   output        _data/corpus/dblp_matches.json.gz (one corpus row, parallel
#                 to the appearances)
#
# match_dblp matches papers on their proceedings place (v80/parmas18a) and
# authors on position and family name, or on a name that is unique on the
# paper. It records how each match was made and why each other appearance has
# none. It gives no author an ID: a pid is evidence for 15_authors, and one
# marked ambiguous does not stand for one person (CIP-0002).
# =============================================================================

referia_config_version: 2
title: "DBLP — match signatures to appearances"
description: >
  Assess. Match DBLP's author signatures to our appearances and write one
  corpus row to _data/corpus/dblp_matches.json.gz.
date: 2026-12-28
seq: 15

inherit:
  directory: .
  filename: 04_candidates.md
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

constants:
  type: json
  filename: signatures.json.gz
  directory: files/dblp
  compress: gzip
  index: Name
  select: corpus

output:
  type: json
  filename: dblp_matches.json.gz
  directory: _data/corpus
  compress: gzip
  index: Name
  select: corpus
  strict_columns: false
  columns:
    - matched_appearances
    - matched_pids
    - matched_by
    - matched_people
    - paper_orcids
    - matched_release
    - matched_sha256
    - n_matched
    - match_counts
    - volume_matches

viewer:
  - liquid: |
      ## Access / Assess / Address

      **Access.** The appearances from `04_candidates` and the DBLP snapshot
      from `13_dblp_fetch`.

      **Assess.** **Match DBLP**, then **Save**. A paper matches on its
      proceedings address. An author matches on position and family name,
      or on a name found once on the paper. Nothing else is matched.

      **Address.** None. `15_authors` decides what a match means.

  - watch:
      - n_matched
      - match_counts
      - volume_matches
    liquid: |
      ## Matches

      {% if n_matched %}
      {{ n_matched }} author appearances matched, from DBLP release {{ matched_release }}.

      | Result | Appearances |
      |---|---|
      {% for c in match_counts %}| {{ c[0] }} | {{ c[1] }} |
      {% endfor %}

      | Volume | Papers | In DBLP | Author appearances | Matched |
      |---|---|---|---|---|
      {% for v in volume_matches %}| {{ v[0] }} | {{ v[1] }} | {{ v[2] }} | {{ v[3] }} | {{ v[4] }} |
      {% endfor %}
      {% else %}
      _Not matched yet. Click **Match DBLP**, then **Save**._
      {% endif %}

execute:
  - match_dblp_people

review:
  - type: PopulateButton
    field: match_dblp_people
    args:
      grain: corpus
      description: Match DBLP
      target: n_matched
      compute:
        function: match_dblp
        field:
          - matched_appearances
          - matched_pids
          - matched_by
          - matched_people
          - paper_orcids
          - matched_release
          - matched_sha256
          - n_matched
          - match_counts
          - volume_matches
        refresh: true
        row_args:
          appearance_ids: appearance_ids
          appearance_forms: appearance_forms
          appearance_places: appearance_places
          dblp_signatures: dblp_signatures
          dblp_person_orcids: dblp_person_orcids
          dblp_ambiguous: dblp_ambiguous
          dblp_release: dblp_release
          dblp_sha256: dblp_sha256

  - type: SaveButton
---

# DBLP — match signatures to appearances

Assess. Say which DBLP person signed each of our author appearances, and how
that was worked out.
