"""Candidates for ``16_two_names``, ``17_two_names_review`` and ``18_people``.

DBLP lists some people under names too different for ``15_authors`` to link
(``Chris Re`` and ``Christopher Re``; a change of name). ``two_names_queue``
gives a reviewer one row for each, with the evidence and the likeliest first.
``record_same_person`` turns the choice into author IDs and stamps it.
``resolve_people`` adds the decisions to the links of ``15_authors`` and says
which author IDs are one person.

A decision joins or separates IDs and changes no attribution, so clearing it
restores what was there (CIP-0002).
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from difflib import SequenceMatcher
from itertools import combinations
from typing import Any, Dict, List, Mapping, Sequence, Set, Tuple

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.authorships import EDITORS, Authorship, letters
from _compute.dblp_rules import is_numbered
from _compute.fetch import pdf_files
from _compute.links import People, main_id, pair
from _compute.review import UNDECIDED, _flag, _plural

SAME, DIFFERENT, DEFER = "same person", "different people", "defer"
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# (label, what it means), likeliest first.
LIKELIHOODS = (
    ("1 very likely", "They share a co-author, and DBLP knows nobody else of this name."),
    ("2 likely", "They share a co-author, but DBLP knows other people of this name."),
    ("3 probable", "They share no co-author here. DBLP knows nobody else of this name."),
    ("4 check", "They share no co-author here, and DBLP knows other people of this name."),
    ("5 on one paper", "Both names are on the same paper. They are two people, or one listed twice."),
)


def _place(where: str) -> str:
    return where.partition("~")[0]


def _options(n: int) -> List[str]:
    """Every way to say who is who: all, some (for three or more names), or none."""
    some = [" and ".join(_LETTERS[i] for i in group) + " only" for size in range(n - 1, 1, -1)
            for group in combinations(range(n), size)]
    return [UNDECIDED, SAME, *some, DIFFERENT, DEFER]


def partition(choice: str, ids: Sequence[str]) -> str:
    """The author IDs a choice puts together, as ``a1+a2 | a3``; ``""`` if it settles nothing."""
    if choice == SAME:
        groups = [list(ids)]
    elif choice == DIFFERENT:
        groups = [[i] for i in ids]
    elif choice.endswith(" only"):
        chosen = [_LETTERS.index(x) for x in choice[: -len(" only")].split(" and ")]
        if max(chosen) >= len(ids):
            return ""
        groups = [[ids[i] for i in chosen], *([x] for i, x in enumerate(ids) if i not in chosen)]
    else:
        return ""
    return " | ".join("+".join(g) for g in groups)


def _fingerprint(pid: str, sides: Sequence[Tuple[str, Sequence[str]]]) -> str:
    """Hash of who is being compared: the IDs and their spellings. More papers do not make a decision stale."""
    blob = json.dumps([pid, sorted([i, sorted(names)] for i, names in sides)], ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _evidence(pid: str, dblp_name: str, orcids: Sequence[str], meaning: str, sides: Sequence[Dict[str, Any]],
              shared: Sequence[str], info: Mapping[str, Tuple[str, str, str]], options: Sequence[str],
              max_papers: int) -> str:
    lines = [f"**How likely:** {meaning}", "",
             f"**DBLP** has these as one person, [{dblp_name}](https://dblp.org/pid/{pid}.html)"
             + "".join(f" · ORCID [{o}](https://orcid.org/{o})" for o in orcids), ""]
    if shared:
        more = f" and {len(shared) - 12} more" if len(shared) > 12 else ""
        lines += [f"**Co-authors in common ({len(shared)}):** " + "; ".join(shared[:12]) + more, ""]
    for k, side in enumerate(sides):
        lines += [f"**Name {_LETTERS[k]}: {side['name']}** (`{side['id']}`, {_plural(len(side['papers']), 'paper')}"
                  + (f", {_plural(side['edited'], 'volume')} edited" if side["edited"] else "") + ")", ""]
        if len(side["names"]) > 1:
            lines += ["Also spelled: " + "; ".join(x for x in side["names"] if x != side["name"]), ""]
        for place in side["papers"][:max_papers]:
            title, edit, pdf = info.get(place, ("", "", ""))
            links = [f"[{title or place}](https://proceedings.mlr.press/{place}.html) `{place}`"]
            links += [f"[PDF]({pdf})"] if pdf else []
            links += [f"[edit the post]({edit})"] if edit else []
            lines.append("- " + " · ".join(links))
        if len(side["papers"]) > max_papers:
            lines.append(f"- … and {len(side['papers']) - max_papers} more")
        if side["others"]:
            lines += ["", "Frequent co-authors: " + "; ".join(side["others"])]
        lines.append("")
    lines += ["**What the choices mean**", "", f"- `{SAME}`: link all of them", f"- `{DIFFERENT}`: link none of them"]
    if len(sides) > 2:
        lines.append("- `A and B only`: link those, and keep the rest apart")
    lines.append(f"- `{DEFER}`: decide later")
    return "\n".join(lines)


@candidate(
    "two_names_queue",
    Spec(
        inputs={
            "authorships": "sequence",
            "authors": "sequence",
            "author_ids": "sequence",
            "authorship_ids": "sequence",
            "matched_pids": "sequence",
            "matched_people": "sequence",
            "clusters": "sequence",
            "max_papers": "int",
        },
        outputs={"two_names": "sequence", "n_two_names": "int", "likelihood_counts": "mapping"},
        effect="pure",
    ),
    note="List the people DBLP has under several author IDs that are not linked, likeliest first.",
)
def two_names_queue(
    authorships: Sequence[Any],
    authors: Sequence[Dict[str, Any]],
    author_ids: Sequence[Any],
    authorship_ids: Sequence[Any],
    matched_pids: Sequence[Any],
    matched_people: Sequence[Any],
    clusters: Sequence[Dict[str, Any]],
    max_papers: int = 8,
) -> Dict[str, Any]:
    """Return one item per DBLP person whose papers are held by several people of ours."""
    if len(authorship_ids) != len(matched_pids):
        raise ValueError("two_names_queue: the DBLP matches are for other appearances")
    table = [Authorship(*a) for a in authorships]
    person = {str(a["author_id"]): str(a["person"]) for a in authors}
    holder = {a.id: person.get(aid, "") for a, aid in zip(table, author_ids)}
    known = {str(p[0]): p for p in matched_people}

    names: Dict[str, Counter] = defaultdict(Counter)
    papers: Dict[str, Set[str]] = defaultdict(set)
    edited: Counter = Counter()
    team: Dict[str, Dict[str, str]] = defaultdict(dict)
    for a in table:
        if not a.present:
            continue
        who = holder[a.id] or a.form or a.name
        if a.paper.endswith(EDITORS):
            edited[who] += 1
            continue
        team[a.paper][who] = a.name
        papers[who].add(a.paper)
        names[who][a.name] += 1

    held: Dict[str, Set[str]] = defaultdict(set)
    for authorship, pid in zip(authorship_ids, matched_pids):
        if not is_missing_scalar(pid) and pid and holder.get(authorship) and not known[pid][3]:
            held[str(pid)].add(holder[authorship])

    info: Dict[str, Tuple[str, str, str]] = {}
    for c in clusters:
        for place, title, edit, pdf in zip(c.get("papers") or [], c.get("paper_titles") or [],
                                           c.get("paper_edits") or [], c.get("paper_pdfs") or []):
            info.setdefault(place, (title or "", edit or "", pdf or ""))

    items = []
    for pid, found in held.items():
        if len(found) < 2:
            continue
        ids = sorted(found, key=lambda i: (-len(papers[i]), i))
        _, dblp_name, orcids, _ = known[pid]
        others = {i: Counter(w for p in papers[i] for w in team[p] if w not in found) for i in ids}
        label_of = {w: n for i in ids for p in papers[i] for w, n in team[p].items()}
        shared = sorted({label_of[w] for a, b in combinations(ids, 2) for w in others[a].keys() & others[b].keys()})
        together = any(papers[a] & papers[b] for a, b in combinations(ids, 2))
        numbered = is_numbered(dblp_name)
        rank = 4 if together else (0 if shared else 2) + numbered
        main = {i: min(names[i], key=lambda n, c=names[i]: (-c[n], n)) for i in ids}
        close = min(SequenceMatcher(None, letters(main[a]), letters(main[b])).ratio() for a, b in combinations(ids, 2))
        sides = [{"id": i, "name": main[i], "names": sorted(names[i]), "papers": sorted({_place(p) for p in papers[i]}),
                  "edited": edited[i], "others": [label_of[w] for w, _ in others[i].most_common(6)]} for i in ids]
        options = _options(len(ids))
        pdf_urls = [next((info[p][2] for p in s["papers"] if p in info and info[p][2]), "") for s in sides]
        pdf_urls = [u for u in pdf_urls if u][:3]
        label, meaning = LIKELIHOODS[rank]
        items.append(((rank, -len(shared), -close, pid), {
            "dblp_pid": pid,
            "title": " / ".join(s["name"] for s in sides),
            "description": f"{label[2:]} · " + (_plural(len(shared), "co-author") + " in common" if shared
                                               else "no co-author in common")
                           + " · " + " + ".join(str(len(s["papers"])) for s in sides) + " papers",
            "likelihood": label,
            "evidence": _evidence(pid, dblp_name, orcids, meaning, sides, shared, info, options, int(max_papers)),
            "compared_ids": ids,
            "n_shared_coauthors": len(shared),
            "pdf_urls": pdf_urls,
            **pdf_files(pdf_urls),
            "decision_options": options,
            "fingerprint": _fingerprint(pid, [(s["id"], s["names"]) for s in sides]),
        }))
    items.sort(key=lambda item: item[0])
    counts = Counter(item["likelihood"] for _, item in items)
    return {"two_names": [item for _, item in items], "n_two_names": len(items),
            "likelihood_counts": dict(sorted(counts.items()))}


@candidate(
    "record_same_person",
    Spec(
        inputs={
            "choice": "str",
            "compared_ids": "sequence",
            "fingerprint": "str",
            "decided_choice": "str",
            "decided_people": "str",
            "decided_fingerprint": "str",
            "decided_on": "str",
            "reconfirm": "bool",
            "on_date": "str",
        },
        outputs={
            "decided_choice": "str",
            "decided_people": "str",
            "decided_fingerprint": "str",
            "decided_on": "str",
            "review_status": "str",
            "reconfirm": "bool",
        },
        effect="read-io",
    ),
    note="Turn a reviewer's choice about two names into author IDs, stamped with the evidence.",
)
def record_same_person(
    choice: Any = None,
    compared_ids: Any = None,
    fingerprint: Any = None,
    decided_choice: Any = None,
    decided_people: Any = None,
    decided_fingerprint: Any = None,
    decided_on: Any = None,
    reconfirm: Any = False,
    on_date: Any = None,
) -> Dict[str, Any]:
    """Return the stored form of one decision and its status.

    ``decided_people`` holds the author IDs themselves, so the decision keeps
    its meaning if the row later compares other IDs. It is then ``stale`` and
    still in force until the reviewer chooses again or ticks *reconfirm*.
    """
    choice = clean_str(choice)
    if not choice or choice == UNDECIDED:
        return {"decided_choice": "", "decided_people": "", "decided_fingerprint": "", "decided_on": "",
                "review_status": UNDECIDED, "reconfirm": False}
    current, stamp = clean_str(fingerprint), clean_str(decided_fingerprint)
    people, on = clean_str(decided_people), clean_str(decided_on)
    if not stamp or choice != clean_str(decided_choice) or (_flag(reconfirm) and stamp != current):
        ids = [] if is_missing_scalar(compared_ids) else [str(i) for i in compared_ids]
        people, stamp = partition(choice, ids), current
        on = clean_str(on_date) or date.today().isoformat()
    return {"decided_choice": choice, "decided_people": people, "decided_fingerprint": stamp, "decided_on": on,
            "review_status": "current" if stamp == current else "stale", "reconfirm": False}


@candidate(
    "resolve_people",
    Spec(
        inputs={
            "authorships": "sequence",
            "authors": "sequence",
            "author_ids": "sequence",
            "links": "sequence",
            "decided_pids": "sequence",
            "choices": "sequence",
            "decided_choices": "sequence",
            "decided_people": "sequence",
            "decided_on": "sequence",
        },
        outputs={
            "people": "sequence",
            "person_links": "sequence",
            "person_issues": "sequence",
            "n_persons": "int",
            "n_linked_by_reviewer": "int",
        },
        effect="pure",
    ),
    note="Combine the resolver's links with the reviewer's decisions into one record per person.",
)
def resolve_people(
    authorships: Sequence[Any],
    authors: Sequence[Dict[str, Any]],
    author_ids: Sequence[Any],
    links: Sequence[Dict[str, Any]],
    decided_pids: Sequence[Any] = (),
    choices: Sequence[Any] = (),
    decided_choices: Sequence[Any] = (),
    decided_people: Sequence[Any] = (),
    decided_on: Sequence[Any] = (),
) -> Dict[str, Any]:
    """Return one record per person, every link with its maker, and decisions that could not be followed.

    A choice made on the page is turned into author IDs when its stage next
    runs. Until then it is reported here and not applied.

    A decision that two IDs are different people takes out an automatic link
    between them. If they are still one person through a third ID, that is an issue.
    """
    meta = {str(a["author_id"]): a for a in authors}
    issues: List[Dict[str, str]] = []
    apart: Dict[Tuple[str, str], str] = {}
    added: Dict[Tuple[str, str], Dict[str, str]] = {}
    for pid, choice, recorded, text, on in zip(decided_pids, choices, decided_choices, decided_people, decided_on):
        if clean_str(choice, UNDECIDED) != clean_str(recorded, UNDECIDED):
            issues.append({"kind": "not_recorded", "dblp_pid": str(pid),
                           "detail": f"run 17_two_names_review to record: {clean_str(choice, UNDECIDED)}"})
            continue
        if not clean_str(text):
            continue
        groups = [g.split("+") for g in str(text).split(" | ")]
        unknown = sorted({i for g in groups for i in g} - set(meta))
        if unknown:
            issues.append({"kind": "unknown_id", "dblp_pid": str(pid), "detail": ", ".join(unknown)})
            continue
        for first, *others in groups:
            for other in others:
                a, b = pair(first, other)
                added[(a, b)] = {"a": a, "b": b, "made_by": f"reviewer:dblp:{pid}", "on": clean_str(on)}
        for g, h in combinations(groups, 2):
            apart.update({pair(a, b): str(pid) for a in g for b in h})

    kept = [{k: x[k] for k in ("a", "b", "made_by", "on")} for x in links or () if x["standing"]
            and (pair(x["a"], x["b"]) not in apart or str(x["made_by"]).startswith("reviewer:"))]
    all_links = sorted(kept + list(added.values()), key=lambda x: (x["a"], x["b"], x["made_by"]))
    grouped = People((x["a"], x["b"]) for x in all_links)
    for (a, b), pid in sorted(apart.items()):
        if grouped.same((a, b)):
            issues.append({"kind": "still_linked", "dblp_pid": pid, "detail": f"{a} and {b} are linked through another ID"})

    names: Dict[str, Counter] = defaultdict(Counter)
    papers: Dict[str, Set[str]] = defaultdict(set)
    edited: Dict[str, Set[str]] = defaultdict(set)
    person = {aid: main_id(grouped.of(aid), meta) for aid in meta}
    for record, aid in zip(authorships, author_ids):
        a = Authorship(*record)
        if aid and a.present:
            who = person[aid]
            names[who][a.name] += 1
            (edited if a.paper.endswith(EDITORS) else papers)[who].add(a.paper)
    records = []
    for who in sorted(names):
        ids = sorted(grouped.of(who))
        records.append({
            "person": who,
            "name": min(names[who], key=lambda n, c=names[who]: (-c[n], n)),
            "variants": sorted(names[who]),
            "author_ids": ids,
            "n_papers": len(papers[who]),
            "n_volumes_edited": len(edited[who]),
            "external_ids": [e for i in ids for e in meta[i].get("external_ids") or []],
        })
    return {"people": records, "person_links": all_links, "person_issues": issues,
            "n_persons": len(records), "n_linked_by_reviewer": len(added)}
