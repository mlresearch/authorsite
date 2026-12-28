"""Cases for ``_compute.authors`` (stage 15_authors): IDs that outlive re-runs."""

from __future__ import annotations

import json

from _compute.authors import mint_id, resolve_authors
from _compute.candidates import author_candidates
from _compute.review import evidence_fingerprint


def _cluster(cid, places, band="high", forms=None, fits=()):
    return {"cluster_id": cid, "band": band, "forms": forms or [cid], "fits": list(fits),
            "papers": sorted({p for ps in places.values() for p in ps})}


def _previous(out):
    """What the stage is given of its own last run, as read back from the store."""
    return {f"previous_{k}": json.loads(json.dumps(out[k])) if out else None for k in ("authorships", "authors", "links")}


class Study:
    """Clusters given as ``{cluster_id: (band, {form: [places]}, fits)}``, resolved run after run."""

    def __init__(self):
        self.out = {}
        self.decisions = {}

    def decide(self, cid, label, stamp=None):
        cluster = next((c for c in self.clusters if c["cluster_id"] == cid), None)
        self.decisions[cid] = (label, stamp or evidence_fingerprint(cluster))

    def run(self, spec=None, on="2026-12-27", **kwargs):
        if spec is not None:
            self.spec = spec
            self.clusters = [_cluster(cid, m, band, list(m), fits) for cid, (band, m, fits) in spec.items()]
        rows = []
        for cid, (_, members, _) in self.spec.items():
            for form, places in members.items():
                for place in places:
                    rows.append((f"{place}:author:{len(rows)}", cid, form, place, form))
        cols = list(zip(*rows))
        self.out = resolve_authors(
            *cols, self.clusters, None, list(self.decisions), [d[0] for d in self.decisions.values()],
            [d[1] for d in self.decisions.values()], on_date=on, **_previous(self.out), **kwargs)
        self.authors, self.links = self.out["authors"], self.out["links"]
        at = {a[0]: k for k, a in enumerate(self.out["authorships"])}
        found = [at[s] for s in self.out["authorship_ids"]]
        self.id = {(r[2], r[3]): self.out["author_ids"][k] for r, k in zip(rows, found)}
        self.why = {(r[2], r[3]): self.out["attributions"][k] for r, k in zip(rows, found)}
        return self

    def person(self, key):
        return self.author(self.id[key])["person"]

    def author(self, aid):
        return next(a for a in self.authors if a["author_id"] == aid)

    def issues(self):
        return {(x["kind"], x["cluster_id"]) for x in self.out["issues"]}


NEIL, NIGEL, N = ("l|neil", "v1/a"), ("l|nigel", "v1/b"), ("l|n", "v2/c")


def _lawrences(n_papers=("v2/c",)):
    return {
        "l|neil": ("high", {"l|neil": ["v1/a"]}, ()),
        "l|nigel": ("high", {"l|nigel": ["v1/b"]}, ()),
        "l|n": ("ambiguous", {"l|n": list(n_papers)}, ("l|neil", "l|nigel")),
    }


def test_high_clusters_get_ids_and_undecided_ones_do_not():
    s = Study().run({**_lawrences(), "m|a b": ("medium", {"m|a b": ["v1/d"], "m|a": ["v1/e"]}, ())})
    assert s.id[NEIL] and s.id[NIGEL] and s.id[NEIL] != s.id[NIGEL]
    assert s.id[N] == "" and s.why[N] == "undecided"
    assert s.id[("m|a", "v1/e")] == "" and s.why[("m|a", "v1/e")] == "not_reviewed"
    assert s.out["n_authors"] == 2 and s.out["n_unresolved"] == 3


def test_rerun_is_identical_and_ids_do_not_show_the_name():
    s = Study().run(_lawrences())
    first, ids = s.authors, dict(s.id)
    s.run(on="2030-01-01")
    assert s.authors == first and s.id == ids
    assert "neil" not in s.id[NEIL] and len(s.id[NEIL]) == 9


def test_minting_avoids_ids_in_use():
    first = mint_id("l|neil")
    assert mint_id("l|neil") == first
    assert mint_id("l|neil", taken=[first]) != first


def test_new_volume_leaves_ids_alone_when_a_name_becomes_ambiguous():
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"], "l|n": ["v2/c"]}, ())})
    neil = s.id[NEIL]
    assert s.id[N] == neil
    s.run(_lawrences(n_papers=("v2/c", "v9/new")))
    assert s.id[NEIL] == neil
    assert s.id[N] == neil and s.why[N] == "kept"
    assert s.id[("l|n", "v9/new")] == "" and s.why[("l|n", "v9/new")] == "undecided"


def test_more_specific_name_keeps_the_id():
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"]}, ())})
    neil = s.id[NEIL]
    s.run({"l|neil d": ("high", {"l|neil d": ["v9/z"], "l|neil": ["v1/a"]}, ())})
    assert set(s.id.values()) == {neil} and s.out["n_authors"] == 1


