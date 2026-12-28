"""Cases for ``_compute.authorships``: one permanent ID per author per paper."""

from __future__ import annotations

import json

import pytest

from _compute.authorships import identify_authorships, renamed


def _form(name):
    given, _, family = name.rpartition(" ")
    return f"{family}|{given}".lower()


def _run(papers, previous=None, titles=None, on="2026-12-28"):
    """*papers* is ``{appearance prefix: (place, [names])}``; returns IDs per paper and the table."""
    rows = [(f"{paper}:{'editor' if place.endswith('#editors') else 'author'}:{k + 1}", _form(name), place, name, paper)
            for paper, (place, names) in papers.items() for k, name in enumerate(names)]
    ids, forms, places, names, of = zip(*rows)
    out, table = identify_authorships(ids, forms, places, names, titles, json.loads(json.dumps(previous)), on)
    return {p: [i for i, q in zip(out, of) if q == p] for p in papers}, table


def _again(before, after):
    first, table = _run({"v1:1": ("v1/a", before)})
    second, table = _run({"v1:1": ("v1/a", after)}, table, on="2030-01-01")
    return first["v1:1"], second["v1:1"], {a.id: a for a in table}


def test_every_authorship_has_its_own_id_and_a_rerun_changes_nothing():
    papers = {"v1:1": ("v1/a", ["Ada Byron", "Wei Li", "Wei Li"]), "v1:2": ("v1/b", ["Ada Byron"])}
    first, table = _run(papers)
    assert len({i for ids in first.values() for i in ids}) == 4
    assert _run(papers, table, on="2030-01-01") == (first, table)


@pytest.mark.parametrize("after, same", [
    (["Bo Chen", "Ada Byron", "Tony Jebara"], [2, 0, 1]),                # reordered, and a swapped name corrected
    (["Ada Byron", "New Person", "Jebara Tony", "Bo Chen"], [0, None, 1, 2]),  # one inserted
    (["Ada Byron", "Jebara Tony", "Bob Cheng"], [0, 1, 2]),              # one renamed in place
])
def test_ids_survive_corrections(after, same):
    was, now, table = _again(["Ada Byron", "Jebara Tony", "Bo Chen"], after)
    assert [was.index(i) if i in was else None for i in now] == same
    assert all(table[i].present for i in now)


def test_a_new_name_is_not_guessed_to_be_an_old_one():
    was, now, table = _again(["Ada Byron", "Bo Chen"], ["Cy Twombly", "Di Prima"])
    assert not set(was) & set(now) and not any(table[i].present for i in was)
    was, now, _ = _again(["Ada Byron", "Bo Chen"], ["Bo Chen", "Cy Twombly"])
    assert now[0] == was[1] and now[1] not in was


def test_the_first_name_is_kept_and_a_different_one_is_noticed():
    _, now, table = _again(["Ada Byron", "Jebara Tony"], ["Ada Lovelace", "Tony Jebara"])
    assert [table[i].first_name for i in now] == ["Ada Byron", "Jebara Tony"]
    assert [renamed(table[i]) for i in now] == [True, False]


def test_an_authorship_that_goes_and_returns_has_the_same_id():
    first, table = _run({"v1:1": ("v1/a", ["Ada Byron", "Bo Chen"])})
    _, table = _run({"v1:1": ("v1/a", ["Ada Byron"])}, table)
    assert sorted(a.present for a in table) == [False, True]
    assert _run({"v1:1": ("v1/a", ["Ada Byron", "Bo Chen"])}, table)[0] == first


def test_an_editor_is_one_authorship_per_volume():
    ids, table = _run({"v1:1": ("v1/#editors", ["Ada Byron"]), "v1:2": ("v1/#editors", ["Ada Byron"])})
    assert ids["v1:1"] == ids["v1:2"] and len(table) == 1


def test_papers_that_share_a_place_are_told_apart_by_title():
    papers = {"v1:1": ("v1/a", ["Ada Byron"]), "v1:2": ("v1/a", ["Ada Byron", "Bo Chen"])}
    titles = {"v1:1": "One", "v1:2": "Two"}
    first, table = _run(papers, titles=titles)
    assert first["v1:1"][0] != first["v1:2"][0]
    swapped = {"v1:1": papers["v1:2"], "v1:2": papers["v1:1"]}
    again, _ = _run(swapped, table, {"v1:1": "Two", "v1:2": "One"})
    assert again == {"v1:1": first["v1:2"], "v1:2": first["v1:1"]}


def test_a_place_that_comes_to_be_shared_keeps_its_first_papers_ids():
    first, table = _run({"v1:1": ("v1/a", ["Ada Byron", "Bo Chen"])})
    both = {"v1:1": ("v1/a", ["Cy Twombly"]), "v1:2": ("v1/a", ["Ada Byron", "Bo Chen"])}
    second, _ = _run(both, table, {"v1:1": "New", "v1:2": "Old"})
    assert second["v1:2"] == first["v1:1"] and second["v1:1"][0] not in first["v1:1"]
