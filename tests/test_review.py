"""Cases for ``_compute.review`` (stages 13_clusters and 14_review)."""

from __future__ import annotations

from _compute.review import evidence_fingerprint, in_sample, matches_by_cluster, record_decision, review_queue


def _cluster(cid, band, **extra):
    record = {"cluster_id": cid, "block_key": cid.split(" ")[0], "name": cid, "variants": [cid],
              "forms": [cid], "fits": [], "band": band, "reasons": [], "n_forms": 1,
              "n_papers": 1, "n_appearances": 1, "n_volumes_edited": 0,
              "papers": ["v1/a07a"], "coauthors": []}
    record.update(extra)
    return record


def test_queue_takes_ambiguous_and_offers_joins():
    clusters = [
        _cluster("lawrence|n", "ambiguous", fits=["lawrence|neil", "lawrence|nigel"]),
        _cluster("lawrence|neil", "high"),
    ]
    out = review_queue(clusters, review_bands=["ambiguous"], medium_fraction=0.0, sample_seed=1)
    assert out["n_review"] == 1
    item = out["review_items"][0]
    assert item["cluster_id"] == "lawrence|n"
    assert item["decision_options"] == [
        "undecided", "join:lawrence|neil", "join:lawrence|nigel", "separate", "defer"]
    assert item["fingerprint"] == evidence_fingerprint(clusters[0])


def test_medium_sample_is_seeded_and_stable():
    medium = [_cluster(f"smith|{i}", "medium", n_forms=2) for i in range(400)]
    first = review_queue(medium, review_bands=["ambiguous"], medium_fraction=0.1, sample_seed=7)
    again = review_queue(list(reversed(medium)) + [_cluster("x|y", "medium")],
                         review_bands=["ambiguous"], medium_fraction=0.1, sample_seed=7)
    picked = {i["cluster_id"] for i in first["review_items"]}
    assert 10 < len(picked) < 80
    assert picked <= {i["cluster_id"] for i in again["review_items"]}
    assert all(in_sample(cid, 0.1, 7) for cid in picked)
    assert "split_forms" in first["review_items"][0]["decision_options"]


def test_fingerprint_moves_with_new_papers():
    before = _cluster("li|wei", "medium")
    after = _cluster("li|wei", "medium", papers=["v1/a07a", "v9/b26c"])
    assert evidence_fingerprint(before) != evidence_fingerprint(after)
    assert evidence_fingerprint(before) == evidence_fingerprint(dict(before, coauthors=["Ann"]))


def test_record_decision_lifecycle():
    assert record_decision(None, "f1")["review_status"] == "undecided"
    assert record_decision("undecided", "f1", "f0", "2026-01-01")["decided_fingerprint"] == ""

    first = record_decision("separate", "f1", None, None, False, on_date="2026-12-25")
    assert first == {"decided_fingerprint": "f1", "decided_on": "2026-12-25", "basis": "human",
                     "review_status": "current", "reconfirm": False}

    stale = record_decision("separate", "f2", "f1", "2026-12-25", False, on_date="2027-03-01")
    assert stale["review_status"] == "stale"
    assert stale["decided_fingerprint"] == "f1"

    renewed = record_decision("separate", "f2", "f1", "2026-12-25", True, on_date="2027-03-01")
    assert renewed["review_status"] == "current"
    assert renewed["decided_on"] == "2027-03-01"
    assert renewed["reconfirm"] is False


def _dblp(rows, unclear=()):
    """*rows* is ``[(cluster, place, person)]``."""
    people = [[p, f"Name {p}", ["0000-0001"], p in unclear] for p in sorted({r[2] for r in rows} - {""})]
    return {"cluster_ids": [r[0] for r in rows], "appearance_places": [r[1] for r in rows],
            "matched_pids": [r[2] for r in rows], "matched_people": people}


def test_clusters_dblp_settles_leave_the_queue_unless_listed():
    clusters = [_cluster(c, "medium") for c in ("a|sure", "b|shared", "c|none", "d|listed")]
    dblp = _dblp([("a|sure", "v1/x", "P"), ("b|shared", "v1/y", "Q"), ("c|none", "v1/z", ""), ("d|listed", "v1/w", "R")],
                 unclear=["Q"])
    out = review_queue(clusters, ["medium"], always_review=["d|listed"], **dblp)
    assert [(i["cluster_id"], i["selected_by"], i["dblp_says"]) for i in out["review_items"]] == [
        ("b|shared", "band", "shared page"), ("c|none", "band", "nothing"), ("d|listed", "listed", "one person")]
    assert out["n_settled_by_dblp"] == 1


def test_evidence_shows_dblp_for_each_paper_and_for_the_clusters_it_could_join():
    clusters = [_cluster("l|n", "ambiguous", fits=["l|neil"], papers=["v1/x"], paper_titles=["A Title"]),
                _cluster("l|neil", "high")]
    dblp = _dblp([("l|n", "v1/x", "Q"), ("l|neil", "v2/y", "P")], unclear=["Q"])
    text = review_queue(clusters, ["ambiguous"], **dblp)["review_items"][0]["evidence"]
    assert "[A Title](https://proceedings.mlr.press/v1/x.html)" in text
    assert "DBLP: [Name Q](https://dblp.org/pid/Q.html) (a page several people share)" in text
    assert "`l|neil` · DBLP: [Name P](https://dblp.org/pid/P.html) · ORCID [0000-0001]" in text


def test_the_fingerprint_moves_with_dblps_people_not_with_each_match():
    c = _cluster("a|b", "medium", papers=["v1/x", "v1/y"])
    def stamp(rows, unclear=()):
        d = _dblp(rows, unclear)
        return evidence_fingerprint(c, sorted(matches_by_cluster(*d.values())["a|b"].people))
    one = stamp([("a|b", "v1/x", "P")])
    assert one != evidence_fingerprint(c)
    assert one == stamp([("a|b", "v1/x", "P"), ("a|b", "v1/y", "P")])
    assert one != stamp([("a|b", "v1/x", "P"), ("a|b", "v1/y", "R")])
    assert stamp([("a|b", "v1/x", "P")], unclear=["P"]) == evidence_fingerprint(c)
