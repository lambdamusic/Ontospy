# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's manifest (docs/index-spec.md §3).

$ pytest ontospy/tests/test_index_manifest.py

"""

import json
import os

from ..index import build_index, read_manifest

TTL = '''
@prefix : <http://example.org/m#> .
@prefix x: <http://example.org/x/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
<http://example.org/m> a owl:Ontology ;
    rdfs:label "Label title"@en ;
    dcterms:title "Titolo"@it, "Terms title"@en ;
    dcterms:description "Terms description"@en ;
    rdfs:comment "Comment description" ;
    owl:versionInfo "1.2" .
:A a owl:Class ; rdfs:subClassOf x:Ext .
:B a owl:Class .
:p a owl:ObjectProperty .
x:Y a owl:Class .
'''

NO_TITLE_TTL = '''
@prefix owl: <http://www.w3.org/2002/07/owl#> .
<http://example.org/n> a owl:Ontology .
<http://example.org/n/a#A> a owl:Class .
<http://example.org/n/b#B> a owl:Class .
'''

REGIONAL_TTL = '''
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
<http://example.org/r> a owl:Ontology ;
    dcterms:title "Business Entities"@en-US, "Geschäftseinheiten"@de .
<http://example.org/r#A> a owl:Class .
'''


def build(tmp_path, ttl, **kwargs):
    src = tmp_path / "src.ttl"
    src.write_text(ttl)
    return read_manifest(build_index([str(src)], str(tmp_path), id="m", **kwargs))


def test_from_header(tmp_path):
    m = build(tmp_path, TTL)
    assert m["title"] == "Terms title"
    assert m["description"] == "Terms description"
    assert m["version"] == "1.2"


def test_title_regional_language(tmp_path):
    """A title tagged en-US is chosen for default_lang en over one in German (backlog #63)"""
    assert build(tmp_path, REGIONAL_TTL)["title"] == "Business Entities"


def test_arguments_win(tmp_path):
    m = build(tmp_path, TTL, title="T", version="9", namespaces=["http://example.org/x/"])
    assert m["title"] == "T"
    assert m["version"] == "9"
    assert m["namespaces"] == ["http://example.org/x/"]


def test_counts_exclude_external(tmp_path):
    m = build(tmp_path, TTL)
    assert m["counts"] == {"class": 3, "object_property": 1, "ontology": 1}


def test_default_namespace_most_common(tmp_path):
    assert build(tmp_path, TTL)["namespaces"] == ["http://example.org/m#"]


def test_falls_back_to_id_and_ties_sort(tmp_path):
    m = build(tmp_path, NO_TITLE_TTL)
    assert m["title"] == "m"
    assert "description" not in m and "version" not in m
    # one entity each in http://example.org/ (the header), …/n/a# and …/n/b#
    assert m["namespaces"] == ["http://example.org/"]


def test_json_file_matches_table(tmp_path):
    m = build(tmp_path, TTL)
    with open(os.path.join(str(tmp_path), "m.manifest.json")) as f:
        assert json.load(f) == m
