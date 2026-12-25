---
id: "2026-12-24_stage-03-normalise"
title: "Stage 03: name normalisation"
status: "Completed"
priority: "Medium"
created: "2026-12-24"
last_updated: "2026-12-25"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-01-02-papers-authorships"]
tags:
- backlog
- dods
---

# Task: Stage 03: name normalisation

## Description

Implement `03_normalise.md`: Unicode and LaTeX tidying of names, reusing papersite's replacement table, and a normalised blocking key. Raw names stay in their published columns.

## Acceptance Criteria

- [x] Every replacement has a regression case
- [x] Raw `given`/`family` unchanged
- [x] Report of names the tidying could not resolve

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

The `normalise_name` candidate declares its four name inputs as `any`, not `str`. A `str` input is coerced at call time, so YAML-parsed values arrive as `"False"` and `"1989"` and the type information needed to recover them is lost. Declared as `any`, a family name of `No` (parsed by YAML as `False`) is restored to `No` and flagged `yaml_boolean`.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

### 2026-12-25
Implemented `_compute/normalise.py`, `tests/test_normalise.py` and `03_normalise.md`. The tests include the inversion of papersite's `unicode_replacements.yml`. The full run over 385,715 appearances takes about 32 minutes, roughly 8 ms per row, and is linear in rows; the cost is lynguine's per-row compute loop. Upstream stores are byte-identical after the run.

Names the tidying could not resolve, by flag:

| Count | Flag | Example |
|---|---|---|
| 243 | `given:all_caps` | CHUA Tat-Seng |
| 193 | `family:affiliation_suspect` | Rubenstein\*, "Rong Pan Sun Yat-sen" / University |
| 125 | `family:all_caps` | Fajie YUAN |
| 69 | `given:affiliation_suspect` | Qiang Yang Hong Kong University of Science and / Technology |
| 34 | `missing_given` | Zin (given in family) |
| 34 | `family:stray_quote_umlaut` | L"ahner (decoded to Lähner) |
| 15 / 9 | `given:` / `family:parenthetical` | Mark Schmidt (INRIA Paris - Rocquencourt) |
| 11 | `family:yaml_boolean` | Albert No (recovered) |
| 9 | `non_person` | Alzheimer's Disease Neuroimaging Initiative |
| 4 / 1 | `family:` / `given:latex_decoded` | Kotłowski, Bjørn |
| 1 | `family:numeric_name` | Nikita Mishra / 1989 |
| 1 | `missing_family` | Cheng with prefix Zhang |

Two rows have an empty block key: the `1989` family name and the `missing_family` row. Stage 04 must treat empty keys as unblocked rather than as one shared block.
