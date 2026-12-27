"""Candidate for stage ``07_name_forms``: published name forms that need a human look.

``flagged_forms`` reads the appearance table written by ``03_normalise`` and
groups the appearances whose name carries a flag by the form as published
(given, family, prefix and suffix). Each form lists the papers where it
appears, so a reviewer can open the paper and check the name against the PDF.

The published name lives in the volume repositories (the ``edit`` link on each
paper points to the post), so a correction is made there and the next fetch
picks it up. Nothing here changes the stored names (CIP-0001).

A form flagged ``non_person`` is a candidate group (a consortium or team).
Its options start with ``group``: the reviewer confirms it and gives the
canonical group name, and spellings given the same name become one group.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Sequence

from _compute._candidate import Spec, candidate, clean_str
from _compute.fetch import pdf_files

# Lower number = look at it sooner.
_PRIORITY = {
    "non_person": 0,
    "missing_family": 0,
    "numeric_name": 0,
    "yaml_boolean": 1,
    "affiliation_suspect": 1,
    "parenthetical": 2,
    "missing_given": 2,
    "stray_quote": 3,
    "stray_quote_umlaut": 3,
    "all_caps": 4,
    "latex_unresolved": 1,
    "latex_decoded": 5,
}


def form_id(given: str, family: str, prefix: str = "", suffix: str = "") -> str:
    """Stable key for a published form: ``given|family|prefix|suffix`` with empty tails dropped."""
    parts = [given, family, prefix, suffix]
    while parts and not parts[-1]:
        parts.pop()
    return "|".join(parts)


FIX_OPTIONS = ("undecided", "fix_at_source", "not_a_person", "leave_as_published", "defer")
GROUP_OPTIONS = ("undecided", "group", "fix_at_source", "leave_as_published", "defer")


def form_fingerprint(form: str, flags: Sequence[str]) -> str:
    """Short hash of the evidence a fix decision rests on: the form and its flags."""
    blob = json.dumps({"form": form, "flags": sorted(flags)}, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _flag_kind(flag: str) -> str:
    return flag.rsplit(":", 1)[-1]


def _priority(flags: Sequence[str]) -> int:
    return min((_PRIORITY.get(_flag_kind(f), 3) for f in flags), default=9)


_EXPLANATIONS = {
    "non_person": "Looks like a group, consortium or organisation, not a person.",
    "missing_given": "No given name is recorded.",
    "missing_family": "No family name is recorded.",
    "numeric_name": "The name was read as a number.",
    "yaml_boolean": "The name was read as a yes/no value (for example the family name Ng or No).",
    "affiliation_suspect": "The field looks like an affiliation or has unbalanced brackets.",
    "parenthetical": "The field contains a bracketed phrase.",
    "stray_quote": "A stray quotation mark sits inside the name.",
    "stray_quote_umlaut": "A double quote stands where an umlaut was probably meant.",
    "all_caps": "The field is in capitals and probably needs normal capitalisation.",
    "latex_unresolved": "The field holds LaTeX that could not be decoded.",
    "latex_decoded": "The field held LaTeX accents that were decoded.",
}


def explain_flag(flag: str) -> str:
    """Plain-language reason for a flag such as ``family:all_caps``."""
    kind = _flag_kind(flag)
    text = _EXPLANATIONS.get(kind, kind.replace("_", " "))
    field = flag.split(":", 1)[0] if ":" in flag else ""
    return f"{text} ({field} name)" if field else text


def _plural(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def form_evidence(item: Dict[str, Any], papers: Dict[str, Any], shown: Sequence[str]) -> str:
    """Markdown a reviewer reads to decide: why flagged, the parts, and per-paper links."""
    lines = ["**Why this form was flagged**", ""]
    lines += [f"- `{flag}`: {explain_flag(flag)}" for flag in item["flags"]]
    parts = [f"{k} `{item[k]}`" for k in ("given", "prefix", "family", "suffix") if item[k]]
    lines += ["", "**As published:** " + (", ".join(parts) or "(empty)")]
    if item["suggestion"]:
        lines += ["", f"**Normalised form that the pipeline would use:** {item['suggestion']}"]
    if item.get("suggested_group"):
        lines += ["", f"**Suggested group:** {item['suggested_group']}. Choose `group` to confirm it; "
                      "leave the group name blank to accept this name, or type the canonical name "
                      "so that other spellings join the same group."]
    lines += ["", f"**Check against the paper** ({_plural(item['n_papers'], 'paper')}, "
                  f"{_plural(item['n_appearances'], 'appearance')}):", ""]
    for key in shown:
        edit, pdf = papers[key]
        links = [f"[PDF]({pdf})" if pdf else "", f"[proceedings page](https://proceedings.mlr.press/{key}.html)",
                 f"[edit the post]({edit})" if edit else ""]
        lines.append(f"- `{key}`: " + " · ".join(x for x in links if x))
    if item["n_papers"] > len(shown):
        lines.append(f"- … and {item['n_papers'] - len(shown)} more papers")
    return "\n".join(lines)


def _year(value: Any) -> str:
    text = clean_str(value)
    return text[:-2] if re.fullmatch(r"\d+\.0", text) else text


def _group_papers(item: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sorted(item["details"].values(), key=lambda d: (d["year"], d["paper"]))


def _volume(citeproc_file: str) -> str:
    return re.sub(r"\.ya?ml$", "", citeproc_file)


@candidate(
    "flagged_forms",
    Spec(
        inputs={
            "papers": "sequence",
            "paper_ids": "sequence",
            "citeproc_files": "sequence",
            "edits": "sequence",
            "pdfs": "sequence",
            "givens": "sequence",
            "families": "sequence",
            "prefixes": "sequence",
            "suffixes": "sequence",
            "name_norms": "sequence",
            "name_flags": "sequence",
            "group_names": "sequence",
            "titles": "sequence",
            "venues": "sequence",
            "years": "sequence",
            "ignore_flags": "sequence",
            "example_papers": "int",
        },
        outputs={"form_items": "sequence", "n_forms": "int", "flag_counts": "mapping"},
        effect="pure",
    ),
    note="Group flagged appearances by published name form, with example papers to check.",
)
def flagged_forms(
    papers: Sequence[Any],
    paper_ids: Sequence[Any],
    citeproc_files: Sequence[Any],
    edits: Sequence[Any],
    pdfs: Sequence[Any],
    givens: Sequence[Any],
    families: Sequence[Any],
    prefixes: Sequence[Any],
    suffixes: Sequence[Any],
    name_norms: Sequence[Any],
    name_flags: Sequence[Any],
    group_names: Sequence[Any] = (),
    titles: Sequence[Any] = (),
    venues: Sequence[Any] = (),
    years: Sequence[Any] = (),
    ignore_flags: Sequence[str] = (),
    example_papers: int = 3,
) -> Dict[str, Any]:
    """Return one item per published form that carries a flag not in *ignore_flags*.

    A form with a suggested group also carries ``group_papers``, every paper it
    appears on with title, venue and year, for the group pages (stage 10).
    """
    n = len(papers)
    group_names = list(group_names) or [""] * n
    titles = list(titles) or [""] * n
    venues = list(venues) or [""] * n
    years = list(years) or [""] * n
    ignored = {str(f) for f in (ignore_flags or [])}
    forms: Dict[str, Dict[str, Any]] = {}
    columns = (papers, paper_ids, citeproc_files, edits, pdfs, givens, families, prefixes, suffixes,
               name_norms, name_flags, group_names, titles, venues, years)
    for (paper, pid, cfile, edit, pdf, given, family, prefix, suffix, norm, flags, group,
         title, venue, year) in zip(*columns):
        flags = [str(f) for f in (flags if isinstance(flags, (list, tuple)) else []) if str(f)]
        flags = [f for f in flags if _flag_kind(f) not in ignored]
        if not flags:
            continue
        g, f, p, s = (clean_str(x, allow_empty=True) for x in (given, family, prefix, suffix))
        key = form_id(g, f, p, s)
        item = forms.get(key)
        if item is None:
            item = forms[key] = {
                "form_id": key, "given": g, "family": f, "prefix": p, "suffix": s,
                "name_norm": clean_str(norm), "flags": set(), "papers": {}, "n_appearances": 0,
                "group": clean_str(group, allow_empty=True), "details": {},
            }
        item["flags"].update(flags)
        item["n_appearances"] += 1
        paper_key = f"{_volume(clean_str(cfile))}/{clean_str(pid)}"
        item["papers"].setdefault(paper_key, (clean_str(edit), clean_str(pdf)))
        item["details"].setdefault(paper_key, {
            "paper": paper_key, "title": clean_str(title), "venue": clean_str(venue),
            "year": _year(year), "pdf": clean_str(pdf), "edit": clean_str(edit),
            "url": f"https://proceedings.mlr.press/{paper_key}.html",
        })

    items: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}
    for item in forms.values():
        flags = sorted(item["flags"])
        for kind in {_flag_kind(f) for f in flags}:
            counts[kind] = counts.get(kind, 0) + 1
        published = " ".join(t for t in (item["given"], item["prefix"], item["family"]) if t)
        if item["suffix"]:
            published = f"{published}, {item['suffix']}"
        shown = sorted(item["papers"])[: max(int(example_papers), 1)]
        flag_kinds = sorted({_flag_kind(f) for f in flags})
        record = {"given": item["given"], "family": item["family"], "prefix": item["prefix"],
                  "suffix": item["suffix"], "flags": flags,
                  "suggestion": item["name_norm"] if item["name_norm"] != published else "",
                  "suggested_group": item["group"],
                  "n_papers": len(item["papers"]), "n_appearances": item["n_appearances"]}
        pdf_urls = [item["papers"][p][1] for p in shown if item["papers"][p][1]]
        items.append({
            "form_id": item["form_id"],
            "title": f"{published or '(empty name)'} · {', '.join(flag_kinds)}",
            "description": f"{explain_flag(flags[0])} {_plural(len(item['papers']), 'paper')}.",
            "evidence": form_evidence(record, item["papers"], shown),
            "given": item["given"],
            "family": item["family"],
            "prefix": item["prefix"],
            "suffix": item["suffix"],
            "published": published,
            "name_norm": item["name_norm"],
            "flags": flags,
            "priority": _priority(flags),
            "n_appearances": item["n_appearances"],
            "n_papers": len(item["papers"]),
            "suggestion": item["name_norm"] if item["name_norm"] != published else "",
            "examples": shown,
            "edit_urls": [item["papers"][p][0] for p in shown if item["papers"][p][0]],
            "pdf_urls": pdf_urls,
            **pdf_files(pdf_urls),
            "suggested_group": item["group"],
            "group_papers": _group_papers(item) if item["group"] else [],
            "fix_options": list(GROUP_OPTIONS if "non_person" in flag_kinds else FIX_OPTIONS),
            "fingerprint": form_fingerprint(item["form_id"], flags),
        })
    items.sort(key=lambda i: (i["priority"], i["form_id"]))
    return {"form_items": items, "n_forms": len(items), "flag_counts": dict(sorted(counts.items()))}
