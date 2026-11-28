# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Snippets don't depend on the hash seed: rdflib's Turtle serializer orders a class's
restrictions by blank-node id, so the exporter serialises them with canonical ids.
"""

import os
import subprocess
import sys

GRAPH = """
@prefix : <http://example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:C a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:someValuesFrom :D ] ,
        [ a owl:Restriction ; owl:onProperty :q ; owl:someValuesFrom :D ] ,
        [ a owl:Restriction ; owl:onProperty :r ; owl:someValuesFrom :D ] ,
        [ a owl:Restriction ; owl:onProperty :s ; owl:someValuesFrom :D ] .
"""

SCRIPT = """
import sqlite3, sys
sys.path.insert(0, %r)
from ontospy.index import build_index
p = build_index([%r], %r, id="t")
print(repr(sqlite3.connect(p).execute(
    "SELECT snippet FROM entities WHERE iri = 'http://example.org/C'").fetchone()[0]))
"""


def test_snippet_stable_across_hash_seeds(tmp_path):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = tmp_path / "g.ttl"
    src.write_text(GRAPH)
    outputs = set()
    for seed in ["1", "2", "3", "4"]:
        out = tmp_path / seed
        out.mkdir()
        res = subprocess.run([sys.executable, "-c", SCRIPT % (root, str(src), str(out))],
                             env=dict(os.environ, PYTHONHASHSEED=seed),
                             capture_output=True, text=True, check=True)
        outputs.add(res.stdout.strip().splitlines()[-1])
    assert len(outputs) == 1
    assert "owl:onProperty :s" in outputs.pop()
