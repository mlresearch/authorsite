---
id: "0003"
title: "The generated author site builds in bounded time as the corpus grows"
status: "Proposed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
related_tenets: ["configs-carry-the-flow"]
stakeholders: ["maintainers publishing the site", "PMLR editors", "authors"]
tags: ["site", "scale", "views"]
---

# REQ-0003: The generated author site builds in bounded time as the corpus grows

## Description

A full build of the author site, with one page per author and the supporting index pages, completes in a time that a maintainer can wait for, and that grows roughly linearly with the number of authors and papers. Adding a PMLR volume does not make the next full build disproportionately slower, and a full build never needs to be abandoned for lack of time or memory.

The target for the current corpus (about 40,700 papers, about 177,000 author appearances and 209,000 editor appearances, and about 75,000 candidate authors before review merges) is a full build in under 15 minutes on a maintainer's laptop. The target is a budget to be confirmed against a measured build, not a prediction.

**Why this matters**: An author page is a view over the author store, and a view that is expensive to regenerate gets regenerated rarely. Then corrections made in review take a long time to appear, and maintainers stop checking the site. Static-site generators handle tens of thousands of simple pages well, but they slow sharply, in the worst case quadratically, when each page searches the whole corpus at render time. The joins belong in the pipeline, where they are computed once and recorded, not in the page templates, where they are repeated for every page.

**Who benefits**: maintainers who publish the site after each review round; authors and editors who want a correction to appear promptly.

## Acceptance Criteria

- [ ] A full build of the site for the current corpus completes within the agreed budget (initially 15 minutes) on a maintainer's laptop, and the measured time is recorded.
- [ ] Build time is measured at three or more corpus sizes (for example 5,000, 20,000 and 75,000 author pages), and the growth is no worse than roughly linear.
- [ ] Rendering an author page needs only data prepared for that author. It does not search or filter the whole author or authorship store.
- [ ] Peak memory for a full build stays within what a maintainer's laptop provides.
- [ ] Adding a volume and rebuilding stays within the same budget.

## Notes (Optional)

Evidence behind the budget (2026-12-25 estimate): a build with per-author data prepared by the pipeline is expected to take roughly 2 to 5 minutes for 45,000 pages; moderate Liquid lookups roughly 5 to 15 minutes; templates that filter the whole store on every page could take hours. The first version of this estimate used the local `v*/_posts` checkouts (about 29,000 papers and 48,000 distinct name strings). The first full pipeline run is about 40% larger in papers and gives about 75,000 candidate authors (CIP-0001, open question 4), so scale those figures by about 1.5. A synthetic benchmark at several sizes will replace the estimate.

The requirement is about the outcome. How the pipeline prepares per-author data, and which site generator is used, are design decisions for CIP-0001 (Views) or a later CIP. This requirement does not constrain them.

## References

- **Related Tenets**: `tenets/dods/configs-carry-the-flow.md`
- **Related Requirements**: REQ-0001, REQ-0002
- **Related CIPs**: CIP-0001 (Views)

## Progress Updates

### 2026-12-25
Requirement created from the build-time estimate for a Jekyll author site, with Proposed status.

### 2026-12-25 (later)
Corpus figures updated to the first full pipeline run (40,725 papers; about 75,000 candidate authors). The earlier figures came from the local checkouts, which are incomplete.
