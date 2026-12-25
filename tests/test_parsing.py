import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pubmed_fetch import parse_fulltext, parse_pmcid, read_pmids  # noqa: E402


def test_pmcid_ignores_citing_articles():
    data = {"linksets": [{"linksetdbs": [
        {"linkname": "pubmed_pmc_refs", "links": ["999"]},
        {"linkname": "pubmed_pmc", "links": ["123"]}]}]}
    assert parse_pmcid(data) == "PMC123"
    data["linksets"][0]["linksetdbs"].pop()
    assert parse_pmcid(data) is None


def test_fulltext_keeps_body_only():
    xml = b"<a><article><front><p>front</p></front><body><sec><title>Intro</title><p>Hello <b>big</b>\n world</p></sec></body><back><ref-list><p>ref</p></ref-list></back></article></a>"
    assert parse_fulltext(xml) == "Intro\n\nHello big world"
    assert parse_fulltext(b"<a><article><front/></article></a>") is None


def test_read_pmids(tmp_path):
    f = tmp_path / "ids.txt"
    f.write_text("123\n\n# note\n456 # comment\n123\n")
    assert read_pmids(f) == ["123", "456"]
    f.write_text("abc\n")
    with pytest.raises(ValueError):
        read_pmids(f)
