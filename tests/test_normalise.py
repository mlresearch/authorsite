"""Regression cases for ``_compute.normalise`` (stage 03_normalise)."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest
import yaml

from _compute.normalise import decode_latex, normalise_name, tidy_name_part

PAPERSITE_TABLE = Path(__file__).resolve().parents[2] / "papersite" / "unicode_replacements.yml"


def _papersite_letter_cases():
    if not PAPERSITE_TABLE.exists():
        return []
    table = yaml.safe_load(PAPERSITE_TABLE.read_text(encoding="utf-8"))
    cases = []
    for char, entry in table.items():
        latex = entry["replacement"] if isinstance(entry, dict) else entry
        # Math-mode entries ($\epsilon$ for ǫ) are deliberately lossy, not letters.
        if len(char) == 1 and "LATIN" in unicodedata.name(char, "") and "\\" in latex and "$" not in latex:
            cases.append((char, latex))
    return cases


@pytest.mark.skipif(not PAPERSITE_TABLE.exists(), reason="papersite checkout not alongside authorsite")
@pytest.mark.parametrize("char,latex", _papersite_letter_cases())
def test_papersite_letter_replacements_invert(char, latex):
    assert decode_latex(latex) == unicodedata.normalize("NFC", char)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ('\\"{u}', "ü"),
        ("\\'e", "é"),
        ("\\'{\\i}", "í"),
        ("\\v{s}", "š"),
        ("\\c c", "ç"),
        ("\\H{o}", "ő"),
        ("{\\o}", "ø"),
        ("{\\ss}", "ß"),
        ("Kot\\polishlowski", "Kotłowski"),
        ("D\\textsc\\char13Acunto", "D'Acunto"),
        ("O\\textsc\\char13Reilly", "O'Reilly"),
        ("Bj\\orn Sand", "Bjørn Sand"),
        ("\\o st", "øst"),
        ("{\\o} st", "ø st"),
    ],
)
def test_decode_latex(raw, expected):
    assert decode_latex(raw) == expected


@pytest.mark.parametrize(
    "raw,expected,flag",
    [
        ('L"ahner', "Lähner", "stray_quote_umlaut"),
        ('K"ording', "Körding", "stray_quote_umlaut"),
        ('Fa"icel', "Faïcel", "stray_quote_umlaut"),
        ('Finland"', 'Finland"', "stray_quote"),
        ("De\u00a0Bock", "De Bock", None),
        ("Steven C.H.", "Steven C. H.", None),
        ("I.Khan", "I. Khan", None),
        ("C.L.Philip", "C. L. Philip", None),
        ("Jose\u0301", "José", None),
        (False, "No", "yaml_boolean"),
        (1989, "1989", "numeric_name"),
        (None, "", None),
    ],
)
def test_tidy_name_part(raw, expected, flag):
    part = tidy_name_part(raw)
    assert part["text"] == expected
    if flag:
        assert flag in part["flags"]
    else:
        assert part["flags"] == []


def test_normalise_name_blocks_on_folded_family_and_initial():
    out = normalise_name(given="Mark", family="O\u2019Reilly")
    assert out["block_key"] == "oreilly|m"
    out = normalise_name(given="Laurens", family="Maaten", prefix="van der")
    assert out["name_norm"] == "Laurens van der Maaten"
    assert out["block_key"] == "maaten|l"
    assert out["name_flags"] == []


def test_normalise_name_flags_what_it_cannot_resolve():
    assert "missing_given" in normalise_name(family="Mausam")["name_flags"]
    flags = normalise_name(family="the Alzheimer\u2019s Disease Neuroimaging Initiative")["name_flags"]
    assert "non_person" in flags
    flags = normalise_name(given="Mark Schmidt (INRIA Paris -", family="Rocquencourt)")["name_flags"]
    assert "given:affiliation_suspect" in flags
    assert "family:parenthetical" in flags
    assert normalise_name(given="Yuan", family="(Alan)Qi")["block_key"] == "qi|y"


def test_group_names_leave_person_blocking():
    out = normalise_name(family="for the Alzheimer\u2019s Disease Neuroimaging Initiative")
    assert out["block_key"] == ""
    assert out["group_name"] == "Alzheimer\u2019s Disease Neuroimaging Initiative"
    assert out["group_key"] == normalise_name(
        family="The Alzheimer\u2019s Disease Neuroimaging Initiative")["group_key"]
    person = normalise_name(given="Ann", family="Smith")
    assert person["group_name"] == person["group_key"] == ""
