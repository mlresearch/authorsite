"""Cases for ``_compute.people``: people under two names, the decisions, and what they do."""

from __future__ import annotations

import pytest
from test_dblp_rules import Study, _solo

from _compute.people import (DEFER, DIFFERENT, SAME, _options, partition, record_same_person, resolve_people,
                             two_names_queue)


def _queue(study):
    """The queue for a resolved study, with DBLP's people as the study named them."""
    out, pids = study.out, {}
    rows = [(place, form, pid) for _, (_, apps) in study.spec.items() for form, place, pid in apps]
    at = {(a[1], a[3]): a[0] for a in out["authorships"]}
    for place, form, pid in rows:
        pids[at[(place, form)]] = pid
    people = [[p, study.names.get(p, f"Name {p}"), [], False] for p in sorted(set(pids.values()) - {""})]
    clusters = [{"papers": [r[0] for r in rows], "paper_titles": [f"Title {r[0]}" for r in rows],
                 "paper_edits": ["" for _ in rows], "paper_pdfs": [f"https://x.org/{r[0]}.pdf" for r in rows]}]
    return two_names_queue(out["authorships"], out["authors"], out["author_ids"], list(pids), list(pids.values()),
                           people, clusters)


def _people(study, decisions=()):
    """*decisions* is ``[(pid, decided_people)]``."""
    out = study.out
    return resolve_people(out["authorships"], out["authors"], out["author_ids"], out["links"],
                          [d[0] for d in decisions], [SAME] * len(decisions), [SAME] * len(decisions),
                          [d[1] for d in decisions], ["2026-12-28"] * len(decisions))


def _two(names=("tarlow|daniel", "tarlow|danny"), shared=True, numbered=False):
    s = Study()
    s.names["P"] = "Some Name 0001" if numbered else "Some Name"
    a, b = names
    return s.run({**_solo(a, ("v1/a", "P"), ("v1/b", "P")), **_solo(b, ("v2/c", "P")),
                  **_solo("k|kim", ("v1/a", "K"), ("v2/c" if shared else "v3/d", "K"))})


@pytest.mark.parametrize("shared, numbered, label", [
    (True, False, "1 very likely"), (True, True, "2 likely"), (False, False, "3 probable"), (False, True, "4 check")])
def test_a_person_with_two_names_is_queued_with_how_likely_it_is(shared, numbered, label):
    q = _queue(_two(shared=shared, numbered=numbered))
    assert q["n_two_names"] == 1 and q["likelihood_counts"] == {label: 1}
    item = q["two_names"][0]
    assert item["dblp_pid"] == "P" and len(item["compared_ids"]) == 2 and item["likelihood"] == label
    assert "https://dblp.org/pid/P.html" in item["evidence"] and "Title v2/c" in item["evidence"]
    assert item["decision_options"] == ["undecided", SAME, DIFFERENT, DEFER]


def test_linked_names_are_not_queued():
    assert _queue(_two(names=("jebara|tony", "tony|jebara")))["n_two_names"] == 0


def test_the_likeliest_come_first_and_two_names_on_one_paper_last():
    s = Study()
    s.names["N"] = "Some Name 0002"
    s.run({**_solo("b|bo", ("v1/a", "P")), **_solo("c|cy", ("v1/a", "P")),
           **_solo("d|di", ("v2/a", "N")), **_solo("e|ed", ("v3/a", "N")),
           **_solo("f|flo", ("v4/a", "Q")), **_solo("g|gil", ("v5/a", "Q")),
           **_solo("k|kim", ("v4/a", "K"), ("v5/a", "K"))})
    assert [(i["dblp_pid"], i["likelihood"][0]) for i in _queue(s)["two_names"]] == [("Q", "1"), ("N", "4"), ("P", "5")]


