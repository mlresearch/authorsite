"""How DBLP settles identities in ``15_authors`` (CIP-0002, "Rules for resolving a cluster").

``authors.resolve_authors`` settles the clusters a reviewer has decided and
those DBLP says nothing about. The rest come here:

1. One DBLP person in a cluster: the cluster is that person. A paper DBLP does
   not have joins if it shares a co-author with one that DBLP has, or if DBLP
   has most of the cluster's papers and knows nobody else of that name.
2. Several people: the cluster is split by paper.
3. One person in several clusters: each keeps its own ID, and the IDs are linked
   if the names are compatible or are the same letters (``_linkable``).
   Otherwise the case is reported.
4. Papers on a page DBLP marks as ambiguous settle nothing.

An authorship already attributed is never moved, and two people who already
have IDs are never linked here, only proposed. Where DBLP disagrees with what
is stored, that is an issue for a reviewer.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from itertools import permutations
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from _compute._candidate import clean_str, is_missing_scalar
from _compute.authorships import EDITORS, Authorship
from _compute.candidates import forms_compatible
from _compute.links import Links, Pair, People, pair

_NUMBERED_RE = re.compile(r"\s\d{4}$")


def is_numbered(name: str) -> bool:
    """Whether DBLP numbers the name (``Wei Wang 0001``), so knows other people who have it."""
    return bool(_NUMBERED_RE.search(name))


class Evidence:
    """One DBLP snapshot, by authorship ID. Empty when there are no matches."""

    def __init__(
        self,
        ids: Sequence[str],
        authorship_ids: Sequence[str],
        matched_appearances: Sequence[Any] = (),
        matched_pids: Sequence[Any] = (),
        matched_people: Sequence[Any] = (),
        paper_orcids: Sequence[Any] = (),
        release: Any = "",
    ):
        self.pid: Dict[str, str] = {}
        self.unsure: Set[str] = set()
        self.release = clean_str(release)
        self.orcids: Dict[str, List[str]] = {}
        self.paper_orcid: Dict[str, str] = {}
        self.numbered: Set[str] = set()
        matched_appearances = list(matched_appearances)
        if not matched_appearances:
            return
        if [str(a) for a in matched_appearances] != list(ids) or len(matched_pids) != len(ids):
            raise ValueError("the DBLP matches are for other appearances; run 06_dblp_match again")
        ambiguous = set()
        for pid, name, orcids, unclear in matched_people:
            self.orcids[pid] = list(orcids)
            if is_numbered(name):
                self.numbered.add(pid)
            if unclear:
                ambiguous.add(pid)
        for authorship, pid in zip(authorship_ids, matched_pids):
            if is_missing_scalar(pid) or not pid:
                continue
            if pid in ambiguous:
                self.unsure.add(authorship)
            else:
                self.pid[authorship] = str(pid)
        at = dict(zip(ids, authorship_ids))
        for appearance, orcid in paper_orcids:
            if at.get(appearance) in self.pid:
                self.paper_orcid[at[appearance]] = orcid

    def people(self, held: Iterable[str]) -> Set[str]:
        return {self.pid[a] for a in held if a in self.pid}

    def external_ids(self, held: Sequence[str]) -> List[Dict[str, str]]:
        """DBLP and ORCID identifiers for the author who holds these authorships, with their standing."""
        pids = sorted(self.people(held))
        orcids = {o for pid in pids for o in self.orcids.get(pid, ())}
        orcids |= {self.paper_orcid[a] for a in held if a in self.paper_orcid}
        out = []
        for scheme, values in (("dblp", pids), ("orcid", sorted(orcids))):
            status = "conflict" if len(values) > 1 else "single_source"
            out += [{"scheme": scheme, "value": v, "source": "dblp", "release": self.release,
                     "status": status} for v in values]
        return out


def _compatible(a: Set[str], b: Set[str]) -> bool:
    """Whether some name form in *a* could be the same name as one in *b*."""
    for x in a:
        family, _, given = x.partition("|")
        for y in b:
            other_family, _, other_given = y.partition("|")
            if family == other_family and forms_compatible(given.split(), other_given.split()):
                return True
    return False


def _words(form: str) -> List[str]:
    family, _, given = form.partition("|")
    return [w for w in (family, *given.split()) if w]


def _same_words(a: str, b: str) -> bool:
    """Whether two forms are the same words, split or ordered differently (``gool|luc van``, ``vangool|luc``)."""
    x, y = _words(a), _words(b)
    if max(len(x), len(y)) > 6:
        return False
    return not {"".join(p) for p in permutations(x)}.isdisjoint("".join(p) for p in permutations(y))


def _linkable(a: Set[str], b: Set[str], numbered: bool, share_coauthor: Callable[[], bool]) -> bool:
    """Whether two IDs DBLP gives to one person can be linked without a reviewer.

    Compatible names can. Names with the same letters can if they share a
    co-author, or if they are the same words and DBLP does not number the name.
    """
    if _compatible(a, b):
        return True
    same = [(x, y) for x in a for y in b if sorted("".join(_words(x))) == sorted("".join(_words(y)))]
    if not same:
        return False
    return share_coauthor() or (not numbered and any(_same_words(x, y) for x, y in same))


def pick(form: str, choices: Counter, by_form: Mapping[str, Counter]) -> str:
    """The ID for a new authorship among several of one person: the one its spelling has, else the largest."""
    among = by_form.get(form) or choices
    return min(among, key=lambda aid: (-among[aid], aid))


def apply_dblp(
    evidence: Evidence,
    table: Mapping[str, Authorship],
    clusters: Mapping[str, Sequence[str]],
    decided: Mapping[str, Sequence[str]],
    human: Mapping[str, Tuple[str, str, str]],
    registry: Any,
    links: Links,
    refused: Set[Pair],
    team: Mapping[str, Set[str]],
    in_use: Set[str],
    min_coverage: float,
    today: str,
    issue: Callable[[str, str, str], None],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Settle *clusters* in *registry* and *links*; return ``({cluster: ID}, {authorship: reason})``.

    *decided* are clusters a reviewer has confirmed or split. They are not
    changed, but an undecided cluster can be linked to the ID they hold. *team*
    gives the clusters present on each paper. A cluster is given an identity
    only if all of it is one person.
    """
    auto = registry.auto
    reason: Dict[str, str] = {}
    identity: Dict[str, str] = {}

    def holder(a: str) -> Optional[str]:
        return human[a][0] if a in human else auto.get(a)

    def coauthors(held: Iterable[str], but: Set[str]) -> Set[str]:
        return set().union(*(team[table[a].paper] for a in held)) - but

    # Papers DBLP does not have that may join the one person in their cluster.
    joining: Dict[str, Dict[str, str]] = {}
    for cid, held in clusters.items():
        people = evidence.people(held)
        if len(people) != 1 or any(a in evidence.unsure for a in held):
            continue
        matched = [a for a in held if a in evidence.pid]
        coverage = len(matched) / sum(not table[a].paper.endswith(EDITORS) for a in held)
        known = coauthors(matched, {cid})
        covered = coverage >= min_coverage and not people & evidence.numbered
        joining[cid] = {
            a: "coauthor" if team[table[a].paper] & known else "coverage"
            for a in held if a not in evidence.pid and (covered or team[table[a].paper] & known)
        }

    groups: Dict[Tuple[str, str], List[str]] = defaultdict(list)  # (person, cluster) -> authorships
    for cid, held in {**clusters, **decided}.items():
        for a in held:
            if a in evidence.pid:
                groups[(evidence.pid[a], cid)].append(a)
    groups = {g: groups[g] for g in sorted(groups)}

    # Which person each ID already given belongs to: the one it was given to
    # while DBLP still has that person, else whoever has most of its papers.
    live = set(evidence.pid.values())
    given_to: Dict[str, Set[str]] = defaultdict(set)
    for a, made_by in registry.made_by.items():
        kind, _, pid = made_by.partition(":")
        if kind == "dblp" and pid in live:
            given_to[auto[a]].add(pid)
    claims: Dict[Tuple[str, str], Counter] = {}
    papers_of: Dict[str, Counter] = defaultdict(Counter)
    for (pid, cid), held in groups.items():
        claims[(pid, cid)] = Counter(filter(None, map(holder, (*held, *joining.get(cid, ())))))
        for aid, count in claims[(pid, cid)].items():
            papers_of[aid][pid] += count
    for aid, counts in papers_of.items():
        if not given_to.get(aid):
            given_to[aid] = {min(counts, key=lambda p: (-counts[p], p))}

    nodes: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))  # person -> ID -> authorships
    given: Dict[Tuple[str, str], Counter] = {}
    for (pid, cid), held in groups.items():
        mine = Counter({aid: k for aid, k in claims[(pid, cid)].items() if pid in given_to[aid]})
        if cid in clusters:
            by_form: Dict[str, Counter] = defaultdict(Counter)
            for a in (*held, *joining.get(cid, ())):
                if holder(a) in mine:
                    by_form[table[a].form][holder(a)] += 1
            if not mine and not all(holder(a) for a in held):
                whole = len(evidence.people(clusters[cid])) == 1
                aid = registry.identity_for(cid if whole else f"{cid}@{pid}", today, in_use)
                in_use.add(aid)
                mine[aid] = 1
            given[(pid, cid)] = mine
            elsewhere: Counter = Counter()
            for a in held:
                if a not in auto:
                    registry.give(a, pick(table[a].form, mine, by_form), f"dblp:{pid}", today)
                elif auto[a] in mine:
                    registry.made_by[a] = f"dblp:{pid}"
                else:
                    elsewhere[auto[a]] += 1
                    reason[a] = "conflict"
            for other, count in sorted(elsewhere.items()):
                issue("dblp_moved", cid, f"{count} of the papers held by {other} are by DBLP person {pid}")
            for a, why in joining.get(cid, {}).items():
                if a not in auto and mine:
                    registry.give(a, pick(table[a].form, mine, by_form), f"{why}:{pid}", today)
                elif auto.get(a) not in mine:
                    reason[a] = "conflict"
        for a in held:
            if holder(a) in mine:
                nodes[pid][holder(a)].append(a)

    for cid, held in clusters.items():
        rest = [a for a in held if a not in evidence.pid]
        if cid not in joining:
            why = "dblp_unsure" if any(a in evidence.unsure for a in held) else "dblp_split"
            reason.update({a: why for a in rest})
            continue
        mine = given[(next(iter(evidence.people(held))), cid)]
        if mine:
            identity[cid] = min(mine, key=lambda aid: (-mine[aid], aid))
        reason.update({a: "dblp_unmatched" for a in rest if a not in joining[cid]})

    spellings: Dict[str, Set[str]] = defaultdict(set)  # every one an ID holds, on papers DBLP has or not
    for a in {**auto, **human}:
        if table[a].present:
            spellings[holder(a)].add(table[a].form)
    _link(evidence, spellings, nodes, registry.new, links, refused, coauthors, today, issue)
    return identity, reason


