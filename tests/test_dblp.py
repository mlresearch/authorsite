"""Cases for ``_compute.dblp`` (stages 05_dblp_fetch and 06_dblp_match); no network."""

from __future__ import annotations

import gzip
import json
import urllib.error

import pytest

import _compute.dblp as dblp
from _compute.dblp import build_snapshot, fetch_dblp, match_dblp, proceedings_place

REC, PID, ORCID = "https://dblp.org/rec/", "https://dblp.org/pid/", "https://orcid.org/"


def _row(paper, position, name, pid, orcid="", paper_orcid=""):
    return {
        "p": f"{REC}conf/{paper}", "url": f"https://proceedings.mlr.press/{paper}.html",
        "position": str(position), "name": name, "person": PID + pid,
        "orcid": orcid and ORCID + orcid, "paper_orcid": paper_orcid and ORCID + paper_orcid,
    }


ROWS = [_row("v1/a07a", 1, "Ada Lovelace", "1/1", "0000-1"),
        _row("v1/a07a", 1, "Ada Lovelace", "1/1", "0000-2"),
        _row("v1/a07a", 2, "Wei Wang 0001", "2/2-1")]


@pytest.fixture
def endpoint(monkeypatch):
    """A stand-in for the SPARQL service whose answers a test can change."""
    answers = {
        dblp.QUERY_RELEASE: [{"modified": "2026-12-26"}],
        dblp.QUERY_SIGNATURES: ROWS,
        dblp.QUERY_AMBIGUOUS: [{"person": PID + "9/9"}],
        dblp.QUERY_COUNT: [{"n": str(len(ROWS))}],
    }

    def fake(url, query):
        answer = answers[query]
        if callable(answer):
            answer = answer()
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(dblp, "_sparql", fake)
    return answers


def test_proceedings_place():
    assert proceedings_place("http://proceedings.mlr.press/v80/lu18c.html") == "v80/lu18c"
    assert proceedings_place("https://proceedings.mlr.press/v97/x19a/x19a.pdf") == "v97/x19a"
    assert proceedings_place("http://proceedings.mlr.press/v12/guyon11.htm") == "v12/guyon11"
    assert proceedings_place("https://proceedings.mlr.press/r3/b01a.html") == "r3/b01a"
    assert proceedings_place("https://example.org/v80/lu18c.html") == ""
    assert proceedings_place(None) == ""


def test_snapshot_joins_repeated_rows_and_keeps_every_orcid():
    snapshot = build_snapshot(ROWS, [])
    assert len(snapshot["dblp_signatures"]) == 2
    assert snapshot["dblp_person_orcids"] == {"1/1": ["0000-1", "0000-2"]}


def test_fetch_writes_a_snapshot_with_its_provenance(endpoint, tmp_path):
    out = fetch_dblp("https://x.org", str(tmp_path))
    assert (out["status"], out["release"], out["n_papers"], out["n_signatures"]) == ("ok", "2026-12-26", 1, 2)
    assert (out["n_people"], out["n_people_with_orcid"], out["n_ambiguous"]) == (2, 1, 1)
    row = json.loads(gzip.decompress((tmp_path / out["local_file"]).read_bytes()))[0]
    assert row["dblp_sha256"] == out["sha256"] and row["dblp_release"] == "2026-12-26"


def test_checksum_follows_the_data_not_its_order(endpoint, tmp_path):
    first = fetch_dblp("https://x.org", str(tmp_path))["sha256"]
    endpoint[dblp.QUERY_SIGNATURES] = ROWS[::-1]
    assert fetch_dblp("https://x.org", str(tmp_path))["sha256"] == first
    endpoint[dblp.QUERY_SIGNATURES] = ROWS[:2] + [_row("v1/a07a", 2, "Wei Wang 0002", "2/2-2")]
    assert fetch_dblp("https://x.org", str(tmp_path))["sha256"] != first


@pytest.mark.parametrize("query, answer, status", [
    (dblp.QUERY_COUNT, [{"n": "4"}], "incomplete"),
    (dblp.QUERY_AMBIGUOUS, [], "empty"),
    (dblp.QUERY_SIGNATURES, ValueError("bad table"), "parse_error"),
    (dblp.QUERY_SIGNATURES, urllib.error.URLError("down"), "network_error"),
    (dblp.QUERY_SIGNATURES, urllib.error.HTTPError("u", 429, "", None, None), "http_error"),
])
def test_a_bad_fetch_is_a_status_and_keeps_the_last_snapshot(endpoint, tmp_path, query, answer, status):
    good = fetch_dblp("https://x.org", str(tmp_path))
    before = (tmp_path / good["local_file"]).read_bytes()
    endpoint[query] = answer
    out = fetch_dblp("https://x.org", str(tmp_path))
    assert out["status"] == status and out["local_file"] == "" and out["sha256"] == ""
    assert (tmp_path / good["local_file"]).read_bytes() == before


