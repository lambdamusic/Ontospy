# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for bestLabel() and bestDescription(): the preferred language first, then
untagged values, then any language, with ties broken by sorting, so that the result
doesn't change with PYTHONHASHSEED (#53)

Run like this:

$ pytest ontospy/tests/test_labels.py

"""

import os
import subprocess
import sys

from .. import Ontospy

PREFIXES = """
@prefix : <http://example.org/l#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
"""

DATA = """
:Untagged a owl:Class ; rdfs:label "Personne"@fr, "Persona"@it, "Person" .
:PrefLabelEn a owl:Class ; rdfs:label "Persona"@it ; skos:prefLabel "Person"@en .
:TwoEnglish a owl:Class ; rdfs:label "Agent"@en, "Agent (en)"@en .
:OtherLanguages a owl:Class ; rdfs:label "Personne"@fr, "Persona"@it .
:NoLabel a owl:Class .
:Comments a owl:Class ; rdfs:comment "Zweiter"@de, "second", "first" .
"""

EXPECTED_LABELS = {
	"l:Untagged": "Person",
	"l:PrefLabelEn": "Person",
	"l:TwoEnglish": "Agent",
	"l:OtherLanguages": "Persona",
	"l:NoLabel": "NoLabel",
	"l:Comments": "Comments",
}


def load(turtle):
	return Ontospy(data=PREFIXES + turtle, rdf_format="turtle", verbose=False)


def labels(g):
	return {c.qname: str(c.bestLabel()) for c in g.all_classes}


def test_label_order():
	assert labels(load(DATA)) == EXPECTED_LABELS


def test_label_preferred_language():
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#Untagged")
	assert str(c.bestLabel(prefLanguage="fr")) == "Personne"
	assert str(c.bestLabel(prefLanguage="it")) == "Persona"


def test_label_no_qname():
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#NoLabel")
	assert c.bestLabel(qname_allowed=False) == ""


def test_description_order():
	"""Untagged comments are preferred to other languages, and joined in sorted order"""
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#Comments")
	assert str(c.bestDescription()) == "first - second"


SCRIPT = """
import json, sys
sys.path.insert(0, %r)
from ontospy import Ontospy
g = Ontospy(data=%r, rdf_format="turtle", verbose=False)
print(json.dumps({c.qname: str(c.bestLabel()) for c in g.all_classes}, sort_keys=True))
"""


def test_labels_stable_across_hash_seeds():
	"""rdflib's order of values changes with PYTHONHASHSEED; the labels must not"""
	root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
	script = SCRIPT % (root, PREFIXES + DATA)
	outputs = set()
	for seed in ["1", "2", "3", "4", "5", "6"]:
		env = dict(os.environ, PYTHONHASHSEED=seed)
		out = subprocess.run([sys.executable, "-c", script], env=env,
							 capture_output=True, text=True, check=True)
		outputs.add(out.stdout.strip().splitlines()[-1])
	assert len(outputs) == 1
