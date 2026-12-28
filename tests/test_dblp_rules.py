"""Cases for ``_compute.dblp_rules`` through ``resolve_authors`` (stage 15_authors, CIP-0002)."""

from __future__ import annotations

import json

import pytest

from _compute.authors import mint_id, resolve_authors
from _compute.review import evidence_fingerprint


class Study:
    """Clusters ``{id: (band, [(form, place, person), ...])}``, resolved run after run.

    *person* is the DBLP person who signed, ``"?x"`` for one on an ambiguous
    page, or ``""`` where DBLP does not have the paper.
    """

    def __init__(self):
        self.authors, self.decisions, self.names, self.orcids, self.paper_orcids = None, {}, {}, {}, {}

    def run(self, spec=None, on="2026-12-28", **kwargs):
        if spec is not None:
            self.spec = spec
        rows, clusters = [], []
        for cid, (band, members, *fits) in self.spec.items():
            clusters.append({"cluster_id": cid, "band": band, "forms": sorted({m[0] for m in members}),
                             "fits": list(fits), "papers": sorted({m[1] for m in members})})
            for form, place, person in members:
                role = "editor" if place.endswith("/#editors") else "author"
                rows.append((f"{place}:{role}:{len(rows)}", cid, form, place, form, person))
        self.clusters = {c["cluster_id"]: c for c in clusters}
        *cols, people = list(zip(*rows))
        pids = [p.lstrip("?") for p in people]
        self.out = resolve_authors(
            *cols, clusters, list(self.decisions), [d[0] for d in self.decisions.values()],
            [d[1] for d in self.decisions.values()], self.authors, on_date=on,
            matched_appearances=cols[0], matched_pids=pids,
            matched_people=[[p.lstrip("?"), self.names.get(p, p), self.orcids.get(p, []), p[0] == "?"]
                            for p in sorted({p for p in people if p})],
            paper_orcids=[[r[0], self.paper_orcids[r[3]]] for r in rows if r[3] in self.paper_orcids],
            matched_release="r1", **kwargs)
        self.authors = json.loads(json.dumps(self.out["authors"]))
        self.id = {(r[2], r[3]): a for r, a in zip(rows, self.out["author_ids"])}
        self.why = {(r[2], r[3]): a for r, a in zip(rows, self.out["attributions"])}
        return self

    def decide(self, cid, label):
        self.decisions[cid] = (label, evidence_fingerprint(self.clusters[cid]))
        return self

    def ids(self, form, *places):
        return [self.id[(form, p)] for p in places]

    def whys(self, form, *places):
        return [self.why[(form, p)] for p in places]

    def issues(self):
        return {(x["kind"], x["cluster_id"]) for x in self.out["issues"]}

    def author(self, aid):
        return next(a for a in self.authors if a["author_id"] == aid)


def _solo(form, *papers, band="medium"):
    """One cluster of one form; *papers* are ``(place, person)``."""
    return {form: (band, [(form, place, person) for place, person in papers])}


# 1. One person in a cluster

@pytest.mark.parametrize("band", ["high", "medium", "ambiguous"])
def test_one_person_is_accepted_whatever_the_band(band):
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P"), band=band))
    assert s.ids("w|wei", "v1/a", "v1/b") == [mint_id("w|wei")] * 2
    assert s.whys("w|wei", "v1/a", "v1/b") == ["dblp"] * 2


def _four_of_five(new="v9/new"):
    return _solo("w|wei", ("v1/a", "P"), ("v1/b", "P"), ("v1/c", "P"), ("v1/d", "P"), (new, ""))


def test_an_unmatched_paper_joins_when_dblp_has_most_of_the_cluster():
    s = Study().run(_four_of_five())
    assert s.id[("w|wei", "v9/new")] == mint_id("w|wei") and s.why[("w|wei", "v9/new")] == "coverage"


def test_below_the_threshold_it_waits():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P"), ("v1/c", "P"), ("v9/new", "")))
    assert s.id[("w|wei", "v9/new")] == "" and s.why[("w|wei", "v9/new")] == "dblp_unmatched"
    assert s.run(min_dblp_coverage=0.7).why[("w|wei", "v9/new")] == "coverage"


def test_coverage_is_not_enough_when_dblp_numbers_the_name():
    s = Study()
    s.names["P"] = "Wei W 0001"
    assert s.run(_four_of_five()).why[("w|wei", "v9/new")] == "dblp_unmatched"


def test_a_shared_coauthor_is_enough_even_for_a_numbered_name():
    s = Study()
    s.names["P"] = "Wei W 0001"
    s.run({**_solo("w|wei", ("v1/a", "P"), ("v9/new", ""), ("v9/other", "")),
           **_solo("k|kim", ("v1/a", "K"), ("v9/new", ""), band="high")})
    assert s.whys("w|wei", "v9/new", "v9/other") == ["coauthor", "dblp_unmatched"]
    assert s.id[("w|wei", "v9/new")] == s.id[("w|wei", "v1/a")]


