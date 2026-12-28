"""Candidate for stage ``15_authors``: stable author IDs.

``resolve_authors`` turns the candidate clusters of ``04_candidates``, the
decisions of ``14_review`` and DBLP's evidence into author identities
(CIP-0001, CIP-0002, REQ-0001 and REQ-0002). It is given what it wrote last
time and builds on it, so an ID, once given, is stored rather than recomputed.

There are three layers:

*Authorships*
    One author on one paper, or one editor of one volume. Each has a permanent
    ID, whoever the author turns out to be (see ``authorships``).
*Authors*
    An author ID holds a set of authorships. ``auto`` memberships come from
    DBLP (see ``dblp_rules``) or, where it says nothing, from clusters whose
    band is in *accept_bands*. They are only ever added to. ``human`` ones come
    from a decision in ``14_review``. They override ``auto`` while the decision
    stands and go when it is withdrawn, which uncovers ``auto`` again.
*Links*
    Two author IDs that are one person (see ``links``). Merging is a link and
    moves nothing, so it can be undone.

Nothing is guessed. An authorship in a cluster that nobody has decided, whose
decision is stale, or that two people could claim gets no author; its
``attributions`` entry says why.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Any, Container, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.authorships import EDITORS, Authorship, identify_authorships, opaque_id, renamed
from _compute.dblp_rules import Evidence, apply_dblp, disagreement, pick
from _compute.links import REVIEWER, Links, Pair, People, main_id, pair
from _compute.review import UNDECIDED, evidence_fingerprint, matches_by_cluster

Human = Tuple[str, str, str]  # (author ID, cluster, decision)


def mint_id(key: str, taken: Container[str] = ()) -> str:
    """An opaque author ID from a founding key."""
    return opaque_id("a", key, taken)


def _records(value: Any) -> List[Dict[str, Any]]:
    if is_missing_scalar(value) or not isinstance(value, (list, tuple)):
        return []
    return [v for v in value if isinstance(v, dict)]


def _majority(counts: Counter, prefer: Optional[str] = None) -> str:
    if prefer in counts:
        return prefer
    return min(counts, key=lambda k: (-counts[k], k))


class _Registry:
    """The stored authors: who exists, and the two layers of memberships."""

    def __init__(self, previous: Sequence[Dict[str, Any]]):
        self.meta: Dict[str, Dict[str, Any]] = {}
        self.founded: Dict[str, List[str]] = defaultdict(list)
        self.new: Set[str] = set()
        self.auto: Dict[str, str] = {}  # authorship -> author
        self.made_by: Dict[str, str] = {}  # "cluster", "dblp:<person>", "coauthor:<person>" or "coverage:<person>"
        self.since: Dict[str, str] = {}
        self.human: Dict[str, Human] = {}
        self.human_since: Dict[Tuple[str, Human], str] = {}
        for record in previous:
            aid = str(record["author_id"])
            self.founded[str(record["founded_on"])].append(aid)
            self.meta[aid] = {k: record.get(k) for k in ("founded_on", "minted_on", "founded_with", "name", "successor")}
            for entry in record.get("auto") or []:
                for a in entry["authorships"]:
                    self.auto[a], self.made_by[a], self.since[a] = aid, entry["made_by"], entry["on"]
            for entry in record.get("human") or []:
                by = (aid, entry["cluster_id"], entry["decision"])
                for a in entry["authorships"]:
                    self.human[a] = by
                    self.human_since[(a, by)] = entry["on"]

    def identity_for(self, key: str, on: str, forbidden: Container[str] = ()) -> str:
        """The ID founded on *key*, minting one if there is none outside *forbidden*."""
        for aid in self.founded.get(key, ()):
            if aid not in forbidden:
                return aid
        aid = mint_id(key, taken=self.meta)
        self.meta[aid] = {"founded_on": key, "minted_on": on}
        self.founded[key].append(aid)
        self.new.add(aid)
        return aid

    def give(self, authorship: str, aid: str, made_by: str, on: str) -> None:
        """Add an automatic membership; one already there is left alone."""
        if authorship not in self.auto:
            self.auto[authorship], self.made_by[authorship], self.since[authorship] = aid, made_by, on


@candidate(
    "resolve_authors",
    Spec(
        inputs={
            "appearance_ids": "sequence",
            "cluster_ids": "sequence",
            "appearance_forms": "sequence",
            "appearance_places": "sequence",
            "appearance_names": "sequence",
            "clusters": "sequence",
            "shared_titles": "dict",
            "decision_clusters": "sequence",
            "decisions": "sequence",
            "decided_fingerprints": "sequence",
            "previous_authorships": "sequence",
            "previous_authors": "sequence",
            "previous_links": "sequence",
            "accept_bands": "sequence",
            "matched_appearances": "sequence",
            "matched_pids": "sequence",
            "matched_people": "sequence",
            "paper_orcids": "sequence",
            "matched_release": "str",
            "min_dblp_coverage": "float",
            "on_date": "str",
        },
        outputs={
            "authorships": "sequence",
            "authors": "sequence",
            "links": "sequence",
            "mapped_appearances": "sequence",
            "authorship_ids": "sequence",
            "author_ids": "sequence",
            "attributions": "sequence",
            "issues": "sequence",
            "n_authorships": "int",
            "n_authors": "int",
            "n_people": "int",
            "n_resolved": "int",
            "n_unresolved": "int",
            "attribution_counts": "mapping",
            "status_counts": "mapping",
            "issue_counts": "mapping",
        },
        effect="read-io",
    ),
    note="Resolve candidate clusters, decisions and DBLP's evidence into stored, stable author IDs.",
)
def resolve_authors(
    appearance_ids: Sequence[Any],
    cluster_ids: Sequence[Any],
    appearance_forms: Sequence[Any],
    appearance_places: Sequence[Any],
    appearance_names: Sequence[Any],
    clusters: Sequence[Dict[str, Any]],
    shared_titles: Any = None,
    decision_clusters: Sequence[Any] = (),
    decisions: Sequence[Any] = (),
    decided_fingerprints: Sequence[Any] = (),
    previous_authorships: Any = None,
    previous_authors: Any = None,
    previous_links: Any = None,
    accept_bands: Sequence[str] = ("high",),
    matched_appearances: Sequence[Any] = (),
    matched_pids: Sequence[Any] = (),
    matched_people: Sequence[Any] = (),
    paper_orcids: Sequence[Any] = (),
    matched_release: str = "",
    min_dblp_coverage: float = 0.8,
    on_date: Any = None,
) -> Dict[str, Any]:
    """Return authorships, authors and links, and an author or a reason for none per authorship.

    ``authorship_ids`` runs parallel to ``mapped_appearances``. ``author_ids``
    and ``attributions`` run parallel to ``authorships``. An author ID is empty
    where an authorship is unresolved, and the person it belongs to is the
    author record's ``person``. ``attributions`` says how each was settled:
    ``human``; ``dblp`` (DBLP names the person on this paper), ``coauthor`` or
    ``coverage`` (DBLP lacks the paper, and it joined the one person in its
    cluster); ``cluster`` (clustering alone); ``kept`` (an earlier ID stands
    although it would not be given today); ``absent`` (no longer listed on the
    paper); or, when unresolved, ``undecided``, ``not_reviewed``, ``deferred``,
    ``stale``, ``homonym``, ``conflict``, ``join_unresolved``,
    ``dblp_unmatched``, ``dblp_split``, ``dblp_unsure``,
    ``same_name_on_paper``, ``group`` or ``unblocked``.

    The *matched_* columns are the row written by ``06_dblp_match``. Without
    them only clustering and decisions are used. *on_date* (``YYYY-MM-DD``)
    overrides today's date, for tests.
    """
    ids = [str(a) for a in appearance_ids]
    n = len(ids)
    clusters_of = [str(c) for c in cluster_ids]
    forms = ["" if is_missing_scalar(f) else str(f) for f in appearance_forms]
    places = [str(p) for p in appearance_places]
    names = ["" if is_missing_scalar(x) else str(x) for x in appearance_names]
    if not all(len(col) == n for col in (clusters_of, forms, places, names)):
        raise ValueError("resolve_authors: appearance columns differ in length")
    decision_clusters = [str(c) for c in decision_clusters]
    labels = [clean_str(d) or UNDECIDED for d in decisions]
    stamps = [clean_str(f) for f in decided_fingerprints]
    if not len(decision_clusters) == len(labels) == len(stamps):
        raise ValueError("resolve_authors: decision columns differ in length")
    today = clean_str(on_date) or date.today().isoformat()
    accept = {str(b) for b in accept_bands or ()}

    authorship_ids, authorships = identify_authorships(
        ids, forms, places, names, None if is_missing_scalar(shared_titles) else shared_titles,
        previous_authorships, today)
    table = {a.id: a for a in authorships}
    cluster_of = dict(zip(reversed(authorship_ids), reversed(clusters_of)))  # an editor's first appearance wins

    by_id = {str(c["cluster_id"]): c for c in clusters}
    queued = set(decision_clusters)
    decided = {c: (d, s) for c, d, s in zip(decision_clusters, labels, stamps) if d != UNDECIDED}
    registry = _Registry(_records(previous_authors))
    auto = registry.auto
    evidence = Evidence(ids, authorship_ids, matched_appearances, matched_pids, matched_people,
                        paper_orcids, matched_release)
    matches = matches_by_cluster(clusters_of, places, matched_pids, matched_people) if len(matched_pids) else {}
    issues: List[Dict[str, str]] = []

    def dblp_people(cid: str) -> List[str]:
        return sorted(matches[cid].people) if cid in matches else []

    def issue(kind: str, cluster: str, detail: str) -> None:
        issues.append({"kind": kind, "cluster_id": cluster, "detail": detail})

    # Two authors of one paper with one name form are two people, or a name
    # listed twice by mistake. Only DBLP naming a different person for each
    # can tell which.
    alike: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for a in authorships:
        if a.present and a.form:
            alike[(a.paper, a.form)].append(a.id)
    twice: Set[str] = set()
    for same in alike.values():
        if len(same) > 1 and len(evidence.people(same)) < len(same):
            twice.update(same)

    held_by: Dict[str, List[str]] = defaultdict(list)
    team: Dict[str, Set[str]] = defaultdict(set)
    for a in authorships:
        if a.present and a.form:
            team[a.paper].add(cluster_of[a.id])
            if a.id not in twice:
                held_by[cluster_of[a.id]].append(a.id)

    # A decision outlives its evidence, not its withdrawal: what it did is kept
    # when it is unchanged but stale, or when its cluster no longer exists.
    def stands(cid: str, label: str) -> bool:
        if cid in decided:
            return decided[cid][0] == label
        return cid not in by_id and cid not in queued

    kept = {a: entry for a, entry in registry.human.items() if stands(entry[1], entry[2])}
    links = Links(previous_links)
    links.drop_reviewer(stands)
    known = People(links.standing(set()))

    human: Dict[str, Human] = {}
    human_links: Set[Tuple[Pair, str]] = set()
    refused: Set[Pair] = set()
    reason: Dict[str, str] = {}
    released: Set[str] = set()  # a homonym decision takes the ID away
    identity: Dict[str, str] = {}
    joins: Dict[str, str] = {}
    for_dblp: Dict[str, List[str]] = {}
    current: Set[str] = set()  # clusters whose decision was applied afresh

    def keep(cid: str, why: str) -> None:
        """Leave existing IDs alone; anything new in the cluster is unresolved."""
        for a in held_by[cid]:
            reason[a] = why

    def auto_ids(held: Iterable[str]) -> Counter:
        return Counter(auto[a] for a in held if a in auto)

    def link_by_reviewer(aids: Iterable[str], cid: str, label: str) -> None:
        first, *others = sorted(aids)
        for other in others:
            human_links.add((pair(first, other), f"{REVIEWER}{cid}:{label}"))

    def one_author(cid: str, label: str, forbidden: Set[str] = frozenset()) -> List[str]:
        """Give the whole of a cluster to one author, or to the IDs it already has."""
        held = held_by.get(cid, [])
        now: Dict[str, str] = {}
        for a in held:
            aid = kept[a][0] if a in kept and (kept[a][1:] == (cid, label) or kept[a][1] not in by_id) else auto.get(a)
            if aid and aid not in forbidden:
                now[a] = aid
        counts = Counter(now.values())
        by_form: Dict[str, Counter] = defaultdict(Counter)
        for a, aid in now.items():
            by_form[table[a].form][aid] += 1
        if not counts:
            counts[registry.identity_for(cid, today, forbidden)] = 1
        for a in held:
            human[a] = (now.get(a) or pick(table[a].form, counts, by_form), cid, label)
        founder = next((a for a in registry.founded.get(cid, ()) if a not in forbidden), None)
        identity[cid] = _majority(counts, founder)
        return sorted(counts)

    for cid in sorted(by_id):
        cluster = by_id[cid]
        held = held_by.get(cid, [])
        if not held and cid not in decided:
            continue  # a group, no block key, or only names listed twice on a paper
        if cid in decided:
            label, stamp = decided[cid]
            if not stamp or stamp != evidence_fingerprint(cluster, dblp_people(cid)):
                issue("stale", cid, label)
                keep(cid, "stale")
                if label == "homonym":
                    released.update(held)
                continue
            current.add(cid)
            fits = [held_by.get(str(f), []) for f in cluster.get("fits") or []]
            against = disagreement(label, held, fits, held_by.get(label.partition(":")[2], []), evidence, table)
            if against:
                issue("dblp_disagrees", cid, f"{label}: {against}")
            if label == "confirm":
                link_by_reviewer(one_author(cid, label), cid, label)
            elif label == "separate":
                theirs = {aid for other in fits for aid in auto_ids(other)}
                refused |= {pair(a, b) for a in one_author(cid, label, theirs) for b in theirs}
            elif label == "split_forms":
                order = [str(f) for f in cluster.get("forms") or []]
                claims_of = {f: auto_ids(a for a in held if table[a].form == f) for f in order}
                owner: Dict[str, str] = {}
                for f in order:
                    for aid in claims_of[f]:
                        if aid not in owner or registry.meta[aid]["founded_on"] == f:
                            owner[aid] = f
                split = []
                for f in order:
                    mine = Counter({a: k for a, k in claims_of[f].items() if owner[a] == f})
                    others = {a for a, o in owner.items() if o != f}
                    aid = _majority(mine) if mine else registry.identity_for(f, today, others)
                    owner[aid] = f
                    split.append(aid)
                    human.update({a: (aid, cid, label) for a in held if table[a].form == f})
                refused |= {pair(a, b) for a in split for b in split if a != b}
            elif label.startswith("join:"):
                joins[cid] = label[len("join:"):]
            elif label == "homonym":
                released.update(held)
                keep(cid, "homonym")
            elif label == "defer":
                keep(cid, "deferred")
            else:
                issue("unknown_decision", cid, label)
                keep(cid, "undecided")
            continue
        accepted = cluster.get("band") in accept
        n_papers = sum(not table[a].paper.endswith(EDITORS) for a in held)
        seen_by_dblp = any(a in evidence.pid for a in held) or (
            any(a in evidence.unsure for a in held) and not (accepted and n_papers == 1))
        if (accepted or seen_by_dblp) and any(a in kept for a in held):
            issue("stale", cid, "holds names decided under a cluster that no longer exists")
            keep(cid, "stale")
        elif seen_by_dblp:
            for_dblp[cid] = held
        elif accepted:
            claims = auto_ids(held)
            if not known.same(claims):
                issue("conflict", cid, "already holds " + ", ".join(sorted(claims)))
                keep(cid, "conflict")
                continue
            by_form: Dict[str, Counter] = defaultdict(Counter)
            for a in held:
                if a in auto:
                    by_form[table[a].form][auto[a]] += 1
            if not claims:
                claims[registry.identity_for(cid, today)] = 1
            identity[cid] = _majority(claims)
            for a in held:
                registry.give(a, pick(table[a].form, claims, by_form), "cluster", today)
        else:
            undecided = cid in queued or cluster.get("band") == "ambiguous"
            keep(cid, "undecided" if undecided else "not_reviewed")

    def commit_links() -> None:
        for (a, b), made_by in sorted(human_links):
            links.add(a, b, made_by, was.made.get((a, b), {}).get(made_by, today))

    # The reviewer's links are made again from the decisions that stand.
    was = links.drop_reviewer(lambda cid, label: cid not in current)
    commit_links()
    confirmed = {c: held_by.get(c, []) for c in current if decided[c][0] in ("confirm", "split_forms")}
    in_use = {human[a][0] if a in human else auto.get(a) for held in held_by.values() for a in held} - {None}
    by_dblp, why_not = apply_dblp(evidence, table, for_dblp, confirmed, human, registry, links, refused, team,
                                  in_use, float(min_dblp_coverage), today, issue)
    identity.update(by_dblp)
    reason.update(why_not)

    for cid in sorted(joins):
        path, target = [cid], joins[cid]
        while target in joins and target not in path:
            path.append(target)
            target = joins[target]
        if target not in identity or target in path:
            issue("join_unresolved", cid, f"{joins[cid]} has no accepted identity")
            keep(cid, "join_unresolved")
            made_by = f"{REVIEWER}{cid}:join:{joins[cid]}"
            human_links.update((p, made_by) for p, makers in was.made.items() if made_by in makers)
            continue
        label = f"join:{joins[cid]}"
        own = one_author(cid, label)
        link_by_reviewer({*own, identity[target]}, cid, label)
    commit_links()

    holders: Dict[str, List[str]] = defaultdict(list)
    for cid, aid in identity.items():
        holders[aid].append(cid)
    for aid, cids in sorted(holders.items()):
        if len(cids) > 1 and any(c not in by_dblp for c in cids[1:]):
            issue("shared", cids[0], f"{aid} is also held by " + ", ".join(cids[1:]))
    for cid, (label, _) in sorted(decided.items()):
        if cid not in by_id:
            issue("orphaned", cid, label)
    for a in authorships:
        if renamed(a) and a.id in auto:
            issue("renamed", cluster_of[a.id], f"{a.id} on {a.paper} was given to {a.first_name}, now {a.name}")

    for a, entry in kept.items():
        human.setdefault(a, entry)
    for a in released:
        human.pop(a, None)

    author_ids: List[str] = []
    attributions: List[str] = []
    for a in authorships:
        aid, how = "", ""
        if not a.present:
            how = "absent"
        elif not a.form:
            how = "group" if cluster_of[a.id].startswith("group:") else "unblocked"
        elif a.id in twice:
            how = "same_name_on_paper"
        elif a.id in human:
            aid, how = human[a.id][0], "kept" if a.id in reason else "human"
        elif a.id in auto and a.id not in released:
            aid, how = auto[a.id], "kept" if a.id in reason else registry.made_by[a.id].partition(":")[0]
        else:
            how = reason[a.id]
        author_ids.append(aid)
        attributions.append(how)

    people = People(links.standing(refused))
    pids_of: Dict[str, Set[str]] = defaultdict(set)
    for a, aid in zip(authorships, author_ids):
        if aid and a.id in evidence.pid:
            pids_of[aid].add(evidence.pid[a.id])
    for (a, b), makers in sorted(links.made.items()):
        if any(m.startswith("dblp:") for m in makers) and pids_of[a] and pids_of[b] and not pids_of[a] & pids_of[b]:
            issue("link_unsupported", str(registry.meta[a]["founded_on"]), f"DBLP no longer has {a} and {b} as one person")

    records = _author_records(registry, evidence, human, people, authorships, author_ids, attributions, today)
    settled = dict(zip((a.id for a in authorships), author_ids))
    n_resolved = sum(1 for a in authorships if settled[a.id])
    active = {r["author_id"]: r["person"] for r in records if r["status"] == "active"}
    return {
        "authorships": [list(a) for a in authorships],
        "authors": records,
        "links": links.records(refused),
        "mapped_appearances": ids,
        "authorship_ids": authorship_ids,
        "author_ids": author_ids,
        "attributions": attributions,
        "issues": issues,
        "n_authorships": len(authorships),
        "n_authors": len(active),
        "n_people": len(set(active.values())),
        "n_resolved": n_resolved,
        "n_unresolved": len(authorships) - n_resolved,
        "attribution_counts": dict(sorted(Counter(attributions).items())),
        "status_counts": dict(sorted(Counter(r["status"] for r in records).items())),
        "issue_counts": dict(sorted(Counter(x["kind"] for x in issues).items())),
    }


def _author_records(
    registry: _Registry,
    evidence: Evidence,
    human: Dict[str, Human],
    people: People,
    authorships: Sequence[Authorship],
    author_ids: Sequence[str],
    attributions: Sequence[str],
    today: str,
) -> List[Dict[str, Any]]:
    """One record per ID ever given.

    ``person`` is the main ID among those linked to it: the one given first,
    or the one that started with more authorships if they were given together.
    Neither changes afterwards, so the choice is the same on every run.
    """
    rows: Dict[str, List[int]] = defaultdict(list)
    for k, aid in enumerate(author_ids):
        if aid:
            rows[aid].append(k)
    now = {a.id: aid for a, aid in zip(authorships, author_ids)}
    present = {a.id for a in authorships if a.present}

    autos: Dict[str, Dict[Tuple[str, str], List[str]]] = defaultdict(lambda: defaultdict(list))
    for a, aid in registry.auto.items():
        autos[aid][(registry.made_by[a], registry.since[a])].append(a)
    humans: Dict[str, Dict[Tuple[str, str, str], List[str]]] = defaultdict(lambda: defaultdict(list))
    for a, entry in human.items():
        humans[entry[0]][(entry[1], entry[2], registry.human_since.get((a, entry), today))].append(a)

    held: Dict[str, List[str]] = defaultdict(list)
    for layer in (registry.auto, {a: e[0] for a, e in registry.human.items()}):
        for a, aid in layer.items():
            held[aid].append(a)
    for aid in registry.new:
        registry.meta[aid]["founded_with"] = len(rows[aid])

    records: List[Dict[str, Any]] = []
    for aid, meta in sorted(registry.meta.items()):
        mine = rows.get(aid, [])
        successor = ""
        if mine:
            status = "active"
            spelled = Counter(authorships[k].name for k in mine)
            name, variants = _majority(spelled), sorted(spelled)
        else:
            name, variants = meta.get("name") or "", []
            here = [a for a in held[aid] if a in present]
            moved = Counter(now[a] for a in here if now[a])
            if moved or (not here and meta.get("successor")):
                status, successor = "replaced", _majority(moved) if moved else str(meta["successor"])
            else:
                status = "withdrawn" if here else "absent"
        written = [authorships[k] for k in mine if not authorships[k].paper.endswith(EDITORS)]
        records.append({
            "author_id": aid,
            "person": main_id(people.of(aid), registry.meta),
            "name": name,
            "variants": variants,
            "status": status,
            "successor": successor,
            "n_papers": len({a.paper for a in written}),
            "n_volumes_edited": len(mine) - len(written),
            "attributed_by": sorted({attributions[k] for k in mine}),
            "external_ids": evidence.external_ids([a.id for a in written]),
            "founded_on": meta["founded_on"],
            "minted_on": meta["minted_on"],
            "founded_with": meta["founded_with"],
            "auto": [{"made_by": by, "on": on, "authorships": sorted(found)}
                     for (by, on), found in sorted(autos.get(aid, {}).items())],
            "human": [{"cluster_id": c, "decision": d, "on": on, "authorships": sorted(found)}
                      for (c, d, on), found in sorted(humans.get(aid, {}).items())],
        })
    return records
