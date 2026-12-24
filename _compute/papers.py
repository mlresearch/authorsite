"""Candidates for stage ``02_authorships`` at paper grain.

``issued_year`` reads the publication year from a citeproc record's
``issued`` date so that every appearance carries the year of its paper, which
identity resolution uses to separate people who share a name (CIP-0001).
"""

from __future__ import annotations

import re
from typing import Any, Dict

from _compute._candidate import Spec, candidate, clean_str, is_missing_scalar


@candidate(
    "issued_year",
    Spec(
        inputs={"issued": "dict", "published": "str"},
        outputs={"year": "int"},
        effect="pure",
    ),
    note="Publication year from citeproc issued.date-parts, else from published.",
)
def issued_year(issued: Any = None, published: str = "") -> Dict[str, Any]:
    """Return ``{"year": int}``, or ``{"year": None}`` when no date is recorded.

    PMLR writes ``date-parts`` flat (``[2018, 8, 6]``); the citeproc
    standard nests it (``[[2018, 8, 6]]``). Both are accepted.
    """
    parts = issued.get("date-parts") if isinstance(issued, dict) else None
    while isinstance(parts, (list, tuple)) and parts and isinstance(parts[0], (list, tuple)):
        parts = parts[0]
    if isinstance(parts, (list, tuple)) and parts and not is_missing_scalar(parts[0]):
        try:
            return {"year": int(parts[0])}
        except (TypeError, ValueError):
            pass
    match = re.match(r"\s*(\d{4})", clean_str(published))
    return {"year": int(match.group(1)) if match else None}
