# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for bestLabel() and bestDescription(): the preferred language first, then
untagged values, then any language, with ties broken by sorting, so that the result
doesn't change with PYTHONHASHSEED (#53); regional variants of the preferred language
(en-US for en) come right after it, before untagged values (backlog #63)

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
:Regional a owl:Class ; rdfs:label "special purpose vehicle"@en-US, "fonds commun de placement"@fr-FR .
:RegionalOverUntagged a owl:Class ; rdfs:label "Colour"@en-GB, "Color" .
:TwoRegions a owl:Class ; rdfs:label "meters"@en-US, "metres"@en-GB, "metri"@it .
:ExactOverRegional a owl:Class ; rdfs:label "Sidewalk"@en-US, "Footpath"@en .
:PlainEnglish a owl:Class ; rdfs:label "Zebra"@en, "Aardvark"@fr .
:RegionalComments a owl:Class ; rdfs:comment "Une entité"@fr, "An entity"@en-US .
"""

EXPECTED_LABELS = {
	"l:Untagged": "Person",
	"l:PrefLabelEn": "Person",
	"l:TwoEnglish": "Agent",
	"l:OtherLanguages": "Persona",
	"l:NoLabel": "NoLabel",
	"l:Comments": "Comments",
	"l:Regional": "special purpose vehicle",
	"l:RegionalOverUntagged": "Colour",
	"l:TwoRegions": "metres",
	"l:ExactOverRegional": "Footpath",
	"l:PlainEnglish": "Zebra",
	"l:RegionalComments": "RegionalComments",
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


def test_label_regional_preferred_language():
	"""A preferred language with a region (en-US) takes a plain en label next, and tags
	are compared ignoring case (backlog #63)"""
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#PlainEnglish")
	assert str(c.bestLabel(prefLanguage="en-US")) == "Zebra"
	c = g.get_class(uri="http://example.org/l#Regional")
	assert str(c.bestLabel(prefLanguage="EN-us")) == "special purpose vehicle"
	c = g.get_class(uri="http://example.org/l#ExactOverRegional")
	assert str(c.bestLabel(prefLanguage="en-US")) == "Sidewalk"
	c = g.get_class(uri="http://example.org/l#TwoRegions")
	assert str(c.bestLabel(prefLanguage="en-US")) == "meters"


def test_label_no_qname():
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#NoLabel")
	assert c.bestLabel(qname_allowed=False) == ""


def test_description_order():
	"""Untagged comments are preferred to other languages, and joined in sorted order"""
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#Comments")
	assert str(c.bestDescription()) == "first - second"


def test_description_regional():
	"""An en-US comment is preferred to a French one (backlog #63)"""
	g = load(DATA)
	c = g.get_class(uri="http://example.org/l#RegionalComments")
	assert str(c.bestDescription()) == "An entity"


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
