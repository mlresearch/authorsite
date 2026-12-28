"""Permanent IDs for authorships: one author on one paper, or one editor of one volume.

An authorship's ID is given the first time it is seen, whoever the author turns
out to be, and is stored. ``15_authors`` attaches authors to these IDs, so an
attribution survives a corrected name or a changed author order (CIP-0002).

On each run the names on a paper are paired with its stored authorships:

1. the same name, the first with the first where one is listed twice;
2. the same letters, however the words are split or ordered;
3. the same position, if one name on each side is left and nobody else moved.

Whatever is left over is not guessed at: a new name gets a new ID, and a stored
authorship that no name matches is kept, marked absent.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from typing import Any, Container, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from _compute._candidate import is_missing_scalar
from _compute.normalise import _fold

_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"  # Crockford base 32
_ID_LENGTH = 8
EDITORS = "/#editors"


def opaque_id(prefix: str, key: str, taken: Container[str] = ()) -> str:
    """An ID from a founding key; the same key gives the same ID unless it is *taken*."""
    salt = 0
    while True:
        text = key if not salt else f"{key}#{salt}"
        number = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
        digits = []
        for _ in range(_ID_LENGTH):
            number, d = divmod(number, 32)
            digits.append(_ALPHABET[d])
        found = prefix + "".join(digits)
        if found not in taken:
            return found
        salt += 1


class Authorship(NamedTuple):
    """A stored authorship. ``form`` and ``name`` are as last seen, the ``first_`` fields as first seen."""

    id: str
    paper: str
    position: int
    form: str
    name: str
    first_position: int
    first_name: str
    first_on: str
    present: bool

    @property
    def label(self) -> str:
        return self.form or f"={self.name}"


def letters(name: str) -> str:
    return "".join(sorted(_fold(name)))


class _Seen(NamedTuple):
    position: int
    form: str
    name: str

    @property
    def label(self) -> str:
        return self.form or f"={self.name}"


def _pair(now: Sequence[_Seen], stored: Sequence[Authorship]) -> Dict[int, Authorship]:
    """Which stored authorship each of *now* is, by index; unpaired names are left out."""
    paired: Dict[int, Authorship] = {}
    pools: Dict[str, List[Authorship]] = defaultdict(list)
    for a in sorted(stored, key=lambda a: (not a.present, a.position)):
        pools[a.label].append(a)
    for i, seen in enumerate(now):
        if pools.get(seen.label):
            paired[i] = pools[seen.label].pop(0)

    def left() -> Tuple[List[int], List[Authorship]]:
        used = {a.id for a in paired.values()}
        return [i for i in range(len(now)) if i not in paired], [a for a in stored if a.id not in used]

    names, others = left()
    here = Counter(letters(now[i].name) for i in names)
    there = Counter(letters(a.name) for a in others)
    for i in names:
        key = letters(now[i].name)
        if key and here[key] == there[key] == 1:
            paired[i] = next(a for a in others if letters(a.name) == key)

    names, others = left()
    others = [a for a in others if a.present]
    if len(names) == len(others) == 1 and now[names[0]].position == others[0].position:
        if all(now[i].position == a.position for i, a in paired.items()):
            paired[names[0]] = others[0]
    return paired


def identify_authorships(
    ids: Sequence[str],
    forms: Sequence[str],
    places: Sequence[str],
    names: Sequence[str],
    shared_titles: Optional[Mapping[str, str]],
    previous: Any,
    today: str,
) -> Tuple[List[str], List[Authorship]]:
    """The authorship ID of each appearance, and every authorship ever seen.

    *shared_titles* gives the title of each paper whose place another paper in
    its volume shares, which is all that tells the two apart. Editors are
    repeated on every paper of a volume and are one authorship each.
    """
    titles = dict(shared_titles or {})
    seen: Dict[str, Dict[Tuple[str, int], _Seen]] = defaultdict(dict)
    rows: Dict[Tuple[str, str, int], List[int]] = defaultdict(list)
    nth: Counter = Counter()
    for i, appearance in enumerate(ids):
        paper, _, position = appearance.rsplit(":", 2)
        where = places[i]
        if paper in titles and not where.endswith(EDITORS):
            where += "~" + hashlib.sha256(titles[paper].encode("utf-8")).hexdigest()[:8]
        entry = _Seen(int(position), forms[i], names[i])
        listed = (paper, where, entry.label)
        nth[listed] += 1
        key = (entry.label, nth[listed])
        seen[where].setdefault(key, entry)
        rows[(where, *key)].append(i)

    table: Dict[str, Authorship] = {}
    pools: Dict[str, List[Authorship]] = defaultdict(list)
    if not is_missing_scalar(previous):
        for record in previous or ():
            a = Authorship(*record)
            table[a.id] = a
            pools[a.paper].append(a)

    # A paper whose place came to be shared, or no longer is, is stored under
    # the place's other name; it is the one with the most names in common.
    unclaimed: Dict[str, List[str]] = defaultdict(list)
    for where in pools:
        if where not in seen:
            unclaimed[where.partition("~")[0]].append(where)
    for where in sorted(seen):
        options = unclaimed.get(where.partition("~")[0]) if where not in pools else None
        if options:
            labels = {label for label, _ in seen[where]}
            best = max(sorted(options), key=lambda w: len(labels & {a.label for a in pools[w]}))
            if labels & {a.label for a in pools[best]}:
                options.remove(best)
                pools[where] = pools[best]

    out = [""] * len(ids)
    found = set()
    for where in sorted(seen):
        entries = sorted(seen[where].items(), key=lambda e: (e[1].position, e[0]))
        paired = _pair([e for _, e in entries], pools.get(where, ()))
        for k, (key, entry) in enumerate(entries):
            if k in paired:
                a = paired[k]._replace(paper=where, position=entry.position, form=entry.form,
                                       name=entry.name, present=True)
            else:
                aid = opaque_id("s", f"{where}|{key[0]}|{key[1]}", table)
                a = Authorship(aid, where, *entry, entry.position, entry.name, today, True)
            table[a.id] = a
            found.add(a.id)
            for i in rows[(where, *key)]:
                out[i] = a.id
    for aid, a in table.items():
        if aid not in found and a.present:
            table[aid] = a._replace(present=False)
    return out, [table[aid] for aid in sorted(table)]


def renamed(a: Authorship) -> bool:
    """Whether the name now shown has other letters than the one the ID was given to."""
    return a.present and letters(a.name) != letters(a.first_name)
