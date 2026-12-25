"""Cases for ``_compute.review`` (stages 05_clusters and 06_review)."""

from __future__ import annotations

from _compute.review import evidence_fingerprint, in_sample, record_decision, review_queue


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
