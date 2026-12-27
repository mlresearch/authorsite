"""Candidates for ``13_dblp_fetch`` and ``14_dblp_match``: DBLP as evidence (CIP-0002).

``fetch_dblp`` takes one snapshot of DBLP's author signatures for every record
whose page is on proceedings.mlr.press, and writes it under ``files/dblp/``.
``match_dblp`` lines the snapshot up with our appearances. Neither decides who
anyone is: that is left to ``15_authors``.

A DBLP *person* is known by a pid, such as ``l/NeilDLawrence``. Some pids are
marked as ambiguous: DBLP keeps papers there that it has not yet told apart, so
such a pid does not stand for one person.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar
from _compute.normalise import _fold

SNAPSHOT = "dblp/signatures.json.gz"
SPARQL_TIMEOUT_SECONDS = 300

_PREFIX = "PREFIX dblp: <https://dblp.org/rdf/schema#> "
_PMLR = "?p dblp:documentPage ?url . FILTER(CONTAINS(STR(?url), 'proceedings.mlr.press')) "
_SIGNATURES = (
    "WHERE { " + _PMLR + "?p dblp:hasSignature ?s . ?s a dblp:AuthorSignature ; "
    "dblp:signatureOrdinal ?position ; dblp:signatureDblpName ?name ; "
    "dblp:signatureCreator ?person . "
    "OPTIONAL { ?s dblp:signatureOrcid ?paper_orcid } "
    "OPTIONAL { ?person dblp:orcid ?orcid } }"
)
QUERY_RELEASE = (
    "SELECT ?modified WHERE { <https://dblp.org/rdf/dblp.nt> "
    "<http://purl.org/dc/terms/modified> ?modified }"
)
QUERY_SIGNATURES = (
    _PREFIX + "SELECT ?p ?url ?position ?name ?person ?paper_orcid ?orcid " + _SIGNATURES
)
QUERY_COUNT = _PREFIX + "SELECT (COUNT(*) AS ?n) " + _SIGNATURES
QUERY_AMBIGUOUS = (
    _PREFIX + "SELECT DISTINCT ?person WHERE { " + _PMLR
    + "?p dblp:hasSignature ?s . ?s dblp:signatureCreator ?person . "
    "?person a dblp:AmbiguousCreator }"
)

_PLACE_RE = re.compile(
    r"proceedings\.mlr\.press/([vr]\d+)/([^/?#]+?)(?:/[^/?#]*)?(?:\.html?|\.pdf)?$"
)


def _sparql(endpoint: str, query: str) -> List[Dict[str, str]]:
    """Run *query* and return its rows; raise ``ValueError`` for anything but a CSV table."""
    request = urllib.request.Request(
        endpoint,
        data=urllib.parse.urlencode({"query": query}).encode("utf-8"),
        headers={"Accept": "text/csv", "User-Agent": "sparql-client/1.0"},
    )
    with urllib.request.urlopen(request, timeout=SPARQL_TIMEOUT_SECONDS) as response:
        text = response.read().decode("utf-8")
    expected = re.findall(r"\?(\w+)", query.split("SELECT", 1)[1].split("WHERE", 1)[0])
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames != expected:
        raise ValueError(f"unexpected columns {reader.fieldnames}")
    rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("a row has the wrong number of values")
    return rows


def proceedings_place(url: Any) -> str:
    """``v80/parmas18a`` for a paper's proceedings page or PDF, else ``""``."""
    match = _PLACE_RE.search(clean_str(url))
    return f"{match.group(1)}/{match.group(2)}" if match else ""


def _pid(uri: str) -> str:
    return uri.rsplit("/pid/", 1)[-1]


