---
id: "2026-12-24_study-scaffold"
title: "Set up the DODS study scaffold"
status: "Completed"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
category: "infrastructure"
related_cips: ["0001"]
owner: "Neil Lawrence"
dependencies: []
tags:
- backlog
- dods
---

# Task: Set up the DODS study scaffold

## Description

Create the directory layout and environment a referia study needs, modelled on mlatcl/dods-pub-dialogue: `_data/<stage>/parameters.yml`, `_data/corpus/constants.yml`, `_compute/`, `_config.yml`, `local.example.yml`, `pytest.ini`. Record how to install referia and lynguine for this study. Adjust `READ_ONLY_KEYS` and `FORBIDDEN_PATH_ARGS` in `tests/test_dataflow_architecture.py` for this study.

## Acceptance Criteria

- [x] Directory layout matches the example study's conventions
- [x] `pytest` runs (the architecture test passes trivially with no stages)
- [x] README says how to install and run
- [x] No personal data or fetched files are tracked (`files/` ignored)

## Implementation Notes

Follow `tenets/dods/`: the stage reads its inputs and writes only its own output, inherits from its predecessor, and compute functions receive data rather than paths.

## Related

- CIP: 0001

## Progress Updates

### 2026-12-24
Task created on branch `cip0001-author-database`.

Completed on the work branch. Added `_config.yml`, `pytest.ini`, `local.example.yml`, `_compute/`, `_data/corpus/constants.yml`, `install_and_run.sh` and ignore rules. The two stage-presence tests in the architecture test skip until `00_volumes.md` exists. `install_and_run.sh --local` now installs lynguine with its dependencies, because `--no-deps` left python-liquid 3, which lynguine cannot import.
