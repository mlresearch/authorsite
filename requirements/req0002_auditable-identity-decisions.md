---
id: "0002"
title: "Every decision that joins or separates authors is recorded and reviewable"
status: "Proposed"
priority: "High"
created: "2026-12-24"
last_updated: "2026-12-24"
related_tenets: ["stores-are-read-or-written", "inherit-along-the-grain"]
stakeholders: ["reviewers curating the database", "PMLR editors", "authors"]
tags: ["identity", "provenance", "review"]
---

# REQ-0002: Every decision that joins or separates authors is recorded and reviewable

## Description

Whenever two name appearances are treated as the same person, or a set of appearances is split into different people, the database records that decision, why it was made, and whether it was automatic or made by a person. A reviewer can see every merge and split behind any author, check it against the evidence, and reverse it. Reversing a decision changes the affected identities and nothing else.

Human decisions persist. When new volumes arrive or the automatic matching changes, earlier human decisions still apply where their evidence is unchanged. Where new evidence makes a decision questionable, the decision is flagged for review rather than overridden or discarded.

**Why this matters**: Automatic name matching will make mistakes in both directions, and many cases (common names, initials) cannot be settled by an algorithm alone. A database whose merges cannot be inspected cannot be corrected or trusted. DODS keeps reviewer edits in their own store, separate from the data they judge (`stores-are-read-or-written`), and requires the move from appearance to author to be an explicit, declared step (`inherit-along-the-grain`).

**Who benefits**: reviewers curating the database; editors and authors who need to correct a wrong attribution.

## Acceptance Criteria

- [ ] For any author, a reviewer can list every appearance attributed to them and the decision that attached each one.
- [ ] Each decision records whether it was automatic or human, who or what made it, when, and the evidence shown.
- [ ] Ambiguous cases are presented to a human; confident cases are applied automatically and remain visible for audit.
- [ ] A human decision survives a re-run and the addition of new volumes when its evidence is unchanged.
- [ ] A human decision whose evidence has changed is flagged for re-review, never silently dropped or overridden.
- [ ] Reversing a decision changes only the identities it affected.
- [ ] Recording decisions never modifies the published record of papers and authors.

## Notes (Optional)

Whether decision records are published, committed or kept local is an open policy question (CIP-0001), since they may include reviewer notes about individuals.

## References

- **Related Tenets**: `tenets/dods/stores-are-read-or-written.md`, `tenets/dods/inherit-along-the-grain.md`
- **Related Requirements**: REQ-0001

## Progress Updates

### 2026-12-24
Requirement created from CIP-0001 with Proposed status.
