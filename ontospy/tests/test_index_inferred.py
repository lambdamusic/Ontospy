# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's inferred domain and range edges (docs/index-spec.md §6.2).

$ pytest ontospy/tests/test_index_inferred.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/i#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
:C a owl:Class .
:D a owl:Class .
:q a owl:ObjectProperty ; rdfs:domain :C ; rdfs:range :D .
:p a owl:ObjectProperty ; rdfs:subPropertyOf :q .
:r a owl:ObjectProperty ; rdfs:subPropertyOf :p ; rdfs:range :C .
:n a owl:DatatypeProperty ; rdfs:range xsd:string .
:m a owl:DatatypeProperty ; rdfs:subPropertyOf :n .
'''

I = "http://example.org/i#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
XSD = "http://www.w3.org/2001/XMLSchema#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("inferred")
    src = out / "i.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(out), id="i"))
    db.row_factory = sqlite3.Row
    return db


def edges(db, iri):
    return {(r[0], r[1], r[2]) for r in db.execute(
        "SELECT x.predicate, o.iri, x.inferred FROM edges x JOIN entities s ON s.id = x.subject_id "
        "JOIN entities o ON o.id = x.object_id WHERE s.iri = ? AND x.predicate IN (?, ?)",
        (iri, RDFS + "domain", RDFS + "range"))}


def test_inherited_from_superproperty(db):
    assert edges(db, I + "p") == {(RDFS + "domain", I + "C", 1), (RDFS + "range", I + "D", 1)}


def test_declared_wins_two_levels_up(db):
    assert edges(db, I + "r") == {(RDFS + "domain", I + "C", 1), (RDFS + "range", I + "C", 0)}


def test_asserted_not_inferred(db):
    assert edges(db, I + "q") == {(RDFS + "domain", I + "C", 0), (RDFS + "range", I + "D", 0)}


def test_inferred_external_object_has_row(db):
    assert edges(db, I + "m") == {(RDFS + "range", XSD + "string", 1)}
    row = db.execute("SELECT external FROM entities WHERE iri = ?", (XSD + "string",)).fetchone()
    assert row["external"] == 1
