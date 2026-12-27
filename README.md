# authorsite

A DODS study that builds a database of authors from all volumes published on PMLR.

- Approach: [mlatcl/dods](https://github.com/mlatcl/dods)
- Tool: [referia](https://github.com/lawrennd/referia) on lynguine
- Design: [`cip/cip0001.md`](cip/cip0001.md)

Stages are chained referia configurations (`NN_name.md`). The data-flow rules are in `tenets/dods/`
and are checked by `tests/test_dataflow_architecture.py`.

## Install and run

Requires Python 3.11 or later (3.13 tested).

```bash
PYTHON=python3.13 ./install_and_run.sh --local --install-only   # editable referia and lynguine from ~/lawrennd
source .venv/bin/activate
pip install pytest
pytest                      # data-flow architecture tests
referia check --root .      # validate stage configs
referia serve --root .      # review UI
referia run --root . --only 00_fetch --compute-profile development --candidate-path _compute/fetch.py --allow-partial --yes   # headless fetch
```

Without `--local` the script installs referia from GitHub. Copy `local.example.yml` to `local.yml` for machine-specific settings.

## Layout

- `NN_<stage>.md`: chained stage configs (repository root).
- `_data/corpus/constants.yml`: frozen study facts. Each stage keeps its knobs in `_data/<stage>/parameters.yml`.
- `_compute/`: pure compute functions that receive data, never paths.
- `files/`: fetched upstream data (`citeproc.yaml` per volume). Ignored by git.
