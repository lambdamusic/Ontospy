# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's search table (docs/index-spec.md §6.7).

$ pytest ontospy/tests/test_index_search.py

"""

import sqlite3

from ..index import build_index
from ..index.search import split_words

TTL = '''
@prefix : <http://example.org/s#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
:SpatialThing a owl:Class ; rdfs:label "Spatial thing"@en ;
    skos:altLabel "Place"@en, "Luogo"@it ; rdfs:comment "Somewhere." ;
    rdfs:subClassOf :Ext .
:has_part-of a owl:ObjectProperty .
'''


def test_split_words():
    assert split_words("SpatialThing") == "Spatial Thing"
    assert split_words("has_part-of") == "has part of"
    assert split_words("HTMLParser") == "HTML Parser"
    assert split_words("dateOfBirth") == "date Of Birth"
    assert split_words("") == ""


def test_search_rows(tmp_path):
    src = tmp_path / "src.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(tmp_path), id="s"))

    def match(q):
        return sorted(r[0] for r in db.execute(
            "SELECT e.iri FROM search s JOIN entities e ON e.id = s.rowid "
            "WHERE search MATCH ?", (q,)))

    S = "http://example.org/s#"
    assert match("thing") == [S + "SpatialThing"]
    assert match("other_labels:luogo") == [S + "SpatialThing"]
    assert match("description:somewhere") == [S + "SpatialThing"]
    assert match("words:part") == [S + "has_part-of"]
    assert match("ext") == []  # external: not searched
    n = db.execute("SELECT count(*) FROM entities WHERE external = 0").fetchone()[0]
    assert db.execute("SELECT count(*) FROM search").fetchone()[0] == n
