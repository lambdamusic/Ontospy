# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's edges (docs/index-spec.md §6.2).

$ pytest ontospy/tests/test_index_edges.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/e#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix ext: <http://example.org/ext#> .
:A a owl:Class ; rdfs:subClassOf :A , :B , ext:Parent ,
    [ a owl:Restriction ; owl:onProperty :p ; owl:someValuesFrom :B ] .
:B a owl:Class .
:p a owl:ObjectProperty ; rdfs:domain [ owl:unionOf ( :A :B ) ] ; rdfs:range :B ;
    rdfs:subPropertyOf ext:q ; rdfs:comment "not an edge" .
:k1 a skos:Concept ; skos:narrower :k2 .
:k2 a skos:Concept .
'''

E = "http://example.org/e#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
SKOS_NS = "http://www.w3.org/2004/02/skos/core#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("edges")
    src = out / "e.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(out), id="e"))
    db.row_factory = sqlite3.Row
    return db


def edges(db, iri):
    return {(r[0], r[1]) for r in db.execute(
        "SELECT x.predicate, o.iri FROM edges x JOIN entities s ON s.id = x.subject_id "
        "JOIN entities o ON o.id = x.object_id WHERE s.iri = ? AND x.predicate != ?",
        (iri, "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"))}


def test_blank_nodes_and_self_loops_skipped(db):
    assert edges(db, E + "A") == {
        (RDFS + "subClassOf", E + "B"), (RDFS + "subClassOf", "http://example.org/ext#Parent")}


def test_union_domain_skipped(db):
    assert edges(db, E + "p") == {
        (RDFS + "range", E + "B"), (RDFS + "subPropertyOf", "http://example.org/ext#q")}


def test_narrower_inverted(db):
    assert edges(db, E + "k2") == {(SKOS_NS + "broader", E + "k1")}
    assert edges(db, E + "k1") == set()


def test_edge_objects_have_rows(db):
    row = db.execute("SELECT kind, external, label, qname FROM entities WHERE iri = ?",
                     ("http://example.org/ext#q",)).fetchone()
    assert tuple(row) == ("object_property", 1, "q", "ext:q")
    orphans = db.execute("SELECT count(*) FROM edges WHERE object_id NOT IN (SELECT id FROM entities)")
    assert orphans.fetchone()[0] == 0
    assert db.execute("SELECT count(*) FROM edges WHERE inferred != 0").fetchone()[0] == 0