def _orcid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def build_snapshot(
    signature_rows: Sequence[Dict[str, str]], ambiguous_rows: Sequence[Dict[str, str]]
) -> Dict[str, Any]:
    """Sorted, repeat-free records from the query rows.

    ``dblp_signatures`` holds ``[place, record, position, name, pid, paper_orcid]``.
    ``paper_orcid`` was given with that paper; ``dblp_person_orcids`` holds those
    on the person's DBLP page, all of them where there are several.
    """
    signatures = set()
    orcids: Dict[str, set] = defaultdict(set)
    for row in signature_rows:
        place = proceedings_place(row["url"])
        if not place:
            continue
        pid = _pid(row["person"])
        signatures.add((place, row["p"].rsplit("/rec/", 1)[-1], int(row["position"]), row["name"],
                        pid, _orcid(row["paper_orcid"])))
        if row["orcid"]:
            orcids[pid].add(_orcid(row["orcid"]))
    return {
        "dblp_signatures": [list(s) for s in sorted(signatures)],
        "dblp_person_orcids": {pid: sorted(orcids[pid]) for pid in sorted(orcids)},
        "dblp_ambiguous": sorted({_pid(row["person"]) for row in ambiguous_rows}),
    }


@candidate(
    "fetch_dblp",
    Spec(
        inputs={"endpoint": "str", "root": "str"},
        outputs={
            "status": "str",
            "fetch_note": "str",
            "release": "str",
            "retrieved": "str",
            "sha256": "str",
            "n_papers": "int",
            "n_signatures": "int",
            "n_people": "int",
            "n_people_with_orcid": "int",
            "n_ambiguous": "int",
            "local_file": "str",
        },
        effect="external",
    ),
    note=(
        "Access only: takes DBLP's author signatures for PMLR papers and writes "
        "one snapshot under root/dblp/. Never raises for a failed fetch; the "
        "status says what went wrong and the last good snapshot is kept."
    ),
)
def fetch_dblp(endpoint: str, root: str = "files") -> Dict[str, Any]:
    """Fetch one complete snapshot, or change nothing on disk and say why.

    The endpoint moves to a new DBLP release daily, so the release is read
    before and after. The rows are also counted by a separate query, which
    catches an answer that was cut short. ``sha256`` is of the records alone:
    it changes only when DBLP's data does.
    """
    endpoint = clean_str(endpoint)
    retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def outcome(status: str, note: str = "", **found: Any) -> Dict[str, Any]:
        blank = {"release": "", "sha256": "", "n_papers": 0, "n_signatures": 0, "n_people": 0,
                 "n_people_with_orcid": 0, "n_ambiguous": 0, "local_file": ""}
        return {"status": status, "fetch_note": note, "retrieved": retrieved, **blank, **found}

    if not endpoint:
        return outcome("no_url", "no endpoint given")
    try:
        release = _sparql(endpoint, QUERY_RELEASE)
        rows = _sparql(endpoint, QUERY_SIGNATURES)
        ambiguous = _sparql(endpoint, QUERY_AMBIGUOUS)
        expected = int(_sparql(endpoint, QUERY_COUNT)[0]["n"])
        release_after = _sparql(endpoint, QUERY_RELEASE)
        if not release or not rows or not ambiguous:
            return outcome("empty", "a query returned no rows")
        if release != release_after:
            return outcome("release_changed", "DBLP moved to a new release during the fetch; try again")
        if len(rows) != expected:
            return outcome("incomplete", f"{len(rows)} of {expected} rows arrived")
        snapshot = build_snapshot(rows, ambiguous)
    except urllib.error.HTTPError as err:
        return outcome("http_error", f"HTTP {err.code}")
    except OSError as err:
        return outcome("network_error", f"{type(err).__name__}: {err}")
    except (ValueError, KeyError, IndexError) as err:
        return outcome("parse_error", f"{type(err).__name__}: {err}")

    text = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    modified = release[0]["modified"]
    stored = [{"Name": "corpus", "dblp_release": modified, "dblp_sha256": sha256, **snapshot}]
    target = Path(clean_str(root, "files")) / SNAPSHOT
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    partial.write_bytes(gzip.compress(json.dumps(stored, ensure_ascii=False).encode("utf-8"), mtime=0))
    partial.replace(target)
    signatures = snapshot["dblp_signatures"]
    return outcome(
        "ok",
        release=modified,
        sha256=sha256,
        n_papers=len({s[0] for s in signatures}),
        n_signatures=len(signatures),
        n_people=len({s[4] for s in signatures}),
        n_people_with_orcid=len(snapshot["dblp_person_orcids"]),
        n_ambiguous=len(snapshot["dblp_ambiguous"]),
        local_file=SNAPSHOT,
    )


