"""Cases for ``_compute.groups`` (stages 10_groups to 12_group_notes)."""

from __future__ import annotations

from _compute.groups import group_pages


def _paper(key, year="2024", title="A paper"):
    return {"paper": key, "title": title, "venue": "PMLR", "year": year, "pdf": f"https://example.org/{key}.pdf",
            "edit": "", "url": f"https://proceedings.mlr.press/{key}.html"}


def _call(forms, **kwargs):
    """Build the column arguments from ``(form_id, decision, group_name, suggested, papers)`` tuples."""
    return group_pages(
        form_ids=[f[0] for f in forms],
        decisions=[f[1] for f in forms],
        group_names=[f[2] for f in forms],
        suggested_groups=[f[3] for f in forms],
        publisheds=[f[0].strip("|") for f in forms],
        group_papers=[f[4] for f in forms],
        **kwargs,
    )


def test_spellings_confirmed_under_one_name_merge():
    forms = [
        ("|the ADNI Consortium", "group", "ADNI", "ADNI Consortium", [_paper("v1/a", "2023"), _paper("v1/b")]),
        ("|ADNI", "group", "ADNI", "", [_paper("v1/b"), _paper("v2/c", "2022")]),
    ]
    out = _call(forms)
    assert out["n_groups"] == 1 and out["n_proposed"] == 0
    group = out["group_items"][0]
    assert group["group_id"] == "adni"
    assert group["spellings"] == ["ADNI", "the ADNI Consortium"]
    assert [p["paper"] for p in group["papers"]] == ["v2/c", "v1/a", "v1/b"]
    assert group["n_papers"] == 3
    assert "## ADNI" in group["page"] and "[PDF](https://example.org/v2/c.pdf)" in group["page"]


def test_blank_name_accepts_the_suggestion():
    out = _call([("|Azure ML Team", "group", "", "Azure ML Team", [_paper("v1/a")])])
    assert out["group_items"][0]["name"] == "Azure ML Team"
    assert out["group_items"][0]["status"] == "confirmed"


def test_undecided_forms_are_proposed_only_on_request():
    forms = [("|Labelling Consortium", "", "", "Labelling Consortium", [_paper("v1/a")])]
    assert _call(forms)["group_items"] == []
    out = _call(forms, include_proposed_groups=True)
    assert out["n_groups"] == 0 and out["n_proposed"] == 1
    assert "Proposed group" in out["group_items"][0]["page"]


def test_other_decisions_are_excluded_and_confirmed_wins_over_proposed():
    forms = [
        ("|ADNI", "group", "ADNI", "ADNI", [_paper("v1/a")]),
        ("|ADNI Group", "", "", "ADNI", [_paper("v1/b")]),
        ("Ann|SMITH", "fix", "", "", []),
        ("|Some Team", "keep", "", "Some Team", [_paper("v1/c")]),
    ]
    out = _call(forms, include_proposed_groups="true")
    assert [(g["group_id"], g["status"]) for g in out["group_items"]] == [("adni", "confirmed")]
