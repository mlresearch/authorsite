"""Cases for ``_compute.candidates`` (stage 04_candidates)."""

from __future__ import annotations

from _compute.candidates import author_candidates, forms_compatible, given_tokens


def _run(rows, **params):
    """rows: (appearance, paper, role, given, family)."""
    cols = {k: [] for k in ("appearances", "papers", "roles", "given_norms", "name_norms", "block_keys")}
    for app, paper, role, given, family in rows:
        cols["appearances"].append(app)
        cols["papers"].append(paper)
        cols["roles"].append(role)
        cols["given_norms"].append(given)
        cols["name_norms"].append(f"{given} {family}".strip())
        cols["block_keys"].append(f"{family.lower()}|{given[0].lower()}" if given and family else "")
    out = author_candidates(**cols, **params)
    return out, dict(zip(out["appearance_ids"], out["cluster_ids"])), {
        c["cluster_id"]: c for c in out["clusters"]}


def test_given_tokens():
    assert given_tokens("Neil D.") == ("neil", "d")
    assert given_tokens("J.-P.") == ("j", "p")
    assert given_tokens(None) == ()


def test_forms_compatible():
    assert forms_compatible(("neil", "d"), ("n",))
    assert forms_compatible(("neil",), ("neil", "d"))
    assert forms_compatible(("n", "d"), ("neil", "david"))
    assert not forms_compatible(("neil",), ("nigel",))
    assert not forms_compatible(("neil", "d"), ("neil", "j"))
    assert not forms_compatible((), ("neil",))


def test_initial_merges_into_unique_full_name():
    _, of, clusters = _run([
        ("a1", "v1:p1", "author", "Neil D.", "Lawrence"),
        ("a2", "v2:p1", "author", "N.", "Lawrence"),
    ])
    assert of["a1"] == of["a2"] == "lawrence|neil d"
    assert clusters["lawrence|neil d"]["band"] == "medium"


def test_initial_fitting_two_names_is_ambiguous():
    _, of, clusters = _run([
        ("a1", "v1:p1", "author", "Neil", "Lawrence"),
        ("a2", "v2:p1", "author", "Nigel", "Lawrence"),
        ("a3", "v3:p1", "author", "N.", "Lawrence"),
    ])
    assert len({of["a1"], of["a2"], of["a3"]}) == 3
    assert clusters[of["a3"]]["band"] == "ambiguous"
    assert clusters[of["a1"]]["band"] == "high"
    assert clusters[of["a3"]]["fits"] == ["lawrence|neil", "lawrence|nigel"]
    assert clusters[of["a1"]]["fits"] == []


def test_records_carry_review_evidence():
    rows = [
        ("a1", "v1.yaml:1", "author", "Neil D.", "Lawrence"),
        ("a2", "v1.yaml:1", "author", "Carl", "Ek"),
        ("a3", "v2.yaml:4", "author", "N.", "Lawrence"),
    ]
    cols = {k: [] for k in ("appearances", "papers", "roles", "given_norms", "name_norms", "block_keys")}
    for app, paper, role, given, family in rows:
        for key, value in zip(cols, (app, paper, role, given, f"{given} {family}",
                                     f"{family.lower()}|{given[0].lower()}")):
            cols[key].append(value)
    out = author_candidates(**cols, paper_ids=["lawrence07a", "lawrence07a", "lawrence08b"],
                            citeproc_files=["v1.yaml", "v1.yaml", "v2.yaml"])
    neil = next(c for c in out["clusters"] if c["cluster_id"] == "lawrence|neil d")
    assert neil["forms"] == ["lawrence|neil d", "lawrence|n"]
    assert neil["papers"] == ["v1/lawrence07a", "v2/lawrence08b"]
    assert neil["coauthors"] == ["Carl Ek"]