def _link(
    evidence: Evidence,
    spellings: Mapping[str, Set[str]],
    nodes: Mapping[str, Mapping[str, List[str]]],
    new: Set[str],
    links: Links,
    refused: Set[Pair],
    coauthors: Callable[[Iterable[str], Set[str]], Set[str]],
    today: str,
    issue: Callable[[str, str, str], None],
) -> None:
    """Link the IDs DBLP gives to one person, or say why not."""
    people = People(links.standing(refused))
    for pid in sorted(nodes):
        found = nodes[pid]
        if len(found) < 2:
            continue
        forms = {aid: spellings[aid] for aid in found}
        order = sorted(found, key=lambda aid: (-len(found[aid]), min(forms[aid]), aid))
        proposed = People()
        for i, a in enumerate(order):
            for b in order[i + 1:]:
                if people.same((a, b)):
                    proposed.join(a, b)
                    continue
                own = forms[a] | forms[b]
                if not _linkable(forms[a], forms[b], pid in evidence.numbered,
                                 lambda: bool(coauthors(found[a], own) & coauthors(found[b], own))):
                    continue
                if pair(a, b) in refused:
                    pass  # a reviewer has said they are different people
                elif people.of(a) <= new or people.of(b) <= new:
                    links.add(a, b, f"dblp:{pid}", today)
                    people.join(a, b)
                else:
                    issue("link_proposed", min(forms[a]), f"DBLP person {pid} holds {a} and {b}")
                proposed.join(a, b)
        if not proposed.same(order):
            names = [min(forms[aid]) for aid in order]
            issue("dblp_two_names", names[0], f"DBLP person {pid} is also " + ", ".join(names[1:]))


def disagreement(label: str, held: Sequence[str], fits: Sequence[Sequence[str]], target: Sequence[str],
                 evidence: Evidence, table: Mapping[str, Authorship]) -> str:
    """What DBLP says against a reviewer's decision, or ``""``."""
    people = evidence.people(held)
    if label == "confirm" and len(people) > 1:
        return "DBLP has several people here: " + ", ".join(sorted(people))
    if label == "split_forms":
        forms_of: Dict[str, Set[str]] = defaultdict(set)
        for a in held:
            if a in evidence.pid:
                forms_of[evidence.pid[a]].add(table[a].form)
        same = sorted(p for p, f in forms_of.items() if len(f) > 1)
        if same:
            return "DBLP has one person under several of these forms: " + ", ".join(same)
    if label == "separate":
        same = sorted(people & {p for other in fits for p in evidence.people(other)})
        if same:
            return "DBLP has the same person in a cluster this could join: " + ", ".join(same)
    if label.startswith("join:"):
        theirs = evidence.people(target)
        if people and theirs and not people & theirs:
            return f"DBLP has {', '.join(sorted(people))} here and {', '.join(sorted(theirs))} there"
    return ""
