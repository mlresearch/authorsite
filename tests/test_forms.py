"""Cases for ``_compute.forms`` (stages 07_name_forms to 09_name_review)."""

from __future__ import annotations

from _compute.forms import FIX_OPTIONS, GROUP_OPTIONS, flagged_forms, form_fingerprint, form_id


def _call(rows, **kwargs):
    """Build the column arguments from ``(paper, vol, given, family, flags)`` tuples."""
    cols = {
        "papers": [r[0] for r in rows],
        "paper_ids": [r[0] for r in rows],
        "citeproc_files": [f"{r[1]}.yaml" for r in rows],
        "edits": [f"https://github.com/mlresearch/{r[1]}/edit/gh-pages/_posts/{r[0]}.md" for r in rows],
        "pdfs": [f"https://example.org/{r[1]}/{r[0]}.pdf" for r in rows],
        "givens": [r[2] for r in rows],
        "families": [r[3] for r in rows],
        "prefixes": ["" for _ in rows],
        "suffixes": ["" for _ in rows],
        "name_norms": [f"{r[2]} {r[3]}".strip() for r in rows],
        "name_flags": [r[4] for r in rows],
    }
    return flagged_forms(**cols, **kwargs)


def test_form_id_drops_empty_tails():
    assert form_id("Neil", "Lawrence") == "Neil|Lawrence"
    assert form_id("", "Consortium") == "|Consortium"
    assert form_id("Ann", "Smith", "van", "") == "Ann|Smith|van"
    assert form_id("Ann", "Smith", "", "Jr") == "Ann|Smith||Jr"


def test_groups_appearances_by_form_and_lists_papers():
    rows = [
        ("a1", "v1", "Apprimage", "Group", ["non_person"]),
        ("a2", "v1", "Apprimage", "Group", ["non_person"]),
        ("b1", "v2", "Apprimage", "Group", ["non_person"]),
        ("c1", "v2", "Ann", "SMITH", ["all_caps"]),
        ("d1", "v2", "Ann", "Smith", []),
    ]
    out = _call(rows, example_papers=2)
    assert out["n_forms"] == 2
    assert out["flag_counts"] == {"all_caps": 1, "non_person": 1}
    group = next(i for i in out["form_items"] if i["form_id"] == "Apprimage|Group")
    assert group["n_appearances"] == 3
    assert group["n_papers"] == 3
    assert group["examples"] == ["v1/a1", "v1/a2"]
    assert len(group["edit_urls"]) == 2
    assert group["pdf_urls"] == ["https://example.org/v1/a1.pdf", "https://example.org/v1/a2.pdf"]
    assert group["fix_options"] == list(GROUP_OPTIONS)
    assert group["pdf_file_1"] == "v1/a1.pdf"
    assert group["pdf_file_3"] == ""
    person = next(i for i in out["form_items"] if i["form_id"] == "Ann|SMITH")
    assert person["fix_options"] == list(FIX_OPTIONS)


def test_group_form_carries_suggested_group_name():
    out = flagged_forms(
        papers=["a1"], paper_ids=["a1"], citeproc_files=["v1.yaml"], edits=[""], pdfs=[""],
        givens=[""], families=["the ADNI Consortium"], prefixes=[""], suffixes=[""],
        name_norms=["the ADNI Consortium"], name_flags=[["non_person"]],
        group_names=["ADNI Consortium"])
    item = out["form_items"][0]
    assert item["suggested_group"] == "ADNI Consortium"
    assert item["pdf_urls"] == []
    assert "Suggested group" in item["evidence"]


def test_group_form_lists_its_papers_with_details():
    out = _call(
        [("b1", "v2", "Apprimage", "Group", ["non_person"]),
         ("a1", "v1", "Apprimage", "Group", ["non_person"]),
         ("c1", "v2", "Ann", "SMITH", ["all_caps"])],
        titles=["Second", "First", "Other"], venues=["PMLR 2", "PMLR 1", "PMLR 2"], years=[2021.0, 2020, 2021],
        group_names=["Apprimage Group", "Apprimage Group", ""])
    group = next(i for i in out["form_items"] if i["form_id"] == "Apprimage|Group")
    assert [p["paper"] for p in group["group_papers"]] == ["v1/a1", "v2/b1"]
    first = group["group_papers"][0]
    assert first["title"] == "First" and first["venue"] == "PMLR 1" and first["year"] == "2020"
    assert first["url"] == "https://proceedings.mlr.press/v1/a1.html"
    person = next(i for i in out["form_items"] if i["form_id"] == "Ann|SMITH")
    assert person["group_papers"] == []


def test_ignore_flags_and_priority_order():
    rows = [
        ("a1", "v1", "Ann", "SMITH", ["all_caps"]),
        ("b1", "v1", "Zed", "Nam", ["latex_decoded"]),
        ("c1", "v1", "Cen", "Sus", ["non_person"]),
    ]
    out = _call(rows, ignore_flags=["latex_decoded"])
    assert [i["form_id"] for i in out["form_items"]] == ["Cen|Sus", "Ann|SMITH"]
    assert _call(rows)["n_forms"] == 3


def test_suggestion_only_when_normalised_form_differs():
    out = _call([("a1", "v1", "Ann", "SMITH", ["all_caps"])])
    item = out["form_items"][0]
    assert item["published"] == "Ann SMITH"
    assert item["suggestion"] == ""
    rows = _call([("a1", "v1", "Ann", "SMITH", ["all_caps"])])
    rows_norm = flagged_forms(
        papers=["a1"], paper_ids=["a1"], citeproc_files=["v1.yaml"], edits=[""], pdfs=[""],
        givens=["Ann"], families=["SMITH"], prefixes=[""], suffixes=[""],
        name_norms=["Ann Smith"], name_flags=[["all_caps"]])
    assert rows_norm["form_items"][0]["suggestion"] == "Ann Smith"
    assert rows["n_forms"] == 1


def test_fingerprint_is_stable_and_moves_with_flags():
    assert form_fingerprint("A|B", ["x", "y"]) == form_fingerprint("A|B", ["y", "x"])
    assert form_fingerprint("A|B", ["x"]) != form_fingerprint("A|B", ["x", "y"])
