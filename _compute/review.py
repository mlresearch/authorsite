"""Candidates for stages ``05_clusters`` and ``06_review``.

``review_queue`` reads the corpus row written by ``04_candidates`` and picks
the clusters a human should look at: every cluster in ``review_bands`` (by
default the ambiguous ones) and a seeded sample of the medium ones. Each item
carries its evidence, the decisions open to the reviewer and a fingerprint of
the evidence; ``05_clusters`` explodes them to one row per cluster.

``record_decision`` stamps a reviewer's decision with the fingerprint it was
made against. When later volumes change a cluster's forms, fits or papers the
fingerprint changes and the decision is marked ``stale`` until the reviewer
confirms it again (CIP-0001).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any, Dict, List, Sequence

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.fetch import pdf_files

UNDECIDED = "undecided"
_SAMPLE_SPACE = float(16 ** 40)


def evidence_fingerprint(cluster: Dict[str, Any]) -> str:
    """Short hash of the evidence a decision rests on: forms, fit targets and papers."""
    evidence = {k: sorted(cluster.get(k) or []) for k in ("forms", "fits", "papers")}
    blob = json.dumps(evidence, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def in_sample(cluster_id: str, fraction: float, seed: int) -> bool:
    """Seeded, per-cluster sample: membership does not change as other clusters come and go."""
    digest = hashlib.sha1(f"{seed}:{cluster_id}".encode("utf-8")).hexdigest()
    return int(digest, 16) / _SAMPLE_SPACE < fraction


def decision_options(cluster: Dict[str, Any]) -> List[str]:
    """Decisions open for a cluster, first option ``undecided``."""
    if cluster.get("band") == "ambiguous":
        joins = [f"join:{target}" for target in cluster.get("fits") or []]
        return [UNDECIDED, *joins, "separate", "defer"]
    options = [UNDECIDED, "confirm"]
    if (cluster.get("n_forms") or 0) > 1:
        options.append("split_forms")
    return [*options, "homonym", "defer"]


_REASONS = {
    "fits_several": "A form here is compatible with several other clusters, so it was not merged into any of them. "
                    "Decide which cluster, if any, it belongs to.",
    "name_only_merge": "These forms were merged on name compatibility alone, with no coauthor in common. "
                       "Confirm that they are one person.",
    "coauthor_split": "The papers fall into groups with no coauthors in common. "
                      "This may be one person with several collaborations or several people who share a name.",
}
_DECISIONS = {
    "separate": "different person from every cluster it could join",
    "confirm": "the merge is right, one person",
    "split_forms": "the forms are different people and should not share a cluster",
    "homonym": "several people share this name",
    "defer": "decide later",
}


def _plural(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def cluster_evidence(cluster: Dict[str, Any], why: str, options: Sequence[str], max_papers: int = 15) -> str:
    """Markdown a reviewer reads to decide: why selected, what it fits, who and where."""
    reasons = list(cluster.get("reasons") or [])
    lines = ["**Why this cluster is in the queue**", ""]
    if cluster.get("band") == "ambiguous":
        lines.append("- Ambiguous: it could be the same person as more than one other cluster.")
    elif why == "sample":
        lines.append("- A medium-confidence cluster picked at random as a spot check.")
    lines += [f"- {_REASONS.get(r, r)}" for r in reasons]
    forms = list(cluster.get("forms") or [])
    lines += ["", f"**Name forms merged here ({len(forms)}):** " + "; ".join(f"`{f}`" for f in forms)]
    if cluster.get("variants"):
        lines.append("")
        lines.append("**Published spellings:** " + "; ".join(cluster["variants"]))
    fits = list(cluster.get("fits") or [])
    if fits:
        lines += ["", "**Could be the same person as:** " + "; ".join(f"`{f}`" for f in fits)]
    if cluster.get("coauthors"):
        lines += ["", "**Frequent coauthors:** " + "; ".join(cluster["coauthors"])]
    papers = list(cluster.get("papers") or [])
    edits = list(cluster.get("paper_edits") or [])
    pdfs = list(cluster.get("paper_pdfs") or [])
    lines += ["", f"**Papers ({len(papers)}; links open in a new tab):**", ""]
    for k, p in enumerate(papers[:max_papers]):
        links = [f"[`{p}`](https://proceedings.mlr.press/{p}.html)"]
        if k < len(pdfs) and pdfs[k]:
            links.append(f"[PDF]({pdfs[k]})")
        if k < len(edits) and edits[k]:
            links.append(f"[edit the post]({edits[k]})")
        lines.append("- " + " · ".join(links))
    if len(papers) > max_papers:
        lines.append(f"- … and {len(papers) - max_papers} more")
    lines += ["", "**What the decisions mean**", ""]
    for opt in options:
        if opt.startswith("join:"):
            lines.append(f"- `{opt}`: the same person as `{opt[5:]}`")
        elif opt in _DECISIONS:
            lines.append(f"- `{opt}`: {_DECISIONS[opt]}")
    return "\n".join(lines)


@candidate(
    "review_queue",
    Spec(
        inputs={
            "clusters": "sequence",
            "review_bands": "sequence",
            "medium_fraction": "float",
            "sample_seed": "int",
        },
        outputs={"review_items": "sequence", "n_review": "int", "review_counts": "mapping"},
        effect="pure-seeded",
    ),
    note="Select ambiguous clusters and a seeded sample of medium ones for human review.",
)
def review_queue(
    clusters: Sequence[Dict[str, Any]],
    review_bands: Sequence[str] = ("ambiguous",),
    medium_fraction: float = 0.0,
    sample_seed: int = 0,
) -> Dict[str, Any]:
    """Return one review item per selected cluster, sorted by cluster id."""
    bands = {str(b) for b in (review_bands or [])}
    items: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}
    for cluster in clusters or []:
        band = cluster.get("band")
        cid = str(cluster["cluster_id"])
        if band in bands:
            why = "band"
        elif band == "medium" and in_sample(cid, float(medium_fraction), int(sample_seed)):
            why = "sample"
        else:
            continue
        counts[f"{band}:{why}"] = counts.get(f"{band}:{why}", 0) + 1
        options = decision_options(cluster)
        pdf_urls = [u for u in (cluster.get("paper_pdfs") or []) if u][:3]
        reason_text = (
            "ambiguous: fits several clusters" if band == "ambiguous"
            else (", ".join(cluster.get("reasons") or []) or "spot check")
        )
        items.append({
            "cluster_id": cid,
            "title": f"{cluster.get('name', '')} · {band}",
            "description": f"{reason_text} · {_plural(int(cluster.get('n_papers') or 0), 'paper')}, "
                           f"{_plural(len(cluster.get('forms') or []), 'form')}",
            "evidence": cluster_evidence(cluster, why, options),
            "block_key": cluster.get("block_key", ""),
            "name": cluster.get("name", ""),
            "variants": list(cluster.get("variants") or []),
            "forms": list(cluster.get("forms") or []),
            "fits": list(cluster.get("fits") or []),
            "band": band,
            "reasons": list(cluster.get("reasons") or []),
            "selected_by": why,
            "n_papers": int(cluster.get("n_papers") or 0),
            "n_appearances": int(cluster.get("n_appearances") or 0),
            "n_volumes_edited": int(cluster.get("n_volumes_edited") or 0),
            "papers": list(cluster.get("papers") or []),
            "paper_edits": list(cluster.get("paper_edits") or []),
            "paper_pdfs": list(cluster.get("paper_pdfs") or []),
            "pdf_urls": pdf_urls,
            **pdf_files(pdf_urls),
            "coauthors": list(cluster.get("coauthors") or []),
            "decision_options": options,
            "fingerprint": evidence_fingerprint(cluster),
        })
    items.sort(key=lambda item: item["cluster_id"])
    return {"review_items": items, "n_review": len(items), "review_counts": dict(sorted(counts.items()))}


def _flag(value: Any) -> bool:
    if is_missing_scalar(value):
        return False
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


@candidate(
    "record_decision",
    Spec(
        inputs={
            "decision": "str",
            "fingerprint": "str",
            "decided_fingerprint": "str",
            "decided_on": "str",
            "reconfirm": "bool",
            "on_date": "str",
        },
        outputs={
            "decided_fingerprint": "str",
            "decided_on": "str",
            "basis": "str",
            "review_status": "str",
            "reconfirm": "bool",
        },
        effect="read-io",
    ),
    note="Stamp a review decision with the evidence fingerprint and mark it stale when the evidence changes.",
)
def record_decision(
    decision: Any = None,
    fingerprint: Any = None,
    decided_fingerprint: Any = None,
    decided_on: Any = None,
    reconfirm: Any = False,
    on_date: Any = None,
) -> Dict[str, Any]:
    """Return the stamp and status for one cluster's decision.

    ``review_status`` is ``undecided`` with no decision, ``current`` when the
    decision was made against the present evidence and ``stale`` when the
    evidence has changed since. Ticking ``reconfirm`` restamps a stale
    decision. *on_date* (``YYYY-MM-DD``) overrides today's date, for tests.
    """
    choice = clean_str(decision)
    current = clean_str(fingerprint)
    stamp = clean_str(decided_fingerprint)
    stamped_on = clean_str(decided_on)
    today = clean_str(on_date) or date.today().isoformat()
    if not choice or choice == UNDECIDED:
        return {"decided_fingerprint": "", "decided_on": "", "basis": "",
                "review_status": UNDECIDED, "reconfirm": False}
    if not stamp or (_flag(reconfirm) and stamp != current):
        stamp, stamped_on = current, today
    status = "current" if stamp == current else "stale"
    return {"decided_fingerprint": stamp, "decided_on": stamped_on, "basis": "human",
            "review_status": status, "reconfirm": False}
