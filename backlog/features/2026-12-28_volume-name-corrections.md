---
id: "2026-12-28_volume-name-corrections"
title: "Find names to correct in the volumes by comparing them with DBLP"
status: "Proposed"
priority: "High"
created: "2026-12-28"
last_updated: "2026-12-28"
category: "features"
related_cips: ["0001", "0002"]
owner: "Neil Lawrence"
dependencies: ["2026-12-28_dblp-fetch-match"]
tags:
- backlog
- dods
- names
---

# Task: Find names to correct in the volumes by comparing them with DBLP

## Description

Some author names are wrong in the volumes themselves, most often with the given and family names swapped. Joining the two spellings in the author database hides the fault and leaves the paper's own page, BibTeX and citations wrong. The names should be corrected at source.

DBLP shows where to look. On the papers it shares with us (2026-12-28):

| Difference from DBLP | Names | Papers | Volumes |
|---|---|---|---|
| Same words in a different order (`Jebara Tony`) | 537 | 330 | 79 |
| Same letters, transposed (`Pitor Indyk`) | 13 | 12 | 12 |
| Spacing or hyphens only (`Yufeng`, `Yu-Feng`) | 201 | 193 | 59 |

v245 has 136 of the first kind, v267 has 56, v157 35 and v189 33. The name review (`07_name_forms` to `09_name_review`) looks only at the form of a name, so it misses nearly all of them: 6 of the 537 involve a name or paper in its queue.

A further 321 author appearances match no DBLP author although DBLP has the paper. Many of the ones looked at are misspellings on one side.

Two other faults turned up while testing the author IDs: v316 lists one of its editors twice, and 17 ids are used by two entries in the same volume. In 16 of them the two entries have the same title, so the paper is probably listed twice: 14 in v184 and 2 in v229 (`gieselmann23a`, `rana23a`).

## Acceptance Criteria

- [ ] `07_name_forms` flags names whose word order or letters differ from DBLP's on the same paper, and shows DBLP's version as a suggestion
- [ ] Author appearances that match nobody on a paper DBLP has are flagged too
- [ ] Differences of spacing or hyphens alone are counted but not queued
- [ ] Names in the queue are grouped by paper and volume, so that a volume with many can be checked together
- [ ] Each correction is confirmed against the paper's PDF, not taken from DBLP
- [ ] Decisions already recorded in `name_fixes.yml` are kept
- [ ] Confirmed corrections are handed to a `papersite` task or campaign, which changes the volumes
- [ ] After the next fetch, corrected names have left the queue and kept their IDs

## Implementation Notes

- DBLP is a pointer and not the authority. Some authors do publish with the family name first, and DBLP makes mistakes.
- For swapped names the words on the page may be right and only the `given` and `family` fields wrong, or the other way round. Check both.
- DBLP's matches (`06_dblp_match`) now come before stage 07, so it can read them. `17_two_names_review` also records names a reviewer marks as wrong in the volume.
- Correct names in the volumes only after authorship IDs exist (amendment proposed in CIP-0002) or before any ID is published. Otherwise a corrected name loses its ID.
- The corrections themselves are not made from this repository. Pilot on a few volumes first.

## Related

- CIP: 0001 (name review), 0002 (DBLP evidence)

## Progress Updates

### 2026-12-28
Task created with Proposed status. Nothing has been changed in any volume.
