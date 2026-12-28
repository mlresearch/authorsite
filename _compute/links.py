"""Links between author IDs that are one person (CIP-0002).

A link says two IDs are the same person, who or what said so, and when. It
changes no attribution, so removing it restores exactly what was there.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, Set, Tuple

from _compute._candidate import is_missing_scalar

Pair = Tuple[str, str]
REVIEWER = "reviewer:"


def main_id(aids: Iterable[str], meta: Mapping[str, Mapping[str, Any]]) -> str:
    """The ID shown for a person: the first given, or the one that started with more authorships."""
    return min(aids, key=lambda x: (meta[x]["minted_on"], -meta[x]["founded_with"], x))


def pair(a: str, b: str) -> Pair:
    return (a, b) if a < b else (b, a)


class People:
    """Author IDs grouped into people by links."""

    def __init__(self, links: Iterable[Pair] = ()):
        self._parent: Dict[str, str] = {}
        self._members: Dict[str, Set[str]] = {}
        for a, b in links:
            self.join(a, b)

    def _root(self, aid: str) -> str:
        while aid in self._parent:
            aid = self._parent[aid]
        return aid

    def join(self, a: str, b: str) -> None:
        a, b = self._root(a), self._root(b)
        if a == b:
            return
        if len(self._members.get(a, ())) < len(self._members.get(b, ())):
            a, b = b, a
        self._parent[b] = a
        self._members[a] = self._members.get(a, {a}) | self._members.pop(b, {b})

    def of(self, aid: str) -> Set[str]:
        return self._members.get(self._root(aid), {aid})

    def same(self, aids: Iterable[str]) -> bool:
        return len({self._root(a) for a in aids}) <= 1


class Links:
    """Stored links: ``{(a, b): {made_by: date}}``. *made_by* is ``dblp:<person>`` or ``reviewer:<cluster>:<decision>``."""

    def __init__(self, records: Any = None):
        self.made: Dict[Pair, Dict[str, str]] = defaultdict(dict)
        if not is_missing_scalar(records):
            for r in records or ():
                self.made[(r["a"], r["b"])][r["made_by"]] = r["on"]

    def add(self, a: str, b: str, made_by: str, on: str) -> None:
        if a != b:
            self.made[pair(a, b)].setdefault(made_by, on)

    def drop_reviewer(self, keep: Any) -> "Links":
        """Take out the reviewer's links except those *keep(cluster, decision)* accepts; return the old ones."""
        was = Links()
        for p, makers in list(self.made.items()):
            for made_by, on in list(makers.items()):
                if made_by.startswith(REVIEWER):
                    was.made[p][made_by] = on
                    cluster, _, decision = made_by[len(REVIEWER):].partition(":")
                    if not keep(cluster, decision):
                        del makers[made_by]
            if not makers:
                del self.made[p]
        return was

    def standing(self, refused: Set[Pair]) -> List[Pair]:
        """Links in force: a reviewer's always, an automatic one unless a reviewer refused it."""
        return [p for p, makers in sorted(self.made.items())
                if p not in refused or any(m.startswith(REVIEWER) for m in makers)]

    def records(self, refused: Set[Pair]) -> List[Dict[str, Any]]:
        standing = set(self.standing(refused))
        return [{"a": a, "b": b, "made_by": made_by, "on": on, "standing": (a, b) in standing}
                for (a, b), makers in sorted(self.made.items()) for made_by, on in sorted(makers.items())]