def test_coauthor_evidence_merges_and_is_high():
    _, of, clusters = _run([
        ("a1", "v1:p1", "author", "Neil", "Lawrence"),
        ("a2", "v1:p1", "author", "Carl", "Ek"),
        ("a3", "v2:p1", "author", "N.", "Lawrence"),
        ("a4", "v2:p1", "author", "Carl", "Ek"),
        ("a5", "v3:p1", "author", "Nigel", "Lawrence"),
    ])
    assert of["a1"] == of["a3"] != of["a5"]
    assert clusters[of["a1"]]["band"] == "high"
    assert clusters[of["a1"]]["n_papers"] == 2


def test_coauthor_split_flags_possible_homonym():
    _, of, clusters = _run([
        ("a1", "v1:p1", "author", "Wei", "Li"),
        ("a2", "v1:p1", "author", "Ann", "Smith"),
        ("a3", "v2:p1", "author", "Wei", "Li"),
        ("a4", "v2:p1", "author", "Ann", "Smith"),
        ("a5", "v3:p1", "author", "Wei", "Li"),
        ("a6", "v3:p1", "author", "Bob", "Jones"),
        ("a7", "v4:p1", "author", "Wei", "Li"),
        ("a8", "v4:p1", "author", "Bob", "Jones"),
    ], homonym_min_papers=2)
    assert clusters[of["a1"]]["band"] == "medium"
    assert "coauthor_split" in clusters[of["a1"]]["reasons"]


def test_initial_cannot_chain_two_full_names_on_coauthors():
    _, of, _ = _run([
        ("a1", "v1:p1", "author", "Yang", "Wang"),
        ("a2", "v1:p1", "author", "Ann", "Smith"),
        ("a3", "v2:p1", "author", "Y.", "Wang"),
        ("a4", "v2:p1", "author", "Ann", "Smith"),
        ("a5", "v2:p1", "author", "Bob", "Jones"),
        ("a6", "v3:p1", "author", "Yijun", "Wang"),
        ("a7", "v3:p1", "author", "Bob", "Jones"),
    ])
    assert of["a1"] != of["a6"]
    assert of["a3"] in (of["a1"], of["a6"])


def test_unblocked_and_coverage():
    out, of, clusters = _run([
        ("a1", "v1:p1", "author", "Neil", "Lawrence"),
        ("a2", "v1:p1", "author", "", "Consortium"),
        ("a3", "v1:p1", "editor", "Neil", "Lawrence"),
    ])
    assert of["a2"] == "unblocked:a2"
    assert clusters["unblocked:a2"]["band"] == "unblocked"
    assert all(of[a] for a in ("a1", "a2", "a3"))
    assert sum(c["n_appearances"] for c in out["clusters"]) == out["n_appearances"] == 3
    assert clusters[of["a3"]]["n_volumes_edited"] == 1
    assert out["n_clusters"] == sum(out["band_counts"].values())


def test_group_appearances_cluster_on_group_key():
    out = author_candidates(
        appearances=["a1", "a2", "a3"],
        papers=["v1:p1", "v2:p1", "v2:p2"],
        roles=["author"] * 3,
        given_norms=["", "", "Ann"],
        name_norms=["the ADNI", "ADNI", "Ann Smith"],
        block_keys=["adni|", "adni|", "smith|a"],
        group_keys=["adni", "adni", ""],
        group_names=["ADNI", "ADNI", ""],
        paper_ids=["p1", "p1", "p2"],
        citeproc_files=["v1.yaml", "v2.yaml", "v2.yaml"],
        edits=["e1", "e2", "e3"],
        pdfs=["https://x.org/v1/p1.pdf", "https://x.org/v2/p1.pdf", ""],
    )
    of = dict(zip(out["appearance_ids"], out["cluster_ids"]))
    clusters = {c["cluster_id"]: c for c in out["clusters"]}
    assert of["a1"] == of["a2"] == "group:adni"
    group = clusters["group:adni"]
    assert group["band"] == "group"
    assert group["name"] == "ADNI"
    assert group["papers"] == ["v1/p1", "v2/p1"]
    assert group["paper_edits"] == ["e1", "e2"]
    assert group["paper_pdfs"] == ["https://x.org/v1/p1.pdf", "https://x.org/v2/p1.pdf"]
    assert clusters[of["a3"]]["band"] != "group"