def _name_tokens(name: str) -> List[str]:
    """Folded words of a DBLP name, without the number that tells namesakes apart."""
    words = re.split(r"[\s\-\u2010-\u2015]+", re.sub(r"\s\d{4}$", "", name))
    return [t for t in (_fold(w) for w in words) if t]


def _names_agree(form: str, tokens: Sequence[str]) -> bool:
    """Whether a name form (``lawrence|neil d``) can be the DBLP name in *tokens*.

    The family name must be whole words of the DBLP name, however either side
    splits or hyphenates it, or the two names must have the same words in a
    different order.
    """
    family, _, given = form.partition("|")
    if not family:
        return False
    for start in range(len(tokens)):
        joined = ""
        for token in tokens[start:]:
            joined += token
            if joined == family:
                return True
            if len(joined) >= len(family):
                break
    return sorted([family, *given.split()]) == sorted(tokens)


def _plain_umlauts(text: str) -> str:
    """``schoelkopf`` and ``scholkopf`` alike, for names already in the same position."""
    return re.sub(r"([aou])e", r"\1", text)


def _initial_agrees(form: str, tokens: Sequence[str]) -> bool:
    given = form.partition("|")[2]
    return bool(given) and bool(tokens) and tokens[0][:1] == given[:1]


@candidate(
    "match_dblp",
    Spec(
        inputs={
            "appearance_ids": "sequence",
            "appearance_forms": "sequence",
            "appearance_places": "sequence",
            "dblp_signatures": "sequence",
            "dblp_person_orcids": "dict",
            "dblp_ambiguous": "sequence",
            "dblp_release": "str",
            "dblp_sha256": "str",
        },
        outputs={
            "matched_appearances": "sequence",
            "matched_pids": "sequence",
            "matched_by": "sequence",
            "matched_people": "sequence",
            "paper_orcids": "sequence",
            "matched_release": "str",
            "matched_sha256": "str",
            "n_matched": "int",
            "match_counts": "sequence",
            "volume_matches": "sequence",
        },
        effect="pure",
    ),
    note="Which DBLP person signed each author appearance, and how the match was made.",
)
def match_dblp(
    appearance_ids: Sequence[Any] = (),
    appearance_forms: Sequence[Any] = (),
    appearance_places: Sequence[Any] = (),
    dblp_signatures: Sequence[Any] = (),
    dblp_person_orcids: Any = None,
    dblp_ambiguous: Sequence[Any] = (),
    dblp_release: str = "",
    dblp_sha256: str = "",
) -> Dict[str, Any]:
    """Match appearances to DBLP signatures on the same paper.

    Papers match on proceedings place (``v80/parmas18a``). ``matched_by`` then
    says, for each entry of ``matched_appearances``:

    ``position``
        Both sides list the same number of authors, and the names in this
        position agree (``Schoelkopf`` agrees with ``Schölkopf``).
    ``name``
        Otherwise, exactly one unused signature agrees on family name and
        first initial, and it agrees with no other author on the paper.
    ``name_differs``
        DBLP has the paper but neither rule found this author.
    ``several_records``
        More than one DBLP record claims the paper, so it is not used.
    ``no_record``
        DBLP does not have the paper.
    ``editor``
        Not an author; DBLP signatures here are of papers only.

    ``matched_pids`` is empty for the last four. ``matched_people`` holds
    ``[pid, name, orcids, ambiguous]`` for each person matched, and
    ``paper_orcids`` ``[appearance, orcid]`` where one came with the paper.
    """
    ids = [str(a) for a in appearance_ids]
    forms = ["" if is_missing_scalar(f) else str(f) for f in appearance_forms]
    places = ["" if is_missing_scalar(p) else str(p) for p in appearance_places]
    if not len(ids) == len(forms) == len(places):
        raise ValueError("match_dblp: appearance columns differ in length")
    if not dblp_signatures:
        raise ValueError("match_dblp: no DBLP snapshot; run 13_dblp_fetch first")

    signed: Dict[str, Dict[str, List[Tuple[int, str, str, str]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for place, record, position, name, pid, paper_orcid in dblp_signatures:
        signed[place][record].append((int(position), name, pid, paper_orcid))

    by_paper: Dict[str, List[int]] = defaultdict(list)
    pids = [""] * len(ids)
    how = [""] * len(ids)
    paper_orcids: List[List[str]] = []
    names: Dict[str, Counter] = defaultdict(Counter)
    for i, appearance in enumerate(ids):
        paper, role, _ = appearance.rsplit(":", 2)
        if role == "author":
            by_paper[paper].append(i)
        else:
            how[i] = "editor"

    volumes: Dict[str, List[int]] = defaultdict(lambda: [0, 0, 0, 0])
    for rows in by_paper.values():
        place = places[rows[0]]
        records = signed.get(place, {})
        tally = volumes[place.split("/", 1)[0]]
        tally[0] += 1
        tally[1] += len(records) == 1
        tally[2] += len(rows)
        if len(records) != 1:
            for i in rows:
                how[i] = "several_records" if records else "no_record"
            continue
        signatures = sorted(next(iter(records.values())))
        tokens = [_name_tokens(s[1]) for s in signatures]
        found: Dict[int, Tuple[int, str]] = {}
        if len(signatures) == len(rows) == len({s[0] for s in signatures}):
            rows = sorted(rows, key=lambda i: int(ids[i].rsplit(":", 1)[1]))
            for k, i in enumerate(rows):
                if not (_names_agree(forms[i], tokens[k]) or _names_agree(
                    _plain_umlauts(forms[i]), [_plain_umlauts(t) for t in tokens[k]]
                )):
                    continue
                # Two authors with one family name may be listed in another order.
                if not _initial_agrees(forms[i], tokens[k]) and any(
                    _names_agree(forms[i], t) and _initial_agrees(forms[i], t) for t in tokens
                ):
                    continue
                found[i] = (k, "position")
        used = {k for k, _ in found.values()}
        options = {
            i: [k for k in range(len(signatures)) if k not in used
                and _names_agree(forms[i], tokens[k]) and _initial_agrees(forms[i], tokens[k])]
            for i in rows if i not in found
        }
        claims = Counter(k for ks in options.values() for k in ks)
        for i, ks in options.items():
            if len(ks) == 1 and claims[ks[0]] == 1:
                found[i] = (ks[0], "name")
        for i in rows:
            if i not in found:
                how[i] = "name_differs"
                continue
            k, how[i] = found[i]
            _, name, pids[i], paper_orcid = signatures[k]
            names[pids[i]][name] += 1
            tally[3] += 1
            if paper_orcid:
                paper_orcids.append([ids[i], paper_orcid])

    orcids = dblp_person_orcids if isinstance(dblp_person_orcids, dict) else {}
    ambiguous = {str(p) for p in dblp_ambiguous}
    counts = Counter(how)
    return {
        "matched_appearances": ids,
        "matched_pids": pids,
        "matched_by": how,
        "matched_people": [
            [pid, min(names[pid], key=lambda n: (-names[pid][n], n)),
             list(orcids.get(pid) or []), pid in ambiguous]
            for pid in sorted(names)
        ],
        "paper_orcids": paper_orcids,
        "matched_release": clean_str(dblp_release),
        "matched_sha256": clean_str(dblp_sha256),
        "n_matched": counts["position"] + counts["name"],
        "match_counts": [[k, n] for k, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))],
        "volume_matches": [
            [v, *volumes[v]] for v in sorted(volumes, key=lambda v: (v[:1], int(v[1:]) if v[1:].isdigit() else 0))
        ],
    }
