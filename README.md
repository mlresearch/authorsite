# authorsite

A DODS study that builds a database of authors from all volumes published on PMLR.

- Approach: [mlatcl/dods](https://github.com/mlatcl/dods)
- Tool: [referia](https://github.com/lawrennd/referia) on lynguine
- Design: [`cip/cip0001.md`](cip/cip0001.md)

Stages are chained referia configurations (`NN_name.md`). The data-flow rules are in `tenets/dods/`
and are checked by `tests/test_dataflow_architecture.py`.
