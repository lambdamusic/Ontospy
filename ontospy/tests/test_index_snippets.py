# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's snippets (docs/index-spec.md §6.4).

$ pytest ontospy/tests/test_index_snippets.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/s#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:C a owl:Class ;
    rdfs:comment """first line
@prefix inside a literal""" ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:someValuesFrom :D ] .
:D a owl:Class ; rdfs:subClassOf :C .
:p a owl:ObjectProperty .
'''

S = "http://example.org/s#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("snippets")
    src = out / "s.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(out), id="s"))
    db.row_factory = sqlite3.Row
    return db


def snippet(db, iri):
    return db.execute("SELECT snippet FROM entities WHERE iri = ?", (iri,)).fetchone()[0]


def test_prefixes_stripped(db):
    s = snippet(db, S + "C")
    assert not s.startswith("@prefix")
    assert "\n@prefix inside a literal" in s  # only the leading block is stripped


def test_blank_nodes_inlined(db):
    s = snippet(db, S + "C")
    assert "owl:Restriction" in s
    assert "owl:someValuesFrom" in s


def test_only_subject_triples(db):
    """:D subClassOf :C is in :D's snippet, not in :C's"""
    lines_with_d = [l for l in snippet(db, S + "C").splitlines() if ":D" in l]
    assert all("someValuesFrom" in l for l in lines_with_d)
    assert "rdfs:subClassOf :C" in snippet(db, S + "D")