def test_automatic_merge_of_two_ids_is_reported_not_made():
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"]}, ()), "l|neil d": ("high", {"l|neil d": ["v1/b"]}, ())})
    before = dict(s.id)
    s.run({"l|neil d": ("high", {"l|neil d": ["v1/b", "v9/z"], "l|neil": ["v1/a"]}, ())})
    assert {k: s.id[k] for k in before} == before
    assert s.why[("l|neil d", "v9/z")] == "conflict"
    assert ("conflict", "l|neil d") in s.issues()


def test_join_and_its_reversal_touch_only_that_cluster():
    s = Study().run(_lawrences())
    before = dict(s.id)
    s.decide("l|n", "join:l|neil")
    s.run(on="2030-01-01")
    assert s.person(N) == s.person(NEIL) == before[NEIL] and s.why[N] == "human"
    assert s.id[N] not in ("", s.id[NEIL]) and s.id[NEIL] == before[NEIL]
    assert s.author(s.id[N])["human"][0]["decision"] == "join:l|neil"
    assert [x["made_by"] for x in s.links] == ["reviewer:l|n:join:l|neil"]
    s.decisions["l|n"] = ("undecided", "")
    s.run()
    assert s.id == before and s.why[N] == "undecided" and s.links == []


def test_changing_join_to_separate_removes_the_link_and_nothing_else():
    s = Study().run(_lawrences())
    s.decide("l|n", "join:l|neil")
    s.run()
    joined = dict(s.id)
    s.decide("l|n", "separate")
    s.run()
    assert s.id == joined and s.links == []
    assert len({s.person(k) for k in (N, NEIL, NIGEL)}) == 3


def test_join_to_an_unresolved_cluster_waits():
    spec = _lawrences()
    spec["l|neil"] = ("medium", {"l|neil": ["v1/a"]}, ())
    s = Study().run(spec)
    s.decide("l|n", "join:l|neil")
    s.run()
    assert s.id[N] == "" and s.why[N] == "join_unresolved"
    assert ("join_unresolved", "l|n") in s.issues()


def test_stale_decision_keeps_old_papers_and_reports_new_ones():
    s = Study().run(_lawrences())
    s.decide("l|n", "join:l|neil")
    s.run()
    s.run(_lawrences(n_papers=("v2/c", "v9/new")))
    assert s.person(N) == s.person(NEIL) and s.why[N] == "kept"
    assert s.id[("l|n", "v9/new")] == "" and s.why[("l|n", "v9/new")] == "stale"
    assert ("stale", "l|n") in s.issues()
    s.decide("l|n", "join:l|neil")
    s.run()
    assert s.id[("l|n", "v9/new")] == s.id[N] and s.person(N) == s.person(NEIL)


def test_stale_decision_never_applied_before_assigns_nothing():
    s = Study().run(_lawrences())
    s.decide("l|n", "join:l|neil", stamp="old")
    s.run()
    assert s.id[N] == "" and s.why[N] == "stale"


def test_decision_whose_cluster_has_gone_is_kept_and_reported():
    s = Study().run(_lawrences())
    s.decide("l|n", "separate")
    s.run()
    own = s.id[N]
    spec = _lawrences()
    spec["l|n q"] = ("high", {"l|n q": ["v9/q"], **spec.pop("l|n")[1]}, ())
    s.run(spec)
    assert s.id[N] == own and s.why[N] == "kept"
    assert s.why[("l|n q", "v9/q")] == "stale"
    assert ("orphaned", "l|n") in s.issues()


def _two_then_one():
    """Two IDs that a later volume puts in one cluster."""
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"]}, ()), "l|neil d": ("high", {"l|neil d": ["v1/b"]}, ())})
    return s, dict(s.id), {"l|neil d": ("medium", {"l|neil d": ["v1/b"], "l|neil": ["v1/a"]}, ())}


def test_a_merge_is_a_link_that_moves_nothing_and_can_be_undone():
    s, before, spec = _two_then_one()
    s.run(spec).decide("l|neil d", "confirm")
    s.run()
    assert s.id == before and len({s.person(k) for k in before}) == 1
    assert {a["status"] for a in s.authors} == {"active"} and s.out["n_authors"] == 2 and s.out["n_people"] == 1
    s.decisions["l|neil d"] = ("undecided", "")
    s.run()
    assert s.id == before and s.links == [] and s.out["n_people"] == 2


def test_papers_added_after_a_merge_go_back_with_their_own_name():
    s, before, spec = _two_then_one()
    s.run(spec).decide("l|neil d", "confirm")
    s.run()
    spec = {"l|neil d": ("medium", {"l|neil d": ["v1/b", "v9/d"], "l|neil": ["v1/a", "v9/n"]}, ())}
    s.run(spec).decide("l|neil d", "confirm")
    s.run()
    assert s.id[("l|neil", "v9/n")] == before[NEIL] and s.id[("l|neil d", "v9/d")] == before[("l|neil d", "v1/b")]


