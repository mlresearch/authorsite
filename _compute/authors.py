"""Candidate for stage ``15_authors``: stable author IDs.

``resolve_authors`` turns the candidate clusters of ``04_candidates`` and the
decisions of ``06_review`` into author identities (CIP-0001, REQ-0001 and
REQ-0002). It is given the registry it wrote last time and builds on it, so an
ID, once assigned, is stored rather than recomputed.

An *attribution* attaches one name form in one place (a paper, or a volume's
editor list) to an ID. Each author keeps two layers of them:

``auto``
    Made without a reviewer: from DBLP's evidence where there is any (see
    ``dblp_rules``), otherwise from clusters whose band is in *accept_bands*.
    These are only ever added to. A later run that groups names differently,
    or a later DBLP that does, does not move them. ``sources`` records which
    evidence made each one that did not come from clustering alone.
``human``
    Made by a decision in ``06_review``. They override ``auto`` while the
    decision stands and go when it is withdrawn, which uncovers the ``auto``
    layer again. Reversing a decision therefore changes only what it touched.

Nothing is guessed. A name in a cluster that nobody has decided, whose
decision is stale, or that two existing IDs could claim gets no ID; its
``attributions`` entry says why.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from datetime import date
from typing import Any, Container, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.dblp_rules import Att, Evidence, apply_dblp, disagreement, is_editorship
from _compute.review import UNDECIDED, evidence_fingerprint

_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"  # Crockford base 32
_ID_LENGTH = 8


def mint_id(key: str, taken: Container[str] = ()) -> str:
    """An opaque ID from a founding key; the same key gives the same ID unless it is *taken*."""
    salt = 0
    while True:
        text = key if not salt else f"{key}#{salt}"
        number = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
        digits = []
        for _ in range(_ID_LENGTH):
            number, d = divmod(number, 32)
            digits.append(_ALPHABET[d])
        author_id = "a" + "".join(digits)
        if author_id not in taken:
            return author_id
        salt += 1


def _records(value: Any) -> List[Dict[str, Any]]:
    if is_missing_scalar(value) or not isinstance(value, (list, tuple)):
        return []
    return [v for v in value if isinstance(v, dict)]


def _majority(counts: Counter, prefer: Optional[str] = None) -> str:
    if prefer in counts:
        return prefer
    return min(counts, key=lambda k: (-counts[k], k))


class _Registry:
    """The stored identities: who exists, and the two layers of attributions."""

    def __init__(self, previous: Sequence[Dict[str, Any]]):
        self.meta: Dict[str, Dict[str, Any]] = {}
        self.founded: Dict[str, List[str]] = defaultdict(list)
        self.auto: Dict[Att, str] = {}
        self.source: Dict[Att, str] = {}  # "dblp:<person>", "coauthor:<person>" or "coverage:<person>"
        self.human: Dict[Att, Tuple[str, str, str]] = {}  # att -> (id, cluster, decision)
        for record in previous:
            aid = str(record["author_id"])
            self._add(aid, str(record["founded_on"]), str(record.get("minted_on") or ""))
            self.meta[aid].update({k: record.get(k) for k in ("name", "status", "successor")})
            for form, places in (record.get("auto") or {}).items():
                for place in places:
                    self.auto[(form, place)] = aid
            for why, held in (record.get("sources") or {}).items():
                for form, places in held.items():
                    self.source.update({(form, place): why for place in places})
            for entry in record.get("human") or []:
                for place in entry["places"]:
                    self.human[(entry["form"], place)] = (aid, entry["cluster_id"], entry["decision"])

    def _add(self, aid: str, key: str, on: str) -> None:
        self.meta[aid] = {"founded_on": key, "minted_on": on}
        self.founded[key].append(aid)

    def identity_for(self, key: str, on: str, forbidden: Container[str] = ()) -> str:
        """The ID founded on *key*, minting one if there is none outside *forbidden*."""
        for aid in self.founded.get(key, ()):
            if aid not in forbidden:
                return aid
        aid = mint_id(key, taken=self.meta)
        self._add(aid, key, on)
        return aid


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
            "decision_clusters": "sequence",
            "decisions": "sequence",
            "decided_fingerprints": "sequence",
            "previous_authors": "sequence",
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
            "authors": "sequence",
            "mapped_appearances": "sequence",
            "author_ids": "sequence",
            "attributions": "sequence",
            "issues": "sequence",
            "n_authors": "int",
            "n_resolved": "int",
            "n_unresolved": "int",
            "attribution_counts": "mapping",
            "status_counts": "mapping",
            "issue_counts": "mapping",
        },
        effect="read-io",
    ),
    note="Resolve candidate clusters and review decisions into stored, stable author IDs.",
)
def resolve_authors(
    appearance_ids: Sequence[Any],
    cluster_ids: Sequence[Any],
    appearance_forms: Sequence[Any],
    appearance_places: Sequence[Any],
    appearance_names: Sequence[Any],
    clusters: Sequence[Dict[str, Any]],
    decision_clusters: Sequence[Any] = (),
    decisions: Sequence[Any] = (),
    decided_fingerprints: Sequence[Any] = (),
    previous_authors: Any = None,
    accept_bands: Sequence[str] = ("high",),
    matched_appearances: Sequence[Any] = (),
    matched_pids: Sequence[Any] = (),
    matched_people: Sequence[Any] = (),
    paper_orcids: Sequence[Any] = (),
    matched_release: str = "",
    min_dblp_coverage: float = 0.8,
    on_date: Any = None,
) -> Dict[str, Any]:
    """Return the author registry and an ID, or a reason for none, per appearance.

    ``author_ids`` runs parallel to ``mapped_appearances`` and is empty where
    an appearance is unresolved. ``attributions`` says how each was settled:
    ``human``; ``dblp`` (DBLP names the person on this paper), ``coauthor`` or
    ``coverage`` (DBLP lacks the paper, and it joined the one person in its
    cluster); ``auto`` (clustering alone); ``kept`` (an earlier ID stands
    although it would not be given today); or, when unresolved, ``undecided``,
    ``not_reviewed``, ``deferred``, ``stale``, ``homonym``, ``conflict``,
    ``join_unresolved``, ``dblp_unmatched``, ``dblp_split``, ``dblp_unsure``,
    ``same_name_on_paper``, ``group`` or ``unblocked``.

    The *matched_* columns are the row written by ``14_dblp_match``. Without
    them only clustering and decisions are used.

    *on_date* (``YYYY-MM-DD``) overrides today's date, for tests.
    """
    ids = [str(a) for a in appearance_ids]
    n = len(ids)
    cluster_of = [str(c) for c in cluster_ids]
    forms = ["" if is_missing_scalar(f) else str(f) for f in appearance_forms]
    places = [str(p) for p in appearance_places]
    names = ["" if is_missing_scalar(x) else str(x) for x in appearance_names]
    if not all(len(col) == n for col in (cluster_of, forms, places, names)):
        raise ValueError("resolve_authors: appearance columns differ in length")
    decision_clusters = [str(c) for c in decision_clusters]
    labels = [clean_str(d) or UNDECIDED for d in decisions]
    stamps = [clean_str(f) for f in decided_fingerprints]
    if not len(decision_clusters) == len(labels) == len(stamps):
        raise ValueError("resolve_authors: decision columns differ in length")
    today = clean_str(on_date) or date.today().isoformat()
    accept = {str(b) for b in accept_bands or ()}

    by_id = {str(c["cluster_id"]): c for c in clusters}
    queued = set(decision_clusters)
    decided = {c: (d, s) for c, d, s in zip(decision_clusters, labels, stamps) if d != UNDECIDED}
    registry = _Registry(_records(previous_authors))
    auto = registry.auto
    evidence = Evidence(ids, forms, places, matched_appearances, matched_pids, matched_people,
                        paper_orcids, matched_release)
    issues: List[Dict[str, str]] = []

    def issue(kind: str, cluster: str, detail: str) -> None:
        issues.append({"kind": kind, "cluster_id": cluster, "detail": detail})

    # Two authors of one paper with one name form are two people (or a name
    # listed twice by mistake). Neither can take the cluster's ID.
    on_paper = Counter((ids[i].rsplit(":", 1)[0], forms[i]) for i in range(n)
                       if forms[i] and not places[i].endswith("/#editors"))
    twice: Set[Att] = {(forms[i], places[i]) for i in range(n)
                       if on_paper.get((ids[i].rsplit(":", 1)[0], forms[i]), 0) > 1
                       and not places[i].endswith("/#editors")}

    atts_of: Dict[str, List[Att]] = defaultdict(list)
    seen: Set[Att] = set()
    for i in range(n):
        att = (forms[i], places[i])
        if forms[i] and att not in twice and att not in seen:
            seen.add(att)
            atts_of[cluster_of[i]].append(att)

    # A human attribution outlives its evidence, not its decision: it is kept
    # when the decision is unchanged but stale, or when its cluster no longer
    # exists, and dropped when the decision was changed or withdrawn.
    kept: Dict[Att, Tuple[str, str, str]] = {}
    for att, (aid, cid, label) in registry.human.items():
        if cid in decided:
            if decided[cid][0] == label:
                kept[att] = (aid, cid, label)
        elif cid not in by_id and cid not in queued:
            kept[att] = (aid, cid, label)

    human: Dict[Att, Tuple[str, str, str]] = {}
    reason: Dict[Att, str] = {}
    released: Set[Att] = set()  # a homonym decision takes the ID away
    identity: Dict[str, str] = {}
    joins: Dict[str, str] = {}
    for_dblp: Dict[str, List[Att]] = {}

    def keep(cid: str, why: str) -> None:
        """Leave existing IDs alone; anything new in the cluster is unresolved."""
        for att in atts_of[cid]:
            reason[att] = why

    def auto_ids(atts: Iterable[Att]) -> Counter:
        return Counter(auto[a] for a in atts if a in auto)

    for cid in sorted(by_id):
        cluster = by_id[cid]
        atts = atts_of.get(cid, [])
        if not atts and cid not in decided:
            continue  # a group, no block key, or only names listed twice on a paper
        if cid in decided:
            label, stamp = decided[cid]
            if not stamp or stamp != evidence_fingerprint(cluster):
                issue("stale", cid, label)
                keep(cid, "stale")
                if label == "homonym":
                    released.update(atts)
                continue
            against = disagreement(
                label, atts, [atts_of.get(str(f), []) for f in cluster.get("fits") or []],
                atts_of.get(label.partition(":")[2], []), evidence)
            if against:
                issue("dblp_disagrees", cid, f"{label}: {against}")
            if label in ("confirm", "separate"):
                claims = auto_ids(atts)
                claims.update(kept[a][0] for a in atts if a in kept and kept[a][1] not in by_id)
                forbidden: Set[str] = set()
                if label == "separate":
                    for other in cluster.get("fits") or []:
                        forbidden |= set(auto_ids(atts_of.get(str(other), [])))
                for aid in forbidden:
                    claims.pop(aid, None)
                founder = next((a for a in registry.founded.get(cid, ()) if a not in forbidden), None)
                aid = _majority(claims, founder) if claims else registry.identity_for(cid, today, forbidden)
                identity[cid] = aid
                human.update({a: (aid, cid, label) for a in atts})
            elif label == "split_forms":
                order = [str(f) for f in cluster.get("forms") or []]
                claims_of = {f: auto_ids(a for a in atts if a[0] == f) for f in order}
                owner: Dict[str, str] = {}
                for f in order:
                    for aid in claims_of[f]:
                        if aid not in owner or registry.meta[aid]["founded_on"] == f:
                            owner[aid] = f
                for f in order:
                    mine = Counter({a: k for a, k in claims_of[f].items() if owner[a] == f})
                    others = {a for a, o in owner.items() if o != f}
                    aid = _majority(mine) if mine else registry.identity_for(f, today, others)
                    owner[aid] = f
                    human.update({a: (aid, cid, label) for a in atts if a[0] == f})
            elif label.startswith("join:"):
                joins[cid] = label[len("join:"):]
            elif label == "homonym":
                released.update(atts)
                keep(cid, "homonym")
            elif label == "defer":
                keep(cid, "deferred")
            else:
                issue("unknown_decision", cid, label)
                keep(cid, "undecided")
            continue
        accepted = cluster.get("band") in accept
        n_papers = sum(not is_editorship(a) for a in atts)
        seen_by_dblp = any(a in evidence.pid for a in atts) or (
            any(a in evidence.unsure for a in atts) and not (accepted and n_papers == 1))
        if (accepted or seen_by_dblp) and any(a in kept for a in atts):
            issue("stale", cid, "holds names decided under a cluster that no longer exists")
            keep(cid, "stale")
        elif seen_by_dblp:
            for_dblp[cid] = atts
        elif accepted:
            claims = auto_ids(atts)
            if len(claims) > 1:
                issue("conflict", cid, "already holds " + ", ".join(sorted(claims)))
                keep(cid, "conflict")
            else:
                aid = next(iter(claims)) if claims else registry.identity_for(cid, today)
                identity[cid] = aid
                for att in atts:
                    auto.setdefault(att, aid)
        else:
            undecided = cid in queued or cluster.get("band") == "ambiguous"
            keep(cid, "undecided" if undecided else "not_reviewed")

    team: Dict[str, Set[str]] = defaultdict(set)
    for i in range(n):
        if forms[i]:
            team[places[i]].add(cluster_of[i])
    confirmed = {c: atts_of.get(c, []) for c, (label, _) in decided.items()
                 if label in ("confirm", "split_forms") and any(a in human for a in atts_of.get(c, []))}
    by_dblp, why_not = apply_dblp(evidence, for_dblp, confirmed, human, registry, team, seen,
                                  float(min_dblp_coverage), today, issue)
    identity.update(by_dblp)
    reason.update(why_not)

    for cid, target in sorted(joins.items()):
        path = [cid]
        while target in joins and target not in path:
            path.append(target)
            target = joins[target]
        aid = identity.get(target)
        if aid is None:
            issue("join_unresolved", cid, f"{joins[cid]} has no accepted identity")
            keep(cid, "join_unresolved")
        else:
            human.update({a: (aid, cid, f"join:{joins[cid]}") for a in atts_of.get(cid, [])})

    holders: Dict[str, List[str]] = defaultdict(list)
    for cid, aid in identity.items():
        holders[aid].append(cid)
    for aid, cids in sorted(holders.items()):
        # DBLP may join clusters; anything else holding one ID twice is reported.
        if len(cids) > 1 and any(c not in by_dblp for c in cids[1:]):
            issue("shared", cids[0], f"{aid} is also held by " + ", ".join(cids[1:]))

    for cid, (label, _) in sorted(decided.items()):
        if cid not in by_id:
            issue("orphaned", cid, label)

    for att, entry in kept.items():
        human.setdefault(att, entry)
    for att in released:
        human.pop(att, None)

    author_ids = [""] * n
    attributions = [""] * n
    for i in range(n):
        att = (forms[i], places[i])
        if not forms[i]:
            attributions[i] = "group" if cluster_of[i].startswith("group:") else "unblocked"
        elif att in twice:
            attributions[i] = "same_name_on_paper"
        elif att in human:
            author_ids[i] = human[att][0]
            attributions[i] = "kept" if att in reason else "human"
        elif att in auto and att not in released:
            author_ids[i] = auto[att]
            made_by = registry.source.get(att, "auto").partition(":")[0]
            attributions[i] = "kept" if att in reason else made_by
        else:
            attributions[i] = reason[att]

    authors = _author_records(registry, evidence, human, ids, forms, places, names, author_ids, attributions)
    n_resolved = sum(1 for a in author_ids if a)
    return {
        "authors": authors,
        "mapped_appearances": ids,
        "author_ids": author_ids,
        "attributions": attributions,
        "issues": issues,
        "n_authors": sum(1 for a in authors if a["status"] == "active"),
        "n_resolved": n_resolved,
        "n_unresolved": n - n_resolved,
        "attribution_counts": dict(sorted(Counter(attributions).items())),
        "status_counts": dict(sorted(Counter(a["status"] for a in authors).items())),
        "issue_counts": dict(sorted(Counter(x["kind"] for x in issues).items())),
    }


def _author_records(
    registry: _Registry,
    evidence: Evidence,
    human: Dict[Att, Tuple[str, str, str]],
    ids: Sequence[str],
    forms: Sequence[str],
    places: Sequence[str],
    names: Sequence[str],
    author_ids: Sequence[str],
    attributions: Sequence[str],
) -> List[Dict[str, Any]]:
    """One record per ID ever assigned, with its successor when it is no longer in use."""
    rows: Dict[str, List[int]] = defaultdict(list)
    now: Dict[Att, str] = {}
    form_now: Dict[str, Counter] = defaultdict(Counter)
    for i, aid in enumerate(author_ids):
        if forms[i]:
            now[(forms[i], places[i])] = aid
        if aid:
            rows[aid].append(i)
            form_now[forms[i]][aid] += 1

    autos: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))
    for (form, place), aid in registry.auto.items():
        autos[aid][form].append(place)
    sources: Dict[str, Dict[str, Dict[str, List[str]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list)))
    for (form, place), why in registry.source.items():
        sources[registry.auto[(form, place)]][why][form].append(place)
    humans: Dict[str, Dict[Tuple[str, str, str], List[str]]] = defaultdict(lambda: defaultdict(list))
    for (form, place), (aid, cid, label) in human.items():
        humans[aid][(form, cid, label)].append(place)
    held: Dict[str, List[Att]] = defaultdict(list)
    for layer in (registry.auto, {a: e[0] for a, e in registry.human.items()}):
        for att, aid in layer.items():
            held[aid].append(att)

    records: List[Dict[str, Any]] = []
    for aid, meta in sorted(registry.meta.items()):
        mine = rows.get(aid, [])
        successor = ""
        if mine:
            status = "active"
            spelled = Counter(names[i] for i in mine)
            name, variants = _majority(spelled), sorted(spelled)
        else:
            name, variants = meta.get("name") or "", []
            present = [a for a in held[aid] if a in now]
            moved = Counter(now[a] for a in present if now[a]) or form_now.get(meta["founded_on"])
            if moved:
                status, successor = "merged", _majority(moved)
            elif not present and meta.get("successor"):
                status, successor = "merged", str(meta["successor"])
            else:
                status = "withdrawn" if present else "absent"
        author_rows = [i for i in mine if not places[i].endswith("/#editors")]
        records.append({
            "author_id": aid,
            "name": name,
            "variants": variants,
            "status": status,
            "successor": successor,
            "n_papers": len({ids[i].rsplit(":", 2)[0] for i in author_rows}),
            "n_volumes_edited": len({places[i] for i in mine if places[i].endswith("/#editors")}),
            "attributed_by": sorted({attributions[i] for i in mine}),
            "external_ids": evidence.external_ids([(forms[i], places[i]) for i in author_rows]),
            "founded_on": meta["founded_on"],
            "minted_on": meta["minted_on"],
            "auto": {f: sorted(p) for f, p in sorted(autos.get(aid, {}).items())},
            "sources": {why: {f: sorted(p) for f, p in sorted(held_by.items())}
                        for why, held_by in sorted(sources.get(aid, {}).items())},
            "human": [{"form": f, "cluster_id": c, "decision": d, "places": sorted(p)}
                      for (f, c, d), p in sorted(humans.get(aid, {}).items())],
        })
    return records
