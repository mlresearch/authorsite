---
id: "0001"
title: "Each PMLR author has a stable identity across runs and new volumes"
status: "Proposed"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
related_tenets: ["stores-are-read-or-written", "configs-carry-the-flow"]
stakeholders: ["PMLR editors", "authors", "users of the author site"]
tags: ["identity", "reproducibility"]
---

# REQ-0001: Each PMLR author has a stable identity across runs and new volumes

## Description

Every author appearance on a PMLR paper resolves to one author identity, and that identity does not change without a reason that someone can see. Re-running the pipeline on unchanged inputs gives the same identities. Adding a newly published volume adds identities for new people and attaches new papers to existing people, but it does not renumber, reuse or silently reassign identities that already exist.

The published record of each paper is preserved as published. Identity is a layer over the record of who appeared on which paper under which name, not a rewrite of it. An author page, a link to an author or a citation of an author identifier stays valid as the database grows.

**Why this matters**: An author database is only useful if its identifiers can be relied on between releases. This follows from the DODS rule that the published record is a read-only input and identity is a separate, owned output (`stores-are-read-or-written`), and from the rule that every change in identity comes from a declared stage rather than a side process (`configs-carry-the-flow`).

**Who benefits**: users who link to author pages; PMLR editors checking an author's record; authors themselves.

## Acceptance Criteria

- [ ] Every author-paper appearance in every listed PMLR volume maps to exactly one author identity.
- [ ] Two runs on the same inputs produce identical identities for every appearance.
- [ ] Adding a volume leaves every pre-existing identity in place; an identity changes only when a recorded decision (REQ-0002) changes it.
- [ ] An identity that is merged into another, or retired, remains resolvable to its successor.
- [ ] Names, author order and paper attribution as published are recoverable unchanged for every paper.
- [ ] Volumes in the PMLR volume list that could not be processed are reported, not omitted silently.

## Notes (Optional)

The source metadata has no ORCID, email or affiliation, so identity rests on names and context. External identifiers may be attached later; they should strengthen identity, not replace it.

## References

- **Related Tenets**: `tenets/dods/stores-are-read-or-written.md`, `tenets/dods/configs-carry-the-flow.md`
- **External Links**: [PMLR](https://proceedings.mlr.press)

## Progress Updates

### 2026-12-24
Requirement created from CIP-0001 with Proposed status.
