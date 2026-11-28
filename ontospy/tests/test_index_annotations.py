# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's annotations table (docs/index-spec.md §6.6).

$ pytest ontospy/tests/test_index_annotations.py

"""

import sqlite3

import pytest

from ..index import build_index

TTL = '''
@prefix : <http://example.org/a#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
:C a owl:Class ;
    rdfs:label "C" ;
    rdfs:comment "the comment" ;
    skos:definition "a definition" ;
    rdfs:seeAlso <http://example.org/elsewhere> ;
    owl:versionInfo "1.0"^^xsd:string ;
    skos:note "une note"@fr ;
    rdfs:subClassOf :D , [ a owl:Restriction ; owl:onProperty :p ; owl:someValuesFrom :D ] .
:D a owl:Class .
:p a owl:ObjectProperty .
:E a owl:Class ; rdfs:comment "one"@en , "uno"@it .
'''

A = "http://example.org/a#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
SKOS = "http://www.w3.org/2004/02/skos/core#"
OWL = "http://www.w3.org/2002/07/owl#"
XSD = "http://www.w3.org/2001/XMLSchema#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("annotations")
    src = out / "a.ttl"
    src.write_text(TTL)
    return sqlite3.connect(build_index([str(src)], str(out), id="a"))


def annotations(db, iri):
    return {tuple(r) for r in db.execute(
        "SELECT a.predicate, a.value, a.is_iri, a.lang, a.datatype FROM annotations a "
        "JOIN entities e ON e.id = a.entity_id WHERE e.iri = ?", (iri,))}


def test_literals_and_iris(db):
    assert annotations(db, A + "C") == {
        (SKOS + "definition", "a definition", 0, "", None),
        (RDFS + "seeAlso", "http://example.org/elsewhere", 1, "", None),
        (OWL + "versionInfo", "1.0", 0, "", XSD + "string"),
        (SKOS + "note", "une note", 0, "fr", None),
    }


def test_description_source_left_out_other_languages_kept(db):
    assert annotations(db, A + "E") == {(RDFS + "comment", "uno", 0, "it", None)}
