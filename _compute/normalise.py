"""Candidates for stage ``03_normalise`` at appearance grain.

``normalise_name`` turns a published citeproc name into a tidy Unicode form
and a blocking key for identity resolution (CIP-0001). The raw ``given``,
``family``, ``prefix`` and ``suffix`` stay untouched in ``02_authorships``;
this stage writes only the derived fields.

The LaTeX decoding is the inverse of papersite's ``unicode_replacements.yml``
(Unicode to LaTeX for BibTeX tidying). The accent and control-word tables
below are LaTeX semantics rather than study data, so they live here; the
regression tests check every letter entry of the papersite table against them.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List

from _compute._candidate import Spec, candidate, is_missing_scalar

# Accent commands to Unicode combining marks.
_ACCENTS = {
    "'": "\u0301",  # acute
    "`": "\u0300",  # grave
    "^": "\u0302",  # circumflex
    '"': "\u0308",  # diaeresis
    "~": "\u0303",  # tilde
    "=": "\u0304",  # macron
    ".": "\u0307",  # dot above
    "u": "\u0306",  # breve
    "v": "\u030c",  # caron
    "H": "\u030b",  # double acute
    "r": "\u030a",  # ring above
    "c": "\u0327",  # cedilla
    "k": "\u0328",  # ogonek
    "d": "\u0323",  # dot below
    "b": "\u0331",  # macron below
}

# Control words that stand for a letter. ``polishl`` is the Polish-babel
# macro for ł; ``textsc\char13`` is a typewriter right quote, i.e. an apostrophe.
_CONTROL_WORDS = {
    "polishl": "ł",
    "ss": "ß",
    "aa": "å",
    "AA": "Å",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "o": "ø",
    "O": "Ø",
    "l": "ł",
    "L": "Ł",
    "i": "ı",
    "j": "ȷ",
}

# Characters with no place in a name, mapped to their plain form.
_CHARACTERS = {
    "\u00a0": " ",  # no-break space
    "\u2009": " ",  # thin space
    "\u202f": " ",  # narrow no-break space
    "\u200b": "",  # zero width space
    "\u200c": "",  # zero width non-joiner
    "\u00ad": "",  # soft hyphen
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\u2010": "-",  # hyphen
    "\u2011": "-",  # non-breaking hyphen
}

_ACCENT_RE = re.compile(
    r"\\(['`^\"~=.])\s*(?:\{\s*(\\[A-Za-z]+|[A-Za-z]?)\s*\}|(\\[A-Za-z]+|[A-Za-z]))"
    r"|\\([uvHrckdb])(?:\s*\{\s*(\\[A-Za-z]+|[A-Za-z]?)\s*\}|\s+([A-Za-z]))"
)
_SPECIAL_RE = re.compile(r"\\textsc\s*\\char\s*13\s*|\\textquoteright\s*")
_CONTROL_RE = re.compile(r"\\([A-Za-z]+)(\s*(?:\{\})?)")
# Babel-german shorthand with the backslash lost: L"ahner, Fa"icel.
_STRAY_UMLAUT_RE = re.compile(r'"([AEIOUaeiou])')
_INITIALS_RE = re.compile(r"(?<=\b[A-Z]\.)(?=[A-Z])")
_PAREN_RE = re.compile(r"\([^()]*\)")
_NON_PERSON_RE = re.compile(
    r"\b(Initiative|Consortium|Group|Collaboration|Team|Network)\b", re.I
)
# Lead-ins a group name is published with ("for the ADNI", "on behalf of the ...").
_GROUP_LEAD_RE = re.compile(r"^(?:for\s+|on\s+behalf\s+of\s+)?(?:the\s+)?", re.I)
_AFFILIATION_RE = re.compile(
    r"\b(Institute|University|Universit[éy]|Lab|Laboratory|INRIA|Inria|LIP6|Lip6|"
    r"NeurIPS|Department|Finland|Paris|Rocquencourt)\b|[;&*/@0-9]"
)

# YAML 1.1 reads the Korean surname "No" as the boolean False; the citeproc
# files hold only "No" in that position (checked against files/citeproc/).
_BOOLEAN_NAMES = {False: "No", True: "Yes"}


def _letter(token: str) -> str:
    """A base letter, or the letter a control word such as ``\\i`` stands for."""
    if token.startswith("\\"):
        return _CONTROL_WORDS.get(token[1:], token)
    return token


def decode_latex(text: str) -> str:
    """Replace LaTeX accents and letter macros with Unicode, then NFC-compose."""

    def accent(match: re.Match) -> str:
        if match.group(1) is not None:
            mark = _ACCENTS[match.group(1)]
            base = match.group(2) if match.group(2) is not None else match.group(3)
        else:
            mark = _ACCENTS[match.group(4)]
            base = match.group(5) if match.group(5) is not None else match.group(6)
        base = _letter(base or "")
        if base == "ı" or base == "ȷ":
            base = {"ı": "i", "ȷ": "j"}[base]
        return base + mark if base else mark

    def control(match: re.Match) -> str:
        word = match.group(1)
        if word in _CONTROL_WORDS:
            return _CONTROL_WORDS[word]
        # A lost accent can leave a known macro glued to letters (Bj\orn):
        # take the longest known macro prefix and keep the rest as text.
        for size in range(len(word) - 1, 0, -1):
            if word[:size] in _CONTROL_WORDS:
                return _CONTROL_WORDS[word[:size]] + word[size:] + match.group(2)
        return match.group(0)

    text = _SPECIAL_RE.sub("'", text)
    text = _ACCENT_RE.sub(accent, text)
    text = _CONTROL_RE.sub(control, text)
    text = re.sub(r"\{([^{}\\]*)\}", r"\1", text)
    return unicodedata.normalize("NFC", text)


def tidy_name_part(value: Any) -> Dict[str, Any]:
    """Tidy one name part; return the text and the flags raised on the way."""
    flags: List[str] = []
    if is_missing_scalar(value):
        return {"text": "", "flags": flags}
    if isinstance(value, bool):
        flags.append("yaml_boolean")
        return {"text": _BOOLEAN_NAMES[value], "flags": flags}
    if isinstance(value, (int, float)):
        flags.append("numeric_name")
        return {"text": str(int(value)) if float(value).is_integer() else str(value), "flags": flags}

    text = str(value)
    for char, plain in _CHARACTERS.items():
        text = text.replace(char, plain)
    text = unicodedata.normalize("NFC", text)
    if "\\" in text:
        decoded = decode_latex(text)
        flags.append("latex_decoded")
        if "\\" in decoded:
            flags.append("latex_unresolved")
        text = decoded
    if '"' in text:
        text = unicodedata.normalize("NFC", _STRAY_UMLAUT_RE.sub("\\1\u0308", text))
        flags.append("stray_quote_umlaut" if '"' not in text else "stray_quote")
    text = _INITIALS_RE.sub(" ", text)
    text = re.sub(r"\.(?=[A-Z][a-z])", ". ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return {"text": text, "flags": flags}


def _fold(text: str) -> str:
    """ASCII-fold and lowercase for blocking: Kotłowski, O'Reilly -> kotlowski, oreilly."""
    text = _PAREN_RE.sub(" ", text)
    for char, plain in {"ł": "l", "Ł": "l", "ø": "o", "Ø": "o", "ß": "ss", "æ": "ae",
                        "Æ": "ae", "œ": "oe", "Œ": "oe", "ı": "i", "đ": "d", "Đ": "d"}.items():
        text = text.replace(char, plain)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", text.lower())


