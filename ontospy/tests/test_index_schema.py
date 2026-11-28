# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index package's schema and file handling (docs/index-spec.md §1, §2, §5).

$ pytest ontospy/tests/test_index_schema.py

"""

import os
import sqlite3

import pytest

from ..index import FORMAT_VERSION, IndexFormatError, build_index, read_manifest
from ..index.schema import check_version, check_fts5

TTL = """
@prefix : <http://example.org/s#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
:A a owl:Class .
"""


def test_format_version():
    assert FORMAT_VERSION == "0.1"


@pytest.mark.parametrize("version", ["", "0", "0.x", "1.2.3", None])
def test_malformed_version_refused(version):
    with pytest.raises(IndexFormatError):
        check_version(version)


def test_fts5_available():
    check_fts5()


def test_creates_out_dir_and_overwrites(tmp_path):
    src = tmp_path / "s.ttl"
    src.write_text(TTL)
    out = tmp_path / "a" / "b"
    path = build_index([str(src)], str(out), id="s")
    assert path == os.path.join(str(out), "s.ontospy-sqlite")
    path = build_index([str(src)], str(out), id="s")  # second build overwrites
    db = sqlite3.connect(path)
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"manifest", "prefixes", "entities", "labels", "edges", "annotations", "search"} <= tables
    assert read_manifest(path)["source_files"] == ["s.ttl"]  # file names only, not local paths


def test_source_names():
    from ..index.build import source_names
    assert source_names(["/Users/someone/onto/foaf.rdf", "https://example.org/x.ttl", "data/dir/"]) == [
        "foaf.rdf", "https://example.org/x.ttl", "dir"]


def test_not_an_index_refused(tmp_path):
    p = tmp_path / "x.ontospy-sqlite"
    sqlite3.connect(str(p)).execute("CREATE TABLE t (x)").connection.close()
    with pytest.raises(IndexFormatError):
        read_manifest(str(p))