def test_a_release_change_during_the_fetch_is_refused(endpoint, tmp_path):
    releases = iter(["2026-12-26", "2026-12-27"])
    endpoint[dblp.QUERY_RELEASE] = lambda: [{"modified": next(releases)}]
    assert fetch_dblp("https://x.org", str(tmp_path))["status"] == "release_changed"
    assert not (tmp_path / dblp.SNAPSHOT).exists()


def _match(ours, theirs, place="v1/a07a", **more):
    """Match one paper: *ours* are name forms, *theirs* (name, pid) in DBLP's order."""
    out = match_dblp(
        [f"v1.yaml:1:author:{k + 1}" for k in range(len(ours))], ours, [place] * len(ours),
        [["v1/a07a", "conf/x/1", k + 1, name, pid, ""] for k, (name, pid) in enumerate(theirs)], **more)
    return list(zip(out["matched_by"], out["matched_pids"]))


def test_authors_match_on_position_and_family_name():
    assert _match(["lovelace|ada", "wang|wei"], [("Ada Lovelace", "1"), ("Wei Wang 0001", "2")]) == [
        ("position", "1"), ("position", "2")]


@pytest.mark.parametrize("form, name", [
    ("ortizharo|joaquim", "Joaquim Ortiz-Haro"),
    ("vandermaaten|laurens", "Laurens van der Maaten"),
    ("schoelkopf|bernhard", "Bernhard Schölkopf"),
    ("wei|wang", "Wei Wang"),
    ("lawrence|neil d", "Neil D. Lawrence"),
])
def test_spellings_that_agree(form, name):
    assert _match([form], [(name, "1")]) == [("position", "1")]


def test_a_short_family_name_is_not_found_inside_another_word():
    assert _match(["li|ann"], [("Ann Oliver", "1")]) == [("name_differs", "")]


def test_a_different_order_falls_back_to_the_name():
    assert _match(["lovelace|ada", "wang|wei"], [("Wei Wang", "2"), ("Ada Lovelace", "1")]) == [
        ("name", "1"), ("name", "2")]


def test_two_authors_with_one_family_name_are_not_swapped():
    assert _match(["wang|ann", "wang|wei"], [("Wei Wang", "2"), ("Ann Wang", "1")]) == [
        ("name", "1"), ("name", "2")]


def test_an_author_missing_from_dblp_does_not_shift_the_rest():
    assert _match(["hopper|grace", "lovelace|ada"], [("Ada Lovelace", "1")]) == [
        ("name_differs", ""), ("name", "1")]


def test_a_name_that_fits_two_signatures_is_left_unmatched():
    assert _match(["wang|w"], [("Wei Wang", "1"), ("Wen Wang", "2")]) == [("name_differs", "")]
    assert _match(["wang|w", "wang|wei"], [("Wei Wang", "1")]) == [("name_differs", "")] * 2


def test_papers_dblp_lacks_editors_and_unnamed_authors():
    assert _match(["lovelace|ada"], [("Ada Lovelace", "1")], place="v2/b08a") == [("no_record", "")]
    assert _match([""], [("Ada Lovelace", "1")]) == [("name_differs", "")]
    out = match_dblp(["v1.yaml:1:editor:1"], ["lovelace|ada"], ["v1/#editors"],
                     [["v1/a07a", "r", 1, "Ada Lovelace", "1", ""]])
    assert out["matched_by"] == ["editor"] and out["volume_matches"] == []


def test_two_records_for_one_paper_are_not_used():
    signatures = [["v1/a07a", r, 1, "Ada Lovelace", r, ""] for r in ("a", "b")]
    out = match_dblp(["v1.yaml:1:author:1"], ["lovelace|ada"], ["v1/a07a"], signatures)
    assert out["matched_by"] == ["several_records"] and out["matched_pids"] == [""]


def test_people_carry_orcids_and_the_ambiguous_mark():
    out = match_dblp(
        ["v1.yaml:1:author:1", "v1.yaml:1:author:2"], ["lovelace|ada", "wang|wei"], ["v1/a07a"] * 2,
        [["v1/a07a", "r", 1, "Ada Lovelace", "1", "0000-1"], ["v1/a07a", "r", 2, "Wei Wang", "2", ""]],
        {"1": ["0000-1", "0000-3"], "7": ["0000-7"]}, ["2"], "2026-12-26", "abc")
    assert out["matched_people"] == [["1", "Ada Lovelace", ["0000-1", "0000-3"], False],
                                     ["2", "Wei Wang", [], True]]
    assert out["paper_orcids"] == [["v1.yaml:1:author:1", "0000-1"]]
    assert out["volume_matches"] == [["v1", 1, 1, 2, 2]]
    assert (out["matched_release"], out["matched_sha256"], out["n_matched"]) == ("2026-12-26", "abc", 2)


def test_no_snapshot_is_an_error_not_an_empty_result():
    with pytest.raises(ValueError, match="05_dblp_fetch"):
        match_dblp(["v1.yaml:1:author:1"], ["lovelace|ada"], ["v1/a07a"], [])
