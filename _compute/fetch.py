"""Candidates for stage ``00_fetch`` (access only).

``fetch_citeproc`` downloads one volume's published ``citeproc.yaml`` into
``files/citeproc/`` and reports provenance. It never raises for a failed
download: a failure is a status in the output store, so a volume that cannot be
fetched is visible rather than silently missing (CIP-0001).

``fetched`` is ``"yes"`` when the file is on disk, the last fetch succeeded and
the row is not marked for refresh. It is the Fetch button's target, so a
present file greys the button and Fetch all skips it.
"""

from __future__ import annotations

import hashlib
import math
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

import yaml

from _compute._candidate import Spec, candidate, clean_str

USER_AGENT = "authorsite-pmlr-author-database/0.1 (+https://github.com/mlresearch/authorsite)"
TIMEOUT_SECONDS = 60


def _flag(value: Any) -> bool:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return False
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")
    return bool(value)


def _volume_key(volume_url: str, citeproc_url: str) -> str:
    """``v362`` or ``r16``: the last path segment of the volume URL."""
    segments = [s for s in urlparse(volume_url).path.split("/") if s]
    if segments:
        return segments[-1]
    # citeproc URLs end .../<key>/assets/bib/citeproc.yaml
    segments = [s for s in urlparse(citeproc_url).path.split("/") if s]
    return segments[-4] if len(segments) >= 4 else ""


def _count_records(raw: bytes) -> int:
    loaded = yaml.safe_load(raw)
    if not isinstance(loaded, list):
        raise ValueError("citeproc.yaml is not a list of records")
    return len(loaded)


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read()


@candidate(
    "citeproc_presence",
    Spec(
        inputs={"volume_url": "str", "citeproc_url": "str", "root": "str", "refresh": "bool"},
        outputs={"local_file": "str", "citeproc_file": "str", "fetched": "str"},
        effect="read-io",
    ),
    note="Which volume files are already on disk; no network.",
)
def citeproc_presence(
    volume_url: str, citeproc_url: str, root: str = "files", refresh: bool = False
) -> Dict[str, Any]:
    """Return the local copy (relative to ``root``), its basename and whether Fetch is done.

    ``citeproc_file`` is the key ``01_papers`` joins its directory read on.
    """
    key = _volume_key(clean_str(volume_url), clean_str(citeproc_url))
    relative = f"citeproc/{key}.yaml" if key else ""
    present = bool(relative) and (Path(clean_str(root, "files")) / relative).is_file()
    return {
        "local_file": relative if present else "",
        "citeproc_file": f"{key}.yaml" if present else "",
        "fetched": "yes" if present and not _flag(refresh) else "",
    }


@candidate(
    "fetch_citeproc",
    Spec(
        inputs={"volume_url": "str", "citeproc_url": "str", "root": "str", "refresh": "bool"},
        outputs={
            "status": "str",
            "bytes": "int",
            "sha256": "str",
            "retrieved": "str",
            "n_records": "int",
            "fetch_note": "str",
            "local_file": "str",
            "citeproc_file": "str",
            "fetched": "str",
            "refresh": "bool",
        },
        effect="external",
    ),
    note=(
        "Access only: downloads one volume's citeproc.yaml under root/citeproc/ "
        "and records status, hash and record count. Never raises for a failed "
        "download; a failure is recorded as a status."
    ),
)
def fetch_citeproc(
    volume_url: str,
    citeproc_url: str,
    root: str = "files",
    refresh: bool = False,
) -> Dict[str, Any]:
    """Fetch one volume's ``citeproc.yaml``; keep the hash stable if unchanged."""
    url = clean_str(citeproc_url)
    key = _volume_key(clean_str(volume_url), url)
    files_root = Path(clean_str(root, "files"))
    relative = f"citeproc/{key}.yaml"
    target = files_root / relative
    retrieved = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def outcome(status: str, note: str, raw: bytes = b"", n_records: int = 0, keep_file: bool = False):
        return {
            "status": status,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest() if raw else "",
            "retrieved": retrieved,
            "n_records": n_records,
            "fetch_note": note,
            "local_file": relative if keep_file else "",
            "citeproc_file": f"{key}.yaml" if keep_file else "",
            "fetched": "yes" if keep_file else "",
            "refresh": False,
        }

    if not url or not key:
        return outcome("no_url", "volume has no usable citeproc URL")
    try:
        raw = _download(url)
    except urllib.error.HTTPError as err:
        return outcome("http_error", f"HTTP {err.code} for {url}")
    except (urllib.error.URLError, OSError, TimeoutError) as err:
        return outcome("network_error", f"{type(err).__name__}: {err}")
    try:
        n_records = _count_records(raw)
    except (yaml.YAMLError, ValueError) as err:
        return outcome("parse_error", f"{type(err).__name__}: {err}", raw=raw)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    note = "" if n_records else "citeproc.yaml has no records"
    return outcome("ok" if n_records else "empty", note, raw, n_records, keep_file=True)