@candidate(
    "normalise_name",
    Spec(
        inputs={"given": "any", "family": "any", "prefix": "any", "suffix": "any"},
        outputs={
            "given_norm": "str",
            "family_norm": "str",
            "prefix_norm": "str",
            "suffix_norm": "str",
            "name_norm": "str",
            "block_key": "str",
            "name_flags": "list",
            "group_name": "str",
            "group_key": "str",
        },
        effect="pure",
    ),
    note="Unicode-tidy a citeproc name, flag what could not be resolved, and build a blocking key.",
)
def normalise_name(
    given: Any = None, family: Any = None, prefix: Any = None, suffix: Any = None
) -> Dict[str, Any]:
    """Return tidy name parts, a display name, a blocking key and flags.

    The blocking key is the ASCII-folded family name (without prefix or
    parentheticals) and the first given initial, ``"lawrence|n"``. Prefixes are
    left out because PMLR records "van der Maaten" both ways.

    A name flagged ``non_person`` (a consortium, initiative or team) gets no
    blocking key, so it stays out of person clustering. It gets a
    ``group_name`` instead, the name with lead-ins such as "for the" removed,
    and a ``group_key`` (the folded group name) on which its spellings meet.
    """
    parts = {key: tidy_name_part(value) for key, value in
             (("given", given), ("family", family), ("prefix", prefix), ("suffix", suffix))}
    flags: List[str] = []
    for key, part in parts.items():
        flags.extend(f"{key}:{flag}" for flag in part["flags"])
    g, f, p, s = (parts[k]["text"] for k in ("given", "family", "prefix", "suffix"))

    if not g:
        flags.append("missing_given")
    if not f:
        flags.append("missing_family")
    for key, text in (("given", g), ("family", f)):
        if "(" in text or ")" in text:
            flags.append(f"{key}:parenthetical")
        if _AFFILIATION_RE.search(text) or text.count("(") != text.count(")"):
            flags.append(f"{key}:affiliation_suspect")
        if len(text) > 3 and text.isupper():
            flags.append(f"{key}:all_caps")
    is_group = bool(_NON_PERSON_RE.search(" ".join((g, f))))
    if is_group:
        flags.append("non_person")

    family_key = _fold(f)
    given_key = _fold(g)
    block_key = f"{family_key}|{given_key[:1]}" if family_key and not is_group else ""
    name_norm = " ".join(t for t in (g, p, f) if t)
    if s:
        name_norm = f"{name_norm}, {s}" if name_norm else s
    group_name = _GROUP_LEAD_RE.sub("", name_norm, count=1).strip() if is_group else ""
    return {
        "group_name": group_name,
        "group_key": _fold(group_name),
        "given_norm": g,
        "family_norm": f,
        "prefix_norm": p,
        "suffix_norm": s,
        "name_norm": name_norm,
        "block_key": block_key,
        "name_flags": flags,
    }
