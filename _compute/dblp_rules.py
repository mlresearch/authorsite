"""How DBLP settles identities in ``15_authors`` (CIP-0002, "Rules for resolving a cluster").

``authors.resolve_authors`` settles the clusters a reviewer has decided and
those DBLP says nothing about. The rest come here:

1. One DBLP person in a cluster: the cluster is that person. A paper DBLP does
   not have joins if it shares a co-author with one that DBLP has, or if DBLP
   has most of the cluster's papers and knows nobody else of that name.
2. Several people: the cluster is split by paper.
3. One person in several clusters: joined if their name forms are compatible,
   otherwise kept apart and reported.
4. Papers on a page DBLP marks as ambiguous settle nothing.

An ID already given is never moved. Where DBLP disagrees with one, the ID
stays and the disagreement is an issue for a reviewer.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from _compute._candidate import clean_str, is_missing_scalar
from _compute.candidates import forms_compatible

Att = Tuple[str, str]  # (name form, place)
_NUMBERED_RE = re.compile(r"\s\d{4}$")


def is_editorship(att: Att) -> bool:
    return att[1].endswith("/#editors")


class Evidence:
    """One DBLP snapshot, by attribution. Empty when there are no matches."""

    def __init__(
        self,
        ids: Sequence[str],
        forms: Sequence[str],
        places: Sequence[str],
        matched_appearances: Sequence[Any] = (),
        matched_pids: Sequence[Any] = (),
        matched_people: Sequence[Any] = (),
        paper_orcids: Sequence[Any] = (),
        release: Any = "",
    ):
        self.pid: Dict[Att, str] = {}
        self.unsure: Set[Att] = set()
        self.release = clean_str(release)
        self.orcids: Dict[str, List[str]] = {}
        self.paper_orcid: Dict[Att, str] = {}
        self.numbered: Set[str] = set()
        matched_appearances = list(matched_appearances)
        if not matched_appearances:
            return
        if [str(a) for a in matched_appearances] != list(ids) or len(matched_pids) != len(ids):
            raise ValueError("the DBLP matches are for other appearances; run 14_dblp_match again")
        ambiguous = set()
        for pid, name, orcids, unclear in matched_people:
            self.orcids[pid] = list(orcids)
            if _NUMBERED_RE.search(name):
                self.numbered.add(pid)
            if unclear:
                ambiguous.add(pid)
        for i, pid in enumerate(matched_pids):
            if is_missing_scalar(pid) or not pid or not forms[i]:
                continue
            if pid in ambiguous:
                self.unsure.add((forms[i], places[i]))
            else:
                self.pid[(forms[i], places[i])] = str(pid)
        at = {a: (forms[i], places[i]) for i, a in enumerate(ids)}
        for appearance, orcid in paper_orcids:
            if at.get(appearance) in self.pid:
                self.paper_orcid[at[appearance]] = orcid

    def people(self, atts: Sequence[Att]) -> Set[str]:
        return {self.pid[a] for a in atts if a in self.pid}

    def external_ids(self, atts: Sequence[Att]) -> List[Dict[str, str]]:
        """DBLP and ORCID identifiers for the author who holds *atts*, with their standing."""
        pids = sorted(self.people(atts))
        orcids = {o for pid in pids for o in self.orcids.get(pid, ())}
        orcids |= {self.paper_orcid[a] for a in atts if a in self.paper_orcid}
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


def _groups(evidence: Evidence, clusters: Mapping[str, Sequence[Att]]) -> List[Tuple[str, Dict[str, List[Att]]]]:
    """``(person, {cluster: attributions})`` for each set of clusters DBLP joins."""
    held: Dict[str, Dict[str, List[Att]]] = defaultdict(lambda: defaultdict(list))
    for cid, atts in clusters.items():
        for att in atts:
            if att in evidence.pid:
                held[evidence.pid[att]][cid].append(att)
    groups = []
    for pid in sorted(held):
        parts: List[Tuple[Set[str], Dict[str, List[Att]]]] = []
        for cid in sorted(held[pid]):
            atts = held[pid][cid]
            forms, members = {a[0] for a in atts}, {cid: atts}
            apart = []
            for other_forms, other in parts:
                if _compatible(forms, other_forms):
                    forms, members = forms | other_forms, {**other, **members}
                else:
                    apart.append((other_forms, other))
            parts = [*apart, (forms, members)]
        groups += [(pid, members) for _, members in parts]
    return groups


def apply_dblp(
    evidence: Evidence,
    clusters: Mapping[str, Sequence[Att]],
    decided: Mapping[str, Sequence[Att]],
    human: Mapping[Att, Tuple[str, str, str]],
    registry: Any,
    team: Mapping[str, Set[str]],
    present: Set[Att],
    min_coverage: float,
    today: str,
    issue: Callable[[str, str, str], None],
) -> Tuple[Dict[str, str], Dict[Att, str]]:
    """Settle *clusters* in *registry*; return ``({cluster: ID}, {attribution: reason})``.

    *decided* are clusters a reviewer has confirmed or split. They are not
    changed, but an undecided cluster can join the ID they hold. *team* gives
    the clusters present at each place. A cluster is given an identity only if
    all of it is one person.
    """
    auto, source = registry.auto, registry.source
    reason: Dict[Att, str] = {}
    identity: Dict[str, str] = {}

    def holder(att: Att) -> Optional[str]:
        return human[att][0] if att in human else auto.get(att)

    # Papers DBLP does not have that may join the one person in their cluster.
    joining: Dict[str, Dict[Att, str]] = {}
    for cid, atts in clusters.items():
        people = evidence.people(atts)
        if len(people) != 1 or any(a in evidence.unsure for a in atts):
            continue
        pid = next(iter(people))
        matched = [a for a in atts if a in evidence.pid]
        coverage = len(matched) / sum(not is_editorship(a) for a in atts)
        coauthors = set().union(*(team[a[1]] for a in matched)) - {cid}
        covered = coverage >= min_coverage and pid not in evidence.numbered
        joining[cid] = {
            a: "coauthor" if team[a[1]] & coauthors else "coverage"
            for a in atts if a not in evidence.pid and (covered or team[a[1]] & coauthors)
        }

    groups = _groups(evidence, {**clusters, **decided})
    members = [
        [a for cid, atts in found.items() for a in (*atts, *joining.get(cid, ()))]
        for _, found in groups
    ]

    # Who owns each ID already given: the person it was given to while DBLP
    # still knows that person, else whoever holds most of its papers.
    live = set(evidence.pid.values())
    given_to: Dict[str, Set[str]] = defaultdict(set)
    for att, why in source.items():
        kind, _, pid = why.partition(":")
        if kind == "dblp" and pid in live:
            given_to[auto[att]].add(pid)
    claims: Dict[str, Counter] = defaultdict(Counter)
    for g, atts in enumerate(members):
        for att in atts:
            aid = holder(att)
            if aid:
                claims[aid][g] += 1
    owned: Dict[int, List[str]] = defaultdict(list)
    for aid in sorted(claims):
        entitled = [g for g in claims[aid] if not given_to.get(aid) or groups[g][0] in given_to[aid]]
        if entitled:
            owned[min(entitled, key=lambda g: (-claims[aid][g], g))].append(aid)
    in_use = {holder(a) for a in present} - {None}

    given: Dict[Tuple[str, str], str] = {}  # (person, cluster) -> ID
    parts_of: Dict[str, List[Dict[str, List[Att]]]] = defaultdict(list)
    for g, (pid, found) in enumerate(groups):
        parts_of[pid].append(found)
        home = min(found, key=lambda c: (-len(found[c]), c))
        mine = owned.get(g, [])
        undecided = [a for cid in found if cid in clusters for a in found[cid]]
        if len(mine) > 1:
            issue("conflict", home, f"DBLP person {pid} already holds " + ", ".join(mine))
            reason.update({a: "conflict" for a in undecided})
            continue
        if mine:
            aid = mine[0]
        elif all(holder(a) for a in undecided):
            aid = ""
        else:
            whole = home in clusters and len(evidence.people(clusters[home])) == 1
            aid = registry.identity_for(home if whole else f"{home}@{pid}", today, in_use)
            in_use.add(aid)
        for cid in found:
            if cid not in clusters:
                continue
            if aid:
                given[(pid, cid)] = aid
            elsewhere = Counter()
            for att in found[cid]:
                if aid and auto.setdefault(att, aid) == aid:
                    source[att] = f"dblp:{pid}"
                else:
                    elsewhere[auto[att]] += 1
                    reason[att] = "conflict"
            for other, count in sorted(elsewhere.items()):
                issue("dblp_moved", cid, f"{count} of the papers held by {other} are by DBLP person {pid}")

    for pid, parts in sorted(parts_of.items()):
        if len(parts) > 1:
            names = sorted(min(p, key=lambda c: (-len(p[c]), c)) for p in parts)
            issue("dblp_two_names", names[0], f"DBLP person {pid} is also " + ", ".join(names[1:]))

    for cid, atts in clusters.items():
        rest = [a for a in atts if a not in evidence.pid]
        if cid not in joining:
            why = "dblp_unsure" if any(a in evidence.unsure for a in atts) else "dblp_split"
            reason.update({a: why for a in rest})
            continue
        pid = next(iter(evidence.people(atts)))
        aid = given.get((pid, cid))
        if aid:
            identity[cid] = aid
        for att in rest:
            if att not in joining[cid]:
                reason[att] = "dblp_unmatched"
            elif not aid or auto.get(att, aid) != aid:
                reason[att] = "conflict"
            elif att not in auto:
                auto[att] = aid
                source[att] = f"{joining[cid][att]}:{pid}"
    return identity, reason


def disagreement(label: str, atts: Sequence[Att], fits: Sequence[Sequence[Att]],
                 target: Sequence[Att], evidence: Evidence) -> str:
    """What DBLP says against a reviewer's decision, or ``""``."""
    people = evidence.people(atts)
    if label == "confirm" and len(people) > 1:
        return "DBLP has several people here: " + ", ".join(sorted(people))
    if label == "split_forms":
        forms_of: Dict[str, Set[str]] = defaultdict(set)
        for a in atts:
            if a in evidence.pid:
                forms_of[evidence.pid[a]].add(a[0])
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
