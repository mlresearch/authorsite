"""Candidate for stage ``10_groups``: one page per consortium or team.

A group exists when ``07_name_forms`` flags a published form as a non-person
and a reviewer confirms it in ``09_name_review`` with the ``group`` decision.
The reviewer's ``group_name`` is the canonical name; a blank name accepts the
suggested group. Spellings confirmed under the same name (compared after
ASCII folding) become one group, and the group lists every paper any of its
spellings appears on. Forms not yet decided can be shown as proposed groups
with ``include_proposed_groups``; any other decision excludes the form.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.normalise import _fold

GROUP = "group"
UNDECIDED = "undecided"


def _papers(value: Any) -> List[Dict[str, Any]]:
    if is_missing_scalar(value) or not isinstance(value, (list, tuple)):
        return []
    return [p for p in value if isinstance(p, dict) and p.get("paper")]


def _plural(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def group_page(group: Dict[str, Any]) -> str:
    """Markdown for one group: status, the spellings it was published under and its papers."""
    lines = [f"## {group['name']}", ""]
    if group["status"] == "proposed":
        lines += ["_Proposed group: no reviewer has confirmed it in `09_name_review` yet._", ""]
    lines += ["**Published as:** " + "; ".join(f"`{s}`" for s in group["spellings"]), ""]
    lines += [f"**Papers** ({_plural(group['n_papers'], 'paper')}):", ""]
    for p in group["papers"]:
        links = [f"[proceedings page]({p['url']})", f"[PDF]({p['pdf']})" if p.get("pdf") else ""]
        venue = f" *{p['venue']}*" if p.get("venue") else ""
        year = f" ({p['year']})" if p.get("year") else ""
        title = p.get("title") or p["paper"]
        lines.append(f"- **{title}**{venue}{year} · " + " · ".join(x for x in links if x))
    return "\n".join(lines)


@candidate(
    "group_pages",
    Spec(
        inputs={
            "form_ids": "sequence",
            "decisions": "sequence",
            "group_names": "sequence",
            "suggested_groups": "sequence",
            "publisheds": "sequence",
            "group_papers": "sequence",
            "include_proposed_groups": "bool",
        },
        outputs={"group_items": "sequence", "n_groups": "int", "n_proposed": "int"},
        effect="pure",
    ),
    note="Merge the name forms confirmed as one group and list the group's papers.",
)
def group_pages(
    form_ids: Sequence[Any],
    decisions: Sequence[Any],
    group_names: Sequence[Any],
    suggested_groups: Sequence[Any],
    publisheds: Sequence[Any],
    group_papers: Sequence[Any],
    include_proposed_groups: Any = False,
) -> Dict[str, Any]:
    """Return one item per group, confirmed groups first, then proposed ones."""
    proposed_too = (not is_missing_scalar(include_proposed_groups)) and str(
        include_proposed_groups).strip().lower() in {"true", "1", "yes"}
    groups: Dict[str, Dict[str, Any]] = {}
    for fid, decision, name, suggested, published, papers in zip(
            form_ids, decisions, group_names, suggested_groups, publisheds, group_papers):
        choice = clean_str(decision) or UNDECIDED
        suggested = clean_str(suggested)
        if choice == GROUP:
            status, canonical = "confirmed", clean_str(name) or suggested
        elif choice == UNDECIDED and proposed_too and suggested:
            status, canonical = "proposed", suggested
        else:
            continue
        key = _fold(canonical)
        if not key:
            continue
        gkey = f"{status}:{key}"
        group = groups.setdefault(gkey, {"group_id": key, "name": canonical, "status": status,
                                         "forms": [], "spellings": [], "papers": {}})
        group["forms"].append(clean_str(fid, allow_empty=True))
        spelling = clean_str(published) or clean_str(fid)
        if spelling not in group["spellings"]:
            group["spellings"].append(spelling)
        for paper in _papers(papers):
            group["papers"].setdefault(paper["paper"], dict(paper))

    confirmed = {g["group_id"] for g in groups.values() if g["status"] == "confirmed"}
    items: List[Dict[str, Any]] = []
    for group in groups.values():
        if group["status"] == "proposed" and group["group_id"] in confirmed:
            continue
        papers = sorted(group["papers"].values(), key=lambda p: (str(p.get("year", "")), p["paper"]))
        record = {**group, "papers": papers, "n_papers": len(papers),
                  "spellings": sorted(group["spellings"]), "forms": sorted(group["forms"])}
        record["title"] = f"{group['name']} · {group['status']}"
        record["description"] = (f"{_plural(len(papers), 'paper')}, "
                                 f"{_plural(len(record['spellings']), 'published spelling')}.")
        record["page"] = group_page(record)
        items.append(record)
    items.sort(key=lambda g: (g["status"] != "confirmed", g["group_id"]))
    n_proposed = sum(g["status"] == "proposed" for g in items)
    return {"group_items": items, "n_groups": len(items) - n_proposed, "n_proposed": n_proposed}
