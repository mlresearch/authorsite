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


def test_pdf_local_path_and_files():
    from _compute.fetch import pdf_files, pdf_local_path
    assert pdf_local_path("https://proceedings.mlr.press/v1/x07a/x07a.pdf") == "v1/x07a/x07a.pdf"
    assert pdf_local_path("https://proceedings.mlr.press/v1/x07a.html") == ""
    assert pdf_local_path("https://x.org/../etc/a.pdf") == ""
    assert pdf_local_path(None) == ""
    files = pdf_files(["https://x.org/v1/a.pdf", "", "https://x.org/v2/b.pdf"])
    assert files == {"pdf_file_1": "v1/a.pdf", "pdf_file_2": "v2/b.pdf", "pdf_file_3": ""}


def test_fetch_pdfs_downloads_once_and_reports(tmp_path, monkeypatch):
    import _compute.fetch as fetch
    calls = []

    def fake(url):
        calls.append(url)
        return b"%PDF-1.4 body" if url.endswith("good.pdf") else b"<html>"

    monkeypatch.setattr(fetch, "_download", fake)
    root = str(tmp_path / "files")
    urls = ["https://x.org/v1/good.pdf", "https://x.org/v1/bad.pdf", "https://x.org/v1/page.html"]
    out = fetch.fetch_pdfs(urls, root)
    assert out["pdf_status"].startswith("1 of 3 PDFs on disk")
    assert "not a PDF: https://x.org/v1/bad.pdf" in out["pdf_status"]
    assert (tmp_path / "files" / "pdf" / "v1" / "good.pdf").read_bytes().startswith(b"%PDF")
    again = fetch.fetch_pdfs(urls[:1], root)
    assert again["pdf_status"] == "1 of 1 PDFs on disk"
    assert calls.count("https://x.org/v1/good.pdf") == 1
    assert fetch.fetch_pdfs([], root)["pdf_status"] == "no PDF links"
