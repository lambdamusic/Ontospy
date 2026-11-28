# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's entity rows and kinds (docs/index-spec.md §4, §5, §6.3).

$ pytest ontospy/tests/test_index_entities.py

"""

import sqlite3

import pytest

from ..index import build_index
from ..index.entities import split_iri

TTL = """
@prefix : <http://example.org/e#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
: a owl:Ontology .
:Old a owl:Class ; owl:deprecated "true"^^xsd:boolean ; rdfs:isDefinedBy : .
:NoLabel a owl:Class .
:Plain a owl:Class ; rdfs:label "plain"@fr, "plain"@en ; rdfs:comment "Not deprecated." .
:p a owl:ObjectProperty ; owl:deprecated true .
:d a owl:DatatypeProperty .
:a a owl:AnnotationProperty .
:S a skos:ConceptScheme ; skos:prefLabel "Scheme"@en .
"""

E = "http://example.org/e#"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("entities")
    src = out / "e.ttl"
    src.write_text(TTL)
    db = sqlite3.connect(build_index([str(src)], str(out), id="e"))
    db.row_factory = sqlite3.Row
    return db


def row(db, iri):
    r = db.execute("SELECT * FROM entities WHERE iri = ?", (iri,)).fetchone()
    assert r is not None, "no entity row for %s" % iri
    return r


@pytest.mark.parametrize("iri,expected", [
    ("http://xmlns.com/foaf/0.1/Person", ("http://xmlns.com/foaf/0.1/", "Person")),
    ("http://example.org/e#Old", ("http://example.org/e#", "Old")),
    ("http://example.org/e#", ("http://example.org/e#", "")),
    ("urn:x:y", ("urn:x:", "y")),
])
def test_split_iri(iri, expected):
    assert split_iri(iri) == expected


def test_kinds(db):
    assert row(db, E)["kind"] == "ontology"
    assert row(db, E + "Old")["kind"] == "class"
    assert row(db, E + "p")["kind"] == "object_property"
    assert row(db, E + "d")["kind"] == "datatype_property"
    assert row(db, E + "a")["kind"] == "annotation_property"
    assert row(db, E + "S")["kind"] == "concept_scheme"


def test_one_row_per_iri(db):
    n = db.execute("SELECT count(*) FROM entities").fetchone()[0]
    distinct = db.execute("SELECT count(DISTINCT iri) FROM entities").fetchone()[0]
    assert n == distinct


def test_deprecated_and_defined_by(db):
    old = row(db, E + "Old")
    assert old["deprecated"] == 1
    assert old["defined_by"] == E
    assert row(db, E + "p")["deprecated"] == 1
    assert row(db, E + "Plain")["deprecated"] == 0
    assert row(db, E + "Plain")["defined_by"] is None


def test_labels_and_descriptions(db):
    plain = row(db, E + "Plain")
    assert plain["label"] == "plain"
    assert plain["description"] == "Not deprecated."
    nolabel = row(db, E + "NoLabel")
    assert nolabel["label"] == "NoLabel"  # the local name
    assert nolabel["description"] is None
    onto = row(db, E)
    assert onto["local_name"] == "" and onto["namespace"] == E
    assert onto["label"]  # never empty, even without a local name
    assert row(db, E + "S")["label"] == "Scheme"
