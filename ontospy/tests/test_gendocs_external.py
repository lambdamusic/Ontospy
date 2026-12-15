# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
A class with no triples of its own, eg a superclass defined in another ontology, gets
a page in the multi-page html. Its Implementation panel must say so, rather than show
the Turtle of the page rendered before it, as it did when the render context leaked
from one page to the next (backlog #59).

$ pytest ontospy/tests/test_gendocs_external.py
"""

import glob
import os
import re

from .. import Ontospy
from ..gendocs.actions import build_visualization
from ..gendocs.CONFIG import VISUALIZATIONS_LIST

DATA = """
@prefix ex: <http://example.org/> .
@prefix other: <http://other.example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:Alpha a owl:Class ; rdfs:label "Alpha" ; rdfs:comment "MARKER-ALPHA" ;
    rdfs:subClassOf other:External .
ex:Beta a owl:Class ; rdfs:label "Beta" ; rdfs:comment "MARKER-BETA" ;
    rdfs:subClassOf other:External .
"""

HTML_MULTI = [n for n, v in enumerate(VISUALIZATIONS_LIST["Visualizations"]) if v["ID"] == "html-complex"][0]


def _implementation(folder, word):
	"""The Implementation panel of the class page whose file name contains word"""
	pages = [p for p in glob.glob(os.path.join(folder, "**", "class-*.html"), recursive=True) if word in os.path.basename(p)]
	assert len(pages) == 1, pages
	page = open(pages[0], encoding="utf-8").read()
	panel = re.search(r'implementation-panel">(.*?)</div>\s*</div>', page, re.S)
	assert panel, "no Implementation panel in " + pages[0]
	return panel.group(1)


def test_external_class_page_has_no_other_entity_code(tmp_path):
	g = Ontospy(data=DATA, rdf_format="turtle", verbose=False)
	external = [c for c in g.all_classes if str(c.uri) == "http://other.example.org/External"]
	assert external and not external[0].triples  # referred to, but not defined here

	build_visualization(g, HTML_MULTI, path=str(tmp_path))

	panel = _implementation(str(tmp_path), "external")
	assert "MARKER-ALPHA" not in panel and "MARKER-BETA" not in panel
	assert "No triples about this entity in the source" in panel

	# the classes that are defined still show their own Turtle
	assert "MARKER-ALPHA" in _implementation(str(tmp_path), "alpha")
	assert "MARKER-BETA" in _implementation(str(tmp_path), "beta")
