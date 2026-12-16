# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Navigation of the multi-page html (backlog #60): shapes in the sidebar, the shapes tree
page's breadcrumb, individual-*.html page names, and the root of the small tree on a
page without parents linking to its own kind's tree page.

$ pytest ontospy/tests/test_gendocs_navigation.py
"""

import json
import os
import re

from .. import Ontospy
from ..gendocs.actions import build_visualization
from ..gendocs.CONFIG import VISUALIZATIONS_LIST

DATA = """
@prefix ex: <http://example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ex:Ship a owl:Class .
ex:Victory a ex:Ship .
ex:Hull a skos:Concept .
ex:ShipShape a sh:NodeShape ; sh:targetClass ex:Ship .
"""

HTML_MULTI = [n for n, v in enumerate(VISUALIZATIONS_LIST["Visualizations"]) if v["ID"] == "html-complex"][0]


def build(tmp_path):
	g = Ontospy(data=DATA, rdf_format="turtle", verbose=False, hide_individuals=False)
	build_visualization(g, HTML_MULTI, path=str(tmp_path))
	return str(tmp_path)


def read(folder, name):
	return open(os.path.join(folder, name), encoding="utf-8").read()


def tree_root(html):
	"""The link at the root of the small tree at the top of an entity page"""
	tree = re.search(r'<div class="family-tree">(.*?)<div class="ft-stem">', html, re.S).group(1)
	return re.search(r'<a href="([^"]+)"', tree).group(1)


def test_navigation(tmp_path):
	out = build(tmp_path)
	files = os.listdir(out)

	sidebar = json.loads(read(out, "sidebar.js")[len("var SIDEBAR = "):].rstrip().rstrip(";"))
	assert [e[2] for e in sidebar["shapes"]] == ["shape-exshipshape"]
	assert 'data-section="shapes"' in read(out, "index.html")

	assert "individual-exvictory.html" in files
	assert not [f for f in files if f.startswith("entity-")]

	shapes_tree = read(out, "entities-tree-shapes.html")
	breadcrumb = re.search(r'<ol class="breadcrumb">(.*?)</ol>', shapes_tree, re.S).group(1)
	assert "Shapes" in breadcrumb and "Concepts" not in breadcrumb

	assert ">Concepts</a>" in read(out, "index.html")  # the navbar tab, no longer "SKOS"

	assert tree_root(read(out, "concept-exhull.html")) == "entities-tree-concepts.html"
	assert tree_root(read(out, "shape-exshipshape.html")) == "entities-tree-shapes.html"
	assert tree_root(read(out, "class-exship.html")) == "entities-tree-classes.html"
	assert tree_root(read(out, "individual-exvictory.html")) == "class-exship.html"


def test_family_tree_several_parents(tmp_path):
	"""backlog #43: the small tree shows each parent, the entity and each child once, in
	three rows; a long row shows its first 20 entries and a Show all link"""
	children = "\n".join("ex:C%02d rdfs:subClassOf ex:Person ." % i for i in range(30))
	data = """
@prefix ex: <http://example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:Agent a owl:Class . ex:Spatial a owl:Class . ex:Thing2 a owl:Class .
ex:Person a owl:Class ; rdfs:subClassOf ex:Agent, ex:Spatial, ex:Thing2 .
""" + children
	g = Ontospy(data=data, rdf_format="turtle", verbose=False)
	build_visualization(g, HTML_MULTI, path=str(tmp_path))
	html = read(str(tmp_path), "class-experson.html")
	tree = re.search(r'<div class="family-tree">(.*?)\n</div>', html, re.S).group(1)
	assert tree.count(">ex:Person<") == 1
	assert all(tree.count(">ex:%s<" % p) == 1 for p in ["Agent", "Spatial", "Thing2"])
	assert tree.count('class="ft-extra"') == 10 and "Show all 30" in tree
	assert 'width: 3000px' not in read(str(tmp_path), "static/custom/css/familytree.css")

