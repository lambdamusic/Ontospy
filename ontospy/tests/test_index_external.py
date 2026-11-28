# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's external entities (docs/index-spec.md §6.5).

$ pytest ontospy/tests/test_index_external.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/x#> .
@prefix ext: <http://example.org/ext#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:A a owl:Class ; rdfs:subClassOf ext:Parent , owl:Thing .
:p a owl:ObjectProperty ; rdfs:subPropertyOf ext:q ; rdfs:range ext:Range .
owl:Thing rdfs:label "Thing"@en .
ext:Described rdfs:label "Described in passing" .
:B a owl:Class ; rdfs:subClassOf ext:Described .
'''

X = "http://example.org/x#"
EXT = "http://example.org/ext#"
OWL = "http://www.w3.org/2002/07/owl#"


def build(tmp_path, **kwargs):
    src = tmp_path / "x.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(tmp_path), id="x", **kwargs))
    db.row_factory = sqlite3.Row
    return db


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    return build(tmp_path_factory.mktemp("external"))


def row(db, iri):
    r = db.execute("SELECT * FROM entities WHERE iri = ?", (iri,)).fetchone()
    assert r is not None, "no entity row for %s" % iri
    return r


def test_no_subject_triples_is_external(db):
    r = row(db, EXT + "Parent")
    assert r["external"] == 1 and r["kind"] == "class" and r["label"] == "Parent"
    assert r["snippet"] is None


def test_kind_from_referring_edge(db):
    assert row(db, EXT + "q")["kind"] == "object_property"
    assert row(db, EXT + "Range")["kind"] == "class"


def test_described_in_passing_is_defined(db):
    r = row(db, EXT + "Described")
    assert r["external"] == 0 and r["label"] == "Described in passing"


def test_base_schema_external_unless_included(db, tmp_path):
    assert row(db, OWL + "Thing")["external"] == 1
    assert row(build(tmp_path, include_base_schemas=True), OWL + "Thing")["external"] == 0


def test_external_entities_have_no_outgoing_edges(db):
    n = db.execute("SELECT count(*) FROM edges x JOIN entities s ON s.id = x.subject_id "
                   "WHERE s.external = 1").fetchone()[0]
    assert n == 0
