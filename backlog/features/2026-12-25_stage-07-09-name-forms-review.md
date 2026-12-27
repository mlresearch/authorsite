---
id: "2026-12-25_stage-07-09-name-forms-review"
title: "Stages 07-09: flagged name forms and review at source"
status: "Completed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "features"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: ["2026-12-24_stage-03-normalise"]
tags:
- backlog
- dods
---

# Task: Stages 07-09: flagged name forms and review at source

## Description

Give the reviewer a worklist of published names that carry a normalisation flag (affiliations or consortia in name fields, all-caps surnames, YAML booleans, stray quotes, parentheticals, missing given names), with a PDF link and a proceedings-page link for each example paper.

## Acceptance Criteria

- [x] `07_name_forms` groups flagged appearances by published form (side branch off `03_normalise`; `latex_decoded` ignored).
- [x] `08_name_queue` explodes them to one row per form with example papers, edit links and PDF links.
- [x] `09_name_review` records `fix_at_source`, `not_a_person`, `leave_as_published` or `defer` with the correct name, in the committed `name_fixes.yml`.
- [x] `PDF` carried through `02_authorships` so the link matches each volume's layout.
- [x] Tests for `flagged_forms`; architecture test passes.

## Implementation Notes

Names are corrected in the volume repositories through each paper's edit link and arrive on the next fetch. No stage rewrites a name. The full corpus yields 451 flagged forms.

## Progress Updates

### 2026-12-25
Implemented and run on the full corpus. 150 tests pass.

Consortia and PDFs added. A non-person flag now proposes a group: `03_normalise` derives `group_name` and `group_key`, `04_candidates` clusters group appearances in a `group` band apart from people, and `09_name_review` offers a `group` decision with a suggested canonical name. Every example paper now has its own PDF, proceedings and edit links (new tab). A Fetch PDFs button downloads a row's PDFs into the gitignored `files/pdf/` and shows them in collapsed viewers; the button status is written to a gitignored cache store (`_name_review_pdf_cache.yml.gz`, `_review_pdf_cache.yml.gz`), so `name_fixes.yml` and `decisions.yml` stay clean. Group pages in `10_authors` are still to be built. 155 tests pass.

Group pages built in three new stages rather than in the author stage. Each group form in `08_name_queue` now carries `group_papers` (title, venue, year, proceedings page, PDF). `10_groups` collects forms confirmed as `group` in `09_name_review` into one record per group, merging spellings confirmed under one name; `11_group_pages` explodes it to one row per group with a rendered page; `12_group_notes` shows the pages and records homepage, description and notes in the committed `group_notes.yml`. With `include_proposed_groups: true` the full corpus gives 7 proposed groups (ADNI merges three spellings); the default is `false`, so no group exists until a reviewer confirms one. While none is confirmed, `12_group_notes` fails to load because of a lynguine bug with list-valued constants on an empty input (lawrennd/lynguine#150). 172 tests pass.
