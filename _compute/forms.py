"""Candidate for stage ``07_name_forms``: published name forms that need a human look.

``flagged_forms`` reads the appearance table written by ``03_normalise`` and
groups the appearances whose name carries a flag by the form as published
(given, family, prefix and suffix). Each form lists the papers where it
appears, so a reviewer can open the paper and check the name against the PDF.

The published name lives in the volume repositories (the ``edit`` link on each
paper points to the post), so a correction is made there and the next fetch
picks it up. Nothing here changes the stored names (CIP-0001).
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Sequence

from _compute._candidate import Spec, candidate, clean_str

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


def form_fingerprint(form: str, flags: Sequence[str]) -> str:
    """Short hash of the evidence a fix decision rests on: the form and its flags."""
    blob = json.dumps({"form": form, "flags": sorted(flags)}, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _flag_kind(flag: str) -> str:
    return flag.rsplit(":", 1)[-1]


def _priority(flags: Sequence[str]) -> int:
    return min((_PRIORITY.get(_flag_kind(f), 3) for f in flags), default=9)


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
    ignore_flags: Sequence[str] = (),
    example_papers: int = 3,
) -> Dict[str, Any]:
    """Return one item per published form that carries a flag not in *ignore_flags*."""
    ignored = {str(f) for f in (ignore_flags or [])}
    forms: Dict[str, Dict[str, Any]] = {}
    columns = (papers, paper_ids, citeproc_files, edits, pdfs, givens, families, prefixes, suffixes,
               name_norms, name_flags)
    for paper, pid, cfile, edit, pdf, given, family, prefix, suffix, norm, flags in zip(*columns):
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
            }
        item["flags"].update(flags)
        item["n_appearances"] += 1
        paper_key = f"{_volume(clean_str(cfile))}/{clean_str(pid)}"
        item["papers"].setdefault(paper_key, (clean_str(edit), clean_str(pdf)))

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
        items.append({
            "form_id": item["form_id"],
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
            "pdf_urls": [item["papers"][p][1] for p in shown],
            "fix_options": list(FIX_OPTIONS),
            "fingerprint": form_fingerprint(item["form_id"], flags),
        })
    items.sort(key=lambda i: (i["priority"], i["form_id"]))
    return {"form_items": items, "n_forms": len(items), "flag_counts": dict(sorted(counts.items()))}
