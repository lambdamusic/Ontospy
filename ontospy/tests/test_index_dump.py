# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the index's normalised dump (docs/index-spec.md §8).

$ pytest ontospy/tests/test_index_dump.py

"""

from ..index import build_index, dump_index
from ..index.dump import sort_key

TTL = '''
@prefix : <http://example.org/d#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:B a owl:Class ; rdfs:label "B"@en ; rdfs:subClassOf :A ; rdfs:seeAlso <http://example.org/x> .
:A a owl:Class ; rdfs:label "A"@en, "Ah"@it .
:p a owl:ObjectProperty ; rdfs:domain :B ; rdfs:range :Ext .
'''

D = "http://example.org/d#"


def test_dump_rows(tmp_path):
    src = tmp_path / "src.ttl"
    src.write_text(TTL)
    d = dump_index(build_index([str(src)], str(tmp_path), id="d"))
    assert set(d) == {"manifest", "prefixes", "entities", "labels", "edges", "annotations"}

    assert all("id" not in r for r in d["entities"])
    assert [r["iri"] for r in d["entities"]] == sorted(r["iri"] for r in d["entities"])
    assert [r["iri"] for r in d["entities"] if r["iri"].startswith(D)] == [
        D + "A", D + "B", D + "Ext", D + "p"]

    assert d["labels"] == sorted(d["labels"], key=sort_key)
    assert [(r["entity"], r["text"]) for r in d["labels"]] == [
        (D + "A", "A"), (D + "A", "Ah"), (D + "B", "B")]

    assert {"subject": D + "B", "predicate": "http://www.w3.org/2000/01/rdf-schema#subClassOf",
            "object": D + "A", "inferred": 0} in d["edges"]
    assert d["edges"] == sorted(d["edges"], key=sort_key)

    assert any(r["entity"] == D + "B" and r["value"] == "http://example.org/x"
               for r in d["annotations"])

    manifest = {r["key"]: r["value"] for r in d["manifest"]}
    assert manifest["build_date"] == manifest["producer"] == ""
    assert manifest["id"] == "d"


def test_dump_same_for_two_builds(tmp_path):
    src = tmp_path / "src.ttl"
    src.write_text(TTL)
    one = dump_index(build_index([str(src)], str(tmp_path / "1"), id="d"))
    two = dump_index(build_index([str(src)], str(tmp_path / "2"), id="d", producer="ci"))
    assert one == two


def test_sort_key_nulls_first():
    rows = [{"a": "x", "b": "z"}, {"a": "x", "b": None}, {"a": "w", "b": "z"}]
    assert sorted(rows, key=sort_key) == [
        {"a": "w", "b": "z"}, {"a": "x", "b": None}, {"a": "x", "b": "z"}]