def test_editing_a_volume_does_not_count_against_coverage():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/#editors", "")))
    assert s.why[("w|wei", "v1/#editors")] == "coverage"


# 2. Several people

def test_several_people_are_split_by_paper():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "Q"), ("v1/c", "Q"), ("v9/new", ""), band="high"))
    a, b, c, new = s.ids("w|wei", "v1/a", "v1/b", "v1/c", "v9/new")
    assert a and b and a != b and b == c
    assert new == "" and s.why[("w|wei", "v9/new")] == "dblp_split"


# 3. One person in several clusters

def test_compatible_names_are_joined_and_incompatible_ones_reported():
    spec = {**_solo("l|neil d", ("v1/a", "P"), ("v1/b", "P")), **_solo("l|n", ("v2/c", "P"), band="ambiguous"),
            **_solo("m|neil", ("v3/d", "P"), band="high")}
    s = Study().run(spec)
    assert s.id[("l|n", "v2/c")] == s.id[("l|neil d", "v1/a")] == mint_id("l|neil d")
    assert s.id[("m|neil", "v3/d")] not in ("", s.id[("l|n", "v2/c")])
    assert s.issues() == {("dblp_two_names", "l|neil d")}


# 4 and 5. No data, or DBLP is unsure

def test_no_data_leaves_the_clustering_to_decide():
    s = Study().run({**_solo("a|ann", ("v1/a", ""), band="high"), **_solo("b|bob", ("v1/b", ""))})
    assert s.why == {("a|ann", "v1/a"): "auto", ("b|bob", "v1/b"): "not_reviewed"}


def test_an_ambiguous_page_settles_nothing():
    s = Study().run({**_solo("a|ann", ("v1/a", "?X"), band="high"),
                     **_solo("b|bob", ("v1/b", "?X"), ("v1/c", "?X"), band="high"),
                     **_solo("c|cat", ("v1/d", "?X")),
                     **_solo("d|dan", ("v1/e", "P"), ("v1/f", "?X"), ("v1/g", ""), band="high")})
    assert s.why[("a|ann", "v1/a")] == "auto"  # high, one paper
    assert s.whys("b|bob", "v1/b", "v1/c") + s.whys("c|cat", "v1/d") == ["dblp_unsure"] * 3
    assert s.whys("d|dan", "v1/e", "v1/f", "v1/g") == ["dblp", "dblp_unsure", "dblp_unsure"]


# A reviewer comes before DBLP

def test_a_confirmed_cluster_stands_against_dblp_and_is_reported():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "Q")))
    s.decide("w|wei", "confirm").run()
    assert len(set(s.id.values())) == 1 and set(s.why.values()) == {"human"}
    assert ("dblp_disagrees", "w|wei") in s.issues()


def test_other_decisions_dblp_disagrees_with_are_reported():
    spec = {**_solo("l|neil", ("v1/a", "P"), band="high"), **_solo("l|nigel", ("v1/b", "Q"), band="high"),
            "l|n": ("ambiguous", [("l|n", "v2/c", "P")], "l|neil", "l|nigel"),
            "m|a b": ("medium", [("m|a b", "v1/d", "R"), ("m|a", "v1/e", "R")])}
    s = Study().run(spec)
    s.decide("m|a b", "split_forms").decide("l|n", "separate").run()
    assert s.id[("l|n", "v2/c")] != s.id[("l|neil", "v1/a")]
    assert s.id[("m|a b", "v1/d")] != s.id[("m|a", "v1/e")]
    assert {("dblp_disagrees", "l|n"), ("dblp_disagrees", "m|a b")} <= s.issues()
    s.decide("l|n", "join:l|nigel").run()
    assert s.id[("l|n", "v2/c")] == s.id[("l|nigel", "v1/b")] and ("dblp_disagrees", "l|n") in s.issues()
    s.decide("l|n", "join:l|neil").run()
    assert s.id[("l|n", "v2/c")] == s.id[("l|neil", "v1/a")] and ("dblp_disagrees", "l|n") not in s.issues()


@pytest.mark.parametrize("label, why", [("homonym", "homonym"), ("defer", "deferred")])
def test_dblp_does_not_settle_what_a_reviewer_set_aside(label, why):
    s = Study().run(_solo("w|wei", ("v1/a", ""), ("v1/b", "")))
    s.decide("w|wei", label).run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P")))
    assert set(s.why.values()) == {why} and set(s.id.values()) == {""}


def test_an_undecided_cluster_joins_the_id_a_reviewer_confirmed():
    spec = {**_solo("l|neil d", ("v1/a", "P")), **_solo("l|n", ("v2/c", "P"), band="ambiguous")}
    s = Study()
    s.run({"l|neil d": spec["l|neil d"]}).decide("l|neil d", "confirm")
    s.run(spec)
    assert s.id[("l|n", "v2/c")] == s.id[("l|neil d", "v1/a")] and s.issues() == set()


