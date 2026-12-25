"""Tests for the stage 00_fetch candidates, using file:// URLs (no network)."""

from __future__ import annotations

from pathlib import Path

from _compute.fetch import citeproc_presence, fetch_citeproc

CITEPROC = "- title: A\n  author:\n  - given: Ada\n    family: Lovelace\n- title: B\n"


def _volume(tmp_path: Path, key: str, text: str | None) -> tuple[str, str]:
    src = tmp_path / "remote" / key / "assets" / "bib"
    src.mkdir(parents=True)
    if text is not None:
        (src / "citeproc.yaml").write_text(text, encoding="utf-8")
    return (tmp_path / "remote" / key).as_uri(), (src / "citeproc.yaml").as_uri()


def test_fetch_records_provenance(tmp_path):
    volume_url, citeproc_url = _volume(tmp_path, "v1", CITEPROC)
    root = str(tmp_path / "files")
    out = fetch_citeproc(volume_url, citeproc_url, root, False)
    assert out["status"] == "ok"
    assert out["n_records"] == 2
    assert out["local_file"] == "citeproc/v1.yaml"
    assert out["fetched"] == "yes"
    assert len(out["sha256"]) == 64
    assert (tmp_path / "files" / "citeproc" / "v1.yaml").read_text() == CITEPROC


def test_refetch_of_unchanged_source_keeps_hash(tmp_path):
    volume_url, citeproc_url = _volume(tmp_path, "v1", CITEPROC)
    root = str(tmp_path / "files")
    first = fetch_citeproc(volume_url, citeproc_url, root, False)
    again = fetch_citeproc(volume_url, citeproc_url, root, True)
    assert first["sha256"] == again["sha256"]


def test_failed_fetch_is_a_status_not_an_exception(tmp_path):
    volume_url, citeproc_url = _volume(tmp_path, "v2", None)
    out = fetch_citeproc(volume_url, citeproc_url, str(tmp_path / "files"), False)
    assert out["status"] in {"http_error", "network_error"}
    assert out["local_file"] == "" and out["fetched"] == ""


def test_unparseable_citeproc_is_recorded(tmp_path):
    volume_url, citeproc_url = _volume(tmp_path, "v3", "key: value\n")
    out = fetch_citeproc(volume_url, citeproc_url, str(tmp_path / "files"), False)
    assert out["status"] == "parse_error"
    assert out["fetched"] == ""


def test_presence_reports_local_copy(tmp_path):
    volume_url, citeproc_url = _volume(tmp_path, "v1", CITEPROC)
    root = str(tmp_path / "files")
    assert citeproc_presence(volume_url, citeproc_url, root, False)["fetched"] == ""
    fetch_citeproc(volume_url, citeproc_url, root, False)
    assert citeproc_presence(volume_url, citeproc_url, root, False)["fetched"] == "yes"
    assert citeproc_presence(volume_url, citeproc_url, root, True)["fetched"] == ""