def test_the_main_id_is_the_first_given_and_does_not_change():
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"]}, ())}, on="2026-01-01")
    first = s.id[NEIL]
    spec = {"l|neil": ("high", {"l|neil": ["v1/a"]}, ()), "l|neil d": ("high", {"l|neil d": ["v2/b", "v2/c", "v2/d"]}, ())}
    s.run(spec, on="2027-01-01")
    s.run({"l|neil d": ("medium", {"l|neil d": ["v2/b", "v2/c", "v2/d"], "l|neil": ["v1/a"]}, ())}).decide("l|neil d", "confirm")
    assert s.run(on="2027-02-01").person(("l|neil d", "v2/b")) == first


def test_split_forms_leaves_the_id_with_its_founder():
    s = Study().run({"l|neil d": ("high", {"l|neil d": ["v1/a"], "l|neil": ["v1/b"]}, ())})
    was = s.id[("l|neil d", "v1/a")]
    s.decide("l|neil d", "split_forms")
    s.run()
    assert s.id[("l|neil d", "v1/a")] == was
    assert s.id[("l|neil", "v1/b")] not in ("", was)


def test_homonym_takes_the_id_away_even_when_stale():
    s = Study().run({"w|wei": ("high", {"w|wei": ["v1/a"]}, ())})
    was = s.id[("w|wei", "v1/a")]
    s.decide("w|wei", "homonym")
    s.run()
    assert s.why[("w|wei", "v1/a")] == "homonym" and s.author(was)["status"] == "withdrawn"
    s.run({"w|wei": ("high", {"w|wei": ["v1/a", "v9/b"]}, ())})
    assert set(s.id.values()) == {""}


def test_author_missing_from_the_corpus_is_kept_as_absent():
    s = Study().run(_lawrences())
    nigel = s.id[NIGEL]
    spec = _lawrences()
    gone = spec.pop("l|nigel")
    s.run(spec)
    assert s.author(nigel)["status"] == "absent"
    s.run({**spec, "l|nigel": gone})
    assert s.id[NIGEL] == nigel


def _candidates(rows):
    """Run stage 04 on ``(volume, paper position, paper id, given, family)`` author rows."""
    fams = [r[4] for r in rows]
    papers = [f"{r[0]}.yaml:{r[1]}" for r in rows]
    return author_candidates(
        [f"{p}:author:{i}" for i, p in enumerate(papers)], papers, ["author"] * len(rows),
        [r[3] for r in rows], [f"{r[3]} {r[4]}" for r in rows], [f"{f}|{r[3][0].lower()}" for r, f in zip(rows, fams)],
        paper_ids=[r[2] for r in rows], citeproc_files=[f"{r[0]}.yaml" for r in rows])


def _resolve(c, previous=None):
    return resolve_authors(c["appearance_ids"], c["cluster_ids"], c["appearance_forms"], c["appearance_places"],
                           c["appearance_names"], c["clusters"], c["shared_titles"], on_date="2026-12-27",
                           **_previous(previous))


def _by_appearance(out, column):
    at = {a[0]: value for a, value in zip(out["authorships"], out[column])}
    return [at[s] for s in out["authorship_ids"]]


def test_paper_order_within_a_volume_does_not_matter():
    rows = [("v1", 1, "ann07a", "Ann", "alpha"), ("v1", 2, "bob07a", "Bob", "beta")]
    first = _candidates(rows)
    out = _resolve(first)
    ids = dict(zip(first["appearance_names"], _by_appearance(out, "author_ids")))
    moved = _candidates([("v1", 1, "new07a", "Cat", "gamma"), ("v1", 2, *rows[0][2:]), ("v1", 3, *rows[1][2:])])
    again = _resolve(moved, out)
    now = dict(zip(moved["appearance_names"], _by_appearance(again, "author_ids")))
    assert {k: now[k] for k in ids} == ids
    assert now["Cat gamma"] not in ids.values()


def test_one_name_twice_on_a_paper_is_left_unresolved():
    rows = [("v1", 1, "wang07a", "Wei", "wang"), ("v1", 1, "wang07a", "Wei", "wang"), ("v1", 2, "li07a", "Wei", "wang")]
    out = _resolve(_candidates(rows))
    assert _by_appearance(out, "attributions") == ["same_name_on_paper"] * 2 + ["cluster"]
    assert len(set(out["authorship_ids"])) == 3


def test_no_id_is_minted_for_a_cluster_with_nothing_to_attach():
    rows = [("v1", 1, "wang07a", "Wei", "wang"), ("v1", 1, "wang07a", "Wei", "wang")]
    assert _resolve(_candidates(rows))["authors"] == []
