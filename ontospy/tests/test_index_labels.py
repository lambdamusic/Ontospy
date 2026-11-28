# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's prefixes and labels tables (docs/index-spec.md §5, §6.3).

$ pytest ontospy/tests/test_index_labels.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/l#> .
@prefix ex2: <http://example.org/unused#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
:C a owl:Class ;
    rdfs:label "Cat" , "Chat"@fr ;
    skos:prefLabel "Kitty"@en ;
    skos:altLabel "Moggy" ;
    rdfs:comment "Not a label" .
'''

L = "http://example.org/l#"
RDFS_LABEL = "http://www.w3.org/2000/01/rdf-schema#label"
SKOS_NS = "http://www.w3.org/2004/02/skos/core#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("labels")
    src = out / "l.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(out), id="l"))
    db.row_factory = sqlite3.Row
    return db


def test_every_label_predicate(db):
    rows = {tuple(r) for r in db.execute(
        "SELECT l.predicate, l.lang, l.text FROM labels l JOIN entities e ON e.id = l.entity_id "
        "WHERE e.iri = ?", (L + "C",))}
    assert rows == {
        (RDFS_LABEL, "", "Cat"),
        (RDFS_LABEL, "fr", "Chat"),
        (SKOS_NS + "prefLabel", "en", "Kitty"),
        (SKOS_NS + "altLabel", "", "Moggy"),
    }


def test_prefixes_in_use(db):
    prefixes = dict(db.execute("SELECT prefix, namespace FROM prefixes").fetchall())
    assert prefixes[""] == L
    assert prefixes["skos"] == SKOS_NS
    assert prefixes["ex2"] == "http://example.org/unused#"  # declared by the source: kept
    assert "brick" not in prefixes  # rdflib's default bindings: only if used
