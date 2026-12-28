"""Candidates for stage ``04_candidates``: one corpus-grain reduction.

``author_candidates`` reads whole appearance columns and groups appearances
that probably name the same person (CIP-0001). Appearances are compared only
inside a block (folded family name and first initial, from ``03_normalise``).
Inside a block each distinct given-name form, such as ``neil d`` or ``n``, is a
node. Forms are merged in three steps:

1. Identical forms are one node.
2. Compatible forms that share at least ``min_shared_coauthors`` coauthor
   blocks on author papers are merged (coauthor evidence).
3. A remaining group whose forms are all compatible with exactly one other
   group is merged into it (name evidence alone). A group that fits two or
   more others stays on its own, and nothing merges into it: it could be any
   of them.

Each cluster gets a confidence band: ``high`` (identical forms or coauthor
evidence only), ``medium`` (a name-only merge, or author papers that split
into separate coauthor communities, a possible homonym), ``ambiguous`` (a
form that fits several groups), ``group`` (a consortium or team, clustered on
its group key rather than blocked) and ``unblocked`` (no block key). Prolific
authors routinely work with disjoint groups, so a coauthor split alone is
not treated as ambiguous.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from _compute._candidate import Spec, candidate, is_missing_scalar
from _compute.normalise import _fold

_TOKEN_SPLIT_RE = re.compile(r"[\s.\-]+")
_BAND_ORDER = ("unblocked", "group", "ambiguous", "medium", "high")


def given_tokens(given: Any) -> Tuple[str, ...]:
    """Folded given-name tokens: ``"Neil D."`` -> ``("neil", "d")``, ``"J.-P."`` -> ``("j", "p")``."""
    if is_missing_scalar(given):
        return ()
    return tuple(t for t in (_fold(p) for p in _TOKEN_SPLIT_RE.split(str(given))) if t)


def _token_compatible(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) == 1 or len(b) == 1:
        return a[0] == b[0]
    return False


def forms_compatible(a: Sequence[str], b: Sequence[str]) -> bool:
    """Whether two given-name forms could name the same person.

    First names must agree, an initial agreeing with any name of that letter.
    Middle names are compared position by position when both forms have them;
    a form without middle names is compatible with one that has them.
    """
    if not a or not b:
        return not a and not b
    if not _token_compatible(a[0], b[0]):
        return False
    return all(_token_compatible(x, y) for x, y in zip(a[1:], b[1:]))


def _specificity(tokens: Sequence[str]) -> Tuple[int, int, str]:
    return (sum(len(t) > 1 for t in tokens), len(tokens), " ".join(tokens))


class _UnionFind:
    def __init__(self, items: Iterable[Any]):
        self.parent = {item: item for item in items}

    def find(self, item: Any) -> Any:
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a: Any, b: Any) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def _coauthor_components(papers: Dict[str, set], min_papers: int) -> int:
    """Count groups of author papers linked by a shared coauthor block, of at least *min_papers*."""
    uf = _UnionFind(papers)
    first_seen: Dict[str, str] = {}
    for paper, coauthors in papers.items():
        for key in coauthors:
            if key in first_seen:
                uf.union(paper, first_seen[key])
            else:
                first_seen[key] = paper
    sizes = Counter(uf.find(p) for p in papers)
    return sum(1 for n in sizes.values() if n >= min_papers)


@candidate(
    "author_candidates",
    Spec(
        inputs={
            "appearances": "sequence",
            "papers": "sequence",
            "roles": "sequence",
            "given_norms": "sequence",
            "name_norms": "sequence",
            "block_keys": "sequence",
            "min_shared_coauthors": "int",
            "editor_coauthors": "bool",
            "homonym_min_papers": "int",
            "paper_ids": "sequence",
            "citeproc_files": "sequence",
            "top_coauthors": "int",
            "group_keys": "sequence",
            "group_names": "sequence",
            "edits": "sequence",
            "pdfs": "sequence",
            "titles": "sequence",
        },
        outputs={
            "appearance_ids": "sequence",
            "cluster_ids": "sequence",
            "appearance_forms": "sequence",
            "appearance_places": "sequence",
            "appearance_names": "sequence",
            "clusters": "sequence",
            "shared_titles": "mapping",
            "n_appearances": "int",
            "n_clusters": "int",
            "band_counts": "mapping",
            "size_counts": "mapping",
        },
        effect="pure",
    ),
    note="Block appearances on the normalised key and group them into candidate authors with confidence bands.",
)
def author_candidates(
    appearances: Sequence[Any],
    papers: Sequence[Any],
    roles: Sequence[Any],
    given_norms: Sequence[Any],
    name_norms: Sequence[Any],
    block_keys: Sequence[Any],
    min_shared_coauthors: int = 1,
    editor_coauthors: bool = False,
    homonym_min_papers: int = 2,
    paper_ids: Sequence[Any] = (),
    citeproc_files: Sequence[Any] = (),
    top_coauthors: int = 5,
    group_keys: Sequence[Any] = (),
    group_names: Sequence[Any] = (),
    edits: Sequence[Any] = (),
    pdfs: Sequence[Any] = (),
    titles: Sequence[Any] = (),
) -> Dict[str, Any]:
    """Return a cluster id for every appearance and one summary record per cluster.

    Each record lists its member given-name ``forms``, the clusters an
    ambiguous form ``fits``, its author ``papers`` as ``<volume>/<id>``
    proceedings paths (when *paper_ids* and *citeproc_files* are given) and
    its most frequent ``coauthors``, as evidence for review. When *edits* and
    *pdfs* are given, ``paper_edits`` and ``paper_pdfs`` run parallel to
    ``papers`` with each paper's edit link and PDF link.

    Appearances with a *group_keys* entry (consortia and teams from
    ``03_normalise``) form one ``group:<key>`` cluster per key, in band
    ``group``, whatever their spelling; they take no part in person blocking.

    ``appearance_forms``, ``appearance_places`` and ``appearance_names`` run
    parallel to ``appearance_ids``: the name form (empty when unblocked or a
    group), where it was published (``v1/a07a`` for an author,
    ``v1/#editors`` for an editor) and the normalised name. ``15_authors``
    gives each author on each paper a permanent ID from these. A place that two
    papers of a volume share does not tell them apart, so ``shared_titles``
    gives those papers' titles.
    """
    appearances = [str(a) for a in appearances]
    papers = [str(p) for p in papers]
    roles = [str(r) for r in roles]
    given_norms = list(given_norms)
    name_norms = ["" if is_missing_scalar(n) else str(n) for n in name_norms]
    block_keys = ["" if is_missing_scalar(b) else str(b) for b in block_keys]
    n = len(appearances)
    if not all(len(col) == n for col in (papers, roles, given_norms, name_norms, block_keys)):
        raise ValueError("author_candidates: input columns differ in length")
    paper_ids = list(paper_ids)
    citeproc_files = list(citeproc_files)
    if (paper_ids or citeproc_files) and not (len(paper_ids) == len(citeproc_files) == n):
        raise ValueError("author_candidates: paper_ids and citeproc_files must match appearances")
    paper_path: Dict[str, str] = {}
    for i in range(len(paper_ids)):
        if is_missing_scalar(paper_ids[i]) or is_missing_scalar(citeproc_files[i]):
            continue
        volume = str(citeproc_files[i]).rsplit("/", 1)[-1].removesuffix(".yaml")
        paper_path.setdefault(papers[i], f"{volume}/{paper_ids[i]}")

    def _column(values: Sequence[Any], name: str) -> List[str]:
        values = ["" if is_missing_scalar(v) else str(v) for v in values]
        if values and len(values) != n:
            raise ValueError(f"author_candidates: {name} must match appearances")
        return values or [""] * n

    group_keys = _column(group_keys, "group_keys")
    group_names = _column(group_names, "group_names")
    edits = _column(edits, "edits")
    pdfs = _column(pdfs, "pdfs")
    titles = _column(titles, "titles")
    at_place = Counter(paper_path.values())
    shared_titles = {papers[i]: titles[i] for i in range(n)
                     if titles[i] and at_place[paper_path.get(papers[i], "")] > 1}
    paper_links: Dict[str, Tuple[str, str]] = {}
    for i in range(n):
        paper_links.setdefault(papers[i], (edits[i], pdfs[i], titles[i]))
    block_keys = ["" if group_keys[i] else block_keys[i] for i in range(n)]

    tokens = [given_tokens(g) for g in given_norms]
    family = [b.split("|", 1)[0] for b in block_keys]
    form = [f"{family[i]}|{' '.join(tokens[i])}" if block_keys[i] else "" for i in range(n)]

    # Coauthor blocks per (paper, role); editors share a list repeated on every paper.
    on_paper: Dict[Tuple[str, str], List[int]] = defaultdict(list)
    for i in range(n):
        if block_keys[i]:
            on_paper[(papers[i], roles[i])].append(i)
    evidence_roles = {"author", "editor"} if editor_coauthors else {"author"}

    form_rows: Dict[str, List[int]] = defaultdict(list)
    form_coauthors: Dict[str, set] = defaultdict(set)
    form_papers: Dict[str, Dict[str, set]] = defaultdict(dict)
    for i in range(n):
        if not form[i]:
            continue
        form_rows[form[i]].append(i)
        if roles[i] in evidence_roles:
            others = {block_keys[j] for j in on_paper[(papers[i], roles[i])] if j != i}
            form_coauthors[form[i]] |= others
            if roles[i] == "author":
                form_papers[form[i]].setdefault(papers[i], set()).update(others)

    block_forms: Dict[str, List[str]] = defaultdict(list)
    for f in form_rows:
        block_forms[block_keys[form_rows[f][0]]].append(f)

    uf = _UnionFind(form_rows)
    name_merged: set = set()
    multi_fit: set = set()
    fit_targets: Dict[str, set] = {}
    for forms in block_forms.values():
        forms.sort()
        toks = {f: tokens[form_rows[f][0]] for f in forms}
        pairs = [(a, b) for k, a in enumerate(forms) for b in forms[k + 1:]
                 if forms_compatible(toks[a], toks[b])]
        # Every form in a group stays compatible with every other, so an
        # initial cannot chain two different full names together.
        compatible = set(pairs) | {(b, a) for a, b in pairs}
        groups: Dict[str, List[str]] = {f: [f] for f in forms}

        def _fit(g: str, h: str) -> bool:
            return all((a, b) in compatible for a in groups[g] for b in groups[h])

        evidence = sorted(
            ((len(form_coauthors[a] & form_coauthors[b]), a, b) for a, b in pairs),
            reverse=True)
        for shared, a, b in evidence:
            if shared < min_shared_coauthors:
                break
            ga, gb = uf.find(a), uf.find(b)
            if ga != gb and _fit(ga, gb):
                uf.union(ga, gb)
                root = uf.find(ga)
                groups[root] = groups.pop(ga if root == gb else gb) + groups.pop(root)
        # Name-only merges act on the groups left by coauthor evidence. A group
        # that fits several others stays apart, and nothing merges into it.
        fits: Dict[str, set] = {
            g: {h for h in groups if h != g and all(
                (a, b) in compatible for a in groups[g] for b in groups[h])}
            for g in groups
        }
        several = {g for g in groups if len(fits[g]) > 1}
        for g in several:
            multi_fit.update(groups[g])
            fit_targets[g] = set(fits[g])
        for g in groups:
            if g in several or len(fits[g]) != 1:
                continue
            h = next(iter(fits[g]))
            if h not in several:
                name_merged.update(groups[g])
                uf.union(g, h)

    members: Dict[str, List[str]] = defaultdict(list)
    for f in form_rows:
        members[uf.find(f)].append(f)

    for forms in members.values():
        forms.sort(key=lambda f: _specificity(tokens[form_rows[f][0]]), reverse=True)
    cid_of_root = {root: forms[0] for root, forms in members.items()}

    def _evidence(rows: List[int], author_papers: Dict[str, set]) -> Dict[str, Any]:
        coauthors: Counter = Counter()
        for i in rows:
            if roles[i] == "author":
                coauthors.update(name_norms[j] for j in on_paper[(papers[i], roles[i])] if j != i)
        ordered = sorted(author_papers, key=lambda p: paper_path.get(p, p))
        return {
            "papers": [paper_path.get(p, p) for p in ordered],
            "paper_titles": [paper_links[p][2] for p in ordered],
            "paper_edits": [paper_links[p][0] for p in ordered],
            "paper_pdfs": [paper_links[p][1] for p in ordered],
            "coauthors": [name for name, _ in coauthors.most_common(top_coauthors)],
        }

    cluster_of = [""] * n
    clusters: List[Dict[str, Any]] = []
    for root, forms in members.items():
        cid = forms[0]
        rows = [i for f in forms for i in form_rows[f]]
        for i in rows:
            cluster_of[i] = cid
        author_papers: Dict[str, set] = {}
        for f in forms:
            for paper, coauthors in form_papers[f].items():
                author_papers.setdefault(paper, set()).update(coauthors)
        reasons: List[str] = []
        if any(f in multi_fit for f in forms):
            reasons.append("fits_several")
        if _coauthor_components(author_papers, homonym_min_papers) > 1:
            reasons.append("coauthor_split")
        if any(f in name_merged for f in forms):
            reasons.append("name_only_merge")
        band = "ambiguous" if "fits_several" in reasons else ("medium" if reasons else "high")
        record = _cluster_record(cid, rows, forms, band, reasons, block_keys,
                                 name_norms, papers, roles, author_papers)
        record["forms"] = list(forms)
        record["fits"] = sorted({cid_of_root[uf.find(h)] for h in fit_targets.get(root, ())})
        record.update(_evidence(rows, author_papers))
        clusters.append(record)

    group_rows: Dict[str, List[int]] = defaultdict(list)
    for i in range(n):
        if group_keys[i]:
            group_rows[group_keys[i]].append(i)
    for key, rows in group_rows.items():
        cid = f"group:{key}"
        for i in rows:
            cluster_of[i] = cid
        author_papers = {papers[i]: set() for i in rows if roles[i] == "author"}
        record = _cluster_record(cid, rows, [], "group", ["non_person"], block_keys,
                                 name_norms, papers, roles, author_papers)
        record["name"] = Counter(group_names[i] for i in rows).most_common(1)[0][0]
        record.update({"forms": [], "fits": []}, **_evidence(rows, author_papers))
        clusters.append(record)

    for i in range(n):
        if not form[i] and not group_keys[i]:
            cid = f"unblocked:{appearances[i]}"
            cluster_of[i] = cid
            author_papers = {papers[i]: set()} if roles[i] == "author" else {}
            record = _cluster_record(cid, [i], [], "unblocked", ["empty_block_key"],
                                     block_keys, name_norms, papers, roles, author_papers)
            record.update({"forms": [], "fits": []}, **_evidence([i], author_papers))
            clusters.append(record)

    clusters.sort(key=lambda c: c["cluster_id"])
    sizes = Counter(c["n_appearances"] for c in clusters)
    bands = Counter(c["band"] for c in clusters)
    return {
        "appearance_ids": appearances,
        "cluster_ids": cluster_of,
        "appearance_forms": form,
        "appearance_places": [
            f"{_volume(papers[i])}/#editors" if roles[i] == "editor" else paper_path.get(papers[i], papers[i])
            for i in range(n)],
        "appearance_names": name_norms,
        "clusters": clusters,
        "shared_titles": shared_titles,
        "n_appearances": n,
        "n_clusters": len(clusters),
        "band_counts": {b: bands.get(b, 0) for b in _BAND_ORDER},
        "size_counts": {str(k): sizes[k] for k in sorted(sizes)},
    }


def _volume(paper: str) -> str:
    """Volume of a paper key: ``"v362.yaml:1"`` -> ``"v362"``."""
    return paper.split(":", 1)[0].removesuffix(".yaml")


def _cluster_record(cid, rows, forms, band, reasons, block_keys, name_norms, papers, roles,
                    author_papers) -> Dict[str, Any]:
    names = Counter(name_norms[i] for i in rows)
    return {
        "cluster_id": cid,
        "block_key": block_keys[rows[0]],
        "name": names.most_common(1)[0][0],
        "variants": sorted(names),
        "n_forms": len(forms),
        "n_appearances": len(rows),
        "n_papers": len(author_papers),
        "n_volumes_edited": len({papers[i].split(":", 1)[0] for i in rows if roles[i] == "editor"}),
        "band": band,
        "reasons": reasons,
    }