# IDs do not move

def test_a_rerun_is_identical():
    s = Study().run({**_four_of_five(), **_solo("k|kim", ("v1/a", "K"), ("v1/b", "J"), ("v1/z", "?X"))})
    first, ids, why = s.authors, s.id, s.why
    s.run(on="2030-01-01")
    assert (s.authors, s.id, s.why) == (first, ids, why)


def test_a_paper_dblp_moves_keeps_its_id_and_is_reported():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P"), ("v1/c", "Q")))
    before = dict(s.id)
    s.run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "Q"), ("v1/c", "Q"), ("v9/new", "Q")))
    assert {k: s.id[k] for k in before} == before and s.why[("w|wei", "v1/b")] == "kept"
    assert s.id[("w|wei", "v9/new")] == before[("w|wei", "v1/c")]
    assert ("dblp_moved", "w|wei") in s.issues()


def test_an_id_follows_a_person_dblp_renames():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P")))
    was = s.id[("w|wei", "v1/a")]
    s.run(_solo("w|wei", ("v1/a", "P-1"), ("v1/b", "P-1"), ("v9/new", "P-1")))
    assert set(s.id.values()) == {was} and s.issues() == set()


def test_a_person_dblp_later_divides_keeps_the_id_with_most_papers():
    s = Study().run(_solo("w|wei", ("v1/a", "P"), ("v1/b", "P"), ("v1/c", "P")))
    was = s.id[("w|wei", "v1/a")]
    s.run(_solo("w|wei", ("v1/a", "P-1"), ("v1/b", "P-1"), ("v1/c", "P-2"), ("v9/x", "P-1"), ("v9/y", "P-2")))
    assert s.ids("w|wei", "v1/a", "v1/b", "v1/c", "v9/x") == [was] * 4
    assert s.id[("w|wei", "v9/y")] not in ("", was) and ("dblp_moved", "w|wei") in s.issues()


def test_dblp_catching_up_with_a_clustered_author_keeps_the_id():
    s = Study().run(_solo("a|ann", ("v1/a", ""), ("v1/b", ""), band="high"))
    was = s.id[("a|ann", "v1/a")]
    s.run(_solo("a|ann", ("v1/a", "P"), ("v1/b", ""), ("v9/new", "P"), band="high"))
    assert set(s.id.values()) == {was} and s.why[("a|ann", "v1/b")] == "kept"
    assert s.why[("a|ann", "v1/a")] == "dblp"


def test_dblp_does_not_merge_two_ids_already_given():
    s = Study().run({**_solo("l|neil", ("v1/a", ""), band="high"), **_solo("l|neil d", ("v1/b", ""), band="high")})
    before = dict(s.id)
    s.run({**_solo("l|neil", ("v1/a", "P"), ("v9/new", "P"), band="high"), **_solo("l|neil d", ("v1/b", "P"), band="high")})
    assert {k: s.id[k] for k in before} == before
    assert s.id[("l|neil", "v9/new")] == "" and s.why[("l|neil", "v9/new")] == "conflict"
    assert "conflict" in {k for k, _ in s.issues()}


def test_a_new_person_does_not_take_an_id_held_by_an_unmatched_paper():
    s = Study().run(_solo("a|ann", ("v1/a", ""), band="high"))
    was = s.id[("a|ann", "v1/a")]
    s.run(_solo("a|ann", ("v1/a", ""), ("v9/new", "P"), band="high"))
    assert s.id[("a|ann", "v1/a")] == was and s.id[("a|ann", "v9/new")] not in ("", was)


# External identifiers

def test_external_ids_keep_every_orcid_and_say_when_they_conflict():
    s = Study()
    s.orcids, s.paper_orcids = {"P": ["0-1"], "Q": ["0-2"]}, {"v1/a": "0-1", "v1/b": "0-3"}
    s.run({**_solo("a|ann", ("v1/a", "P")), **_solo("b|bob", ("v1/b", "Q")), **_solo("c|cat", ("v1/c", ""), band="high")})

    def found(form, place):
        return [(e["scheme"], e["value"], e["status"]) for e in s.author(s.id[(form, place)])["external_ids"]]

    assert found("a|ann", "v1/a") == [("dblp", "P", "single_source"), ("orcid", "0-1", "single_source")]
    assert found("b|bob", "v1/b") == [("dblp", "Q", "single_source"), ("orcid", "0-2", "conflict"), ("orcid", "0-3", "conflict")]
    assert found("c|cat", "v1/c") == []


def test_matches_for_other_appearances_are_refused():
    with pytest.raises(ValueError, match="14_dblp_match"):
        resolve_authors(["v1/a:author:0"], ["a|ann"], ["a|ann"], ["v1/a"], ["Ann"], [],
                        matched_appearances=["v1/b:author:0"], matched_pids=["P"])