def test_three_names_can_be_partly_joined():
    assert _options(3) == ["undecided", SAME, "A and B only", "A and C only", "B and C only", DIFFERENT, DEFER]
    assert partition(SAME, ["x", "y", "z"]) == "x+y+z"
    assert partition("A and C only", ["x", "y", "z"]) == "x+z | y"
    assert partition(DIFFERENT, ["x", "y"]) == "x | y"
    assert partition(DEFER, ["x", "y"]) == partition("A and C only", ["x", "y"]) == ""


def _record(choice, ids=("a1", "a2"), fingerprint="f1", stored=None, **kwargs):
    stored = {k: v for k, v in (stored or {}).items() if k.startswith("decided_")}
    return record_same_person(choice, list(ids), fingerprint, on_date=kwargs.pop("on", "2026-12-28"), **stored, **kwargs)


def test_a_decision_keeps_its_ids_when_the_row_changes():
    first = _record(SAME)
    assert (first["decided_people"], first["review_status"]) == ("a1+a2", "current")
    assert _record(SAME, stored=first, on="2030-01-01") == first
    later = _record(SAME, ("a1", "a2", "a3"), "f2", first)
    assert (later["decided_people"], later["review_status"], later["decided_on"]) == ("a1+a2", "stale", "2026-12-28")
    again = _record(SAME, ("a1", "a2", "a3"), "f2", later, reconfirm=True)
    assert (again["decided_people"], again["review_status"]) == ("a1+a2+a3", "current")


def test_choosing_again_replaces_the_decision_and_undecided_clears_it():
    first = _record(SAME)
    assert _record(DIFFERENT, stored=first)["decided_people"] == "a1 | a2"
    assert _record("undecided", stored=first)["decided_people"] == ""


def test_a_decision_links_two_ids_and_clearing_it_undoes_that():
    s = _two()
    before = _people(s)
    ids = _queue(s)["two_names"][0]["compared_ids"]
    joined = _people(s, [("P", "+".join(ids))])
    assert joined["n_persons"] == before["n_persons"] - 1 and joined["n_linked_by_reviewer"] == 1
    one = next(p for p in joined["people"] if len(p["author_ids"]) == 2)
    assert one["n_papers"] == 3 and one["person"] == s.id[("tarlow|daniel", "v1/a")]
    assert joined["person_links"][-1]["made_by"] == "reviewer:dblp:P"
    assert _people(s, [("P", "")]) == before


def test_people_match_the_resolver_when_nothing_is_decided():
    s = _two(names=("jebara|tony", "tony|jebara"))
    out = _people(s)
    assert out["n_persons"] == s.out["n_people"]
    assert {p["person"] for p in out["people"]} == {a["person"] for a in s.authors}


def test_different_people_takes_out_an_automatic_link():
    s = _two(names=("jebara|tony", "tony|jebara"))
    a, b = s.links[0]["a"], s.links[0]["b"]
    out = _people(s, [("P", f"{a} | {b}")])
    assert out["person_links"] == [] and out["n_persons"] == s.out["n_people"] + 1 and out["person_issues"] == []


def test_a_choice_that_was_not_recorded_is_reported_and_not_applied():
    out = _two().out
    args = (out["authorships"], out["authors"], out["author_ids"], out["links"], ["P"])
    for choice, recorded in [(SAME, None), (DIFFERENT, SAME), ("undecided", SAME)]:
        got = resolve_people(*args, [choice], [recorded], ["a1+a2" if recorded else None], [None])
        assert [i["kind"] for i in got["person_issues"]] == ["not_recorded"] and got["n_linked_by_reviewer"] == 0
    assert resolve_people(*args, [None], [""], [None], [None])["person_issues"] == []


def test_a_decision_that_cannot_be_followed_is_reported():
    s = _two()
    assert [i["kind"] for i in _people(s, [("P", "a1+gone")])["person_issues"]] == ["unknown_id"]
    a, b = _queue(s)["two_names"][0]["compared_ids"]
    c = s.id[("k|kim", "v1/a")]
    out = _people(s, [("P", f"{a} | {b}"), ("Q", f"{a}+{b}+{c}")])
    assert [i["kind"] for i in out["person_issues"]] == ["still_linked"]
