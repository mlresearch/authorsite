"""Cases for ``_compute.authors`` (stage 13_authors): IDs that outlive re-runs."""

from __future__ import annotations

import json

from _compute.authors import mint_id, resolve_authors
from _compute.candidates import author_candidates
from _compute.review import evidence_fingerprint


def _cluster(cid, places, band="high", forms=None, fits=()):
    return {"cluster_id": cid, "band": band, "forms": forms or [cid], "fits": list(fits),
            "papers": sorted({p for ps in places.values() for p in ps})}


class Study:
    """Clusters given as ``{cluster_id: (band, {form: [places]}, fits)}``, resolved run after run."""

    def __init__(self):
        self.authors = None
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
            *cols, self.clusters, list(self.decisions), [d[0] for d in self.decisions.values()],
            [d[1] for d in self.decisions.values()], self.authors, on_date=on, **kwargs)
        self.authors = json.loads(json.dumps(self.out["authors"]))  # as read back from the store
        self.id = {(r[2], r[3]): a for r, a in zip(rows, self.out["author_ids"])}
        self.why = {(r[2], r[3]): a for r, a in zip(rows, self.out["attributions"])}
        return self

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
    s.run()
    assert s.id[N] == s.id[NEIL] == before[NEIL] and s.why[N] == "human"
    assert s.author(before[NEIL])["human"][0]["decision"] == "join:l|neil"
    s.decisions["l|n"] = ("undecided", "")
    s.run()
    assert s.id == before and s.why[N] == "undecided"


def test_changing_join_to_separate_mints_a_new_id():
    s = Study().run(_lawrences())
    s.decide("l|n", "join:l|neil")
    s.run()
    s.decide("l|n", "separate")
    s.run()
    assert s.id[N] and s.id[N] not in (s.id[NEIL], s.id[NIGEL])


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
    assert s.id[N] == s.id[NEIL] and s.why[N] == "kept"
    assert s.id[("l|n", "v9/new")] == "" and s.why[("l|n", "v9/new")] == "stale"
    assert ("stale", "l|n") in s.issues()
    s.decide("l|n", "join:l|neil")
    s.run()
    assert s.id[("l|n", "v9/new")] == s.id[NEIL]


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


def test_confirming_two_ids_merges_them_with_a_successor_and_can_be_undone():
    s = Study().run({"l|neil": ("high", {"l|neil": ["v1/a"]}, ()), "l|neil d": ("high", {"l|neil d": ["v1/b"]}, ())})
    before = dict(s.id)
    s.run({"l|neil d": ("medium", {"l|neil d": ["v1/b"], "l|neil": ["v1/a"]}, ())})
    s.decide("l|neil d", "confirm")
    s.run()
    survivor, retired = before[("l|neil d", "v1/b")], before[NEIL]
    assert set(s.id.values()) == {survivor}
    assert (s.author(retired)["status"], s.author(retired)["successor"]) == ("merged", survivor)
    s.decisions.clear()
    s.decisions["l|neil d"] = ("undecided", "")
    s.run()
    assert s.id == before and s.author(retired)["status"] == "active"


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
                           c["appearance_names"], c["clusters"], previous_authors=previous, on_date="2026-12-27")


def test_paper_order_within_a_volume_does_not_matter():
    rows = [("v1", 1, "ann07a", "Ann", "alpha"), ("v1", 2, "bob07a", "Bob", "beta")]
    first = _candidates(rows)
    out = _resolve(first)
    ids = dict(zip(first["appearance_names"], out["author_ids"]))
    moved = _candidates([("v1", 1, "new07a", "Cat", "gamma"), ("v1", 2, *rows[0][2:]), ("v1", 3, *rows[1][2:])])
    again = _resolve(moved, out["authors"])
    now = dict(zip(moved["appearance_names"], again["author_ids"]))
    assert {k: now[k] for k in ids} == ids
    assert now["Cat gamma"] not in ids.values()


def test_one_name_twice_on_a_paper_is_left_unresolved():
    rows = [("v1", 1, "wang07a", "Wei", "wang"), ("v1", 1, "wang07a", "Wei", "wang"), ("v1", 2, "li07a", "Wei", "wang")]
    out = _resolve(_candidates(rows))
    assert out["attributions"][:2] == ["same_name_on_paper"] * 2
    assert out["attributions"][2] == "auto"


def test_no_id_is_minted_for_a_cluster_with_nothing_to_attach():
    rows = [("v1", 1, "wang07a", "Wei", "wang"), ("v1", 1, "wang07a", "Wei", "wang")]
    assert _resolve(_candidates(rows))["authors"] == []
