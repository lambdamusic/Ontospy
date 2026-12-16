# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Entities marked owl:deprecated true are marked as such in the multi-page html (backlog
#61): a tag on their page, struck through in the trees, the A-Z page, the sidebar, the
small tree at the top of the pages that link to them, and the panels of other entities'
pages (superclasses, SHACL targets, the Usage tables).

$ pytest ontospy/tests/test_gendocs_deprecated.py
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
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ex:Vessel a owl:Class .
ex:OldShip a owl:Class ; rdfs:subClassOf ex:Vessel ; owl:deprecated "true"^^xsd:boolean .
ex:Ship a owl:Class ; rdfs:subClassOf ex:Vessel ; owl:deprecated false .
ex:oldName a owl:DatatypeProperty ; owl:deprecated "true" ; rdfs:domain ex:Vessel .
ex:Dinghy a owl:Class ; rdfs:subClassOf ex:OldShip .
ex:OldShipShape a sh:NodeShape ; sh:targetClass ex:OldShip .
"""

HTML_MULTI = [n for n, v in enumerate(VISUALIZATIONS_LIST["Visualizations"]) if v["ID"] == "html-complex"][0]


def read(folder, name):
	return open(os.path.join(folder, name), encoding="utf-8").read()


def test_deprecated_property():
	g = Ontospy(data=DATA, rdf_format="turtle", verbose=False)
	deprecated = {e.qname for e in g.all_classes + g.all_properties if e.deprecated}
	assert deprecated == {"ex:OldShip", "ex:oldName"}


def test_deprecated_marked_in_html(tmp_path):
	g = Ontospy(data=DATA, rdf_format="turtle", verbose=False)
	out = str(tmp_path)
	build_visualization(g, HTML_MULTI, path=out)

	tag = 'title="owl:deprecated">deprecated</small>'
	assert tag in read(out, "class-exoldship.html")
	assert tag in read(out, "prop-exoldname.html")
	assert tag not in read(out, "class-exship.html")

	assert 'class="deprecated" title="deprecated">ex:OldShip</a>' in read(out, "entities-az.html")
	assert 'class="treelinks deprecated" href="class-exoldship.html"' in read(out, "entities-tree-classes.html")
	assert 'class="treelinks" href="class-exship.html"' in read(out, "entities-tree-classes.html")

	# Vessel's page lists OldShip among its children, struck through
	assert re.search(r'<a href="class-exoldship.html" class="deprecated"', read(out, "class-exvessel.html"))

	sidebar = json.loads(read(out, "sidebar.js")[len("var SIDEBAR = "):].rstrip().rstrip(";"))
	ids = {e[0]: e[2] for section in ("classes", "properties") for e in sidebar[section]}
	assert sorted(ids[i] for i in sidebar["deprecated"]) == ["class-exoldship", "prop-exoldname"]

	# the panels of other pages: Dinghy's superclasses, the shape's target, the Usage tables
	assert '<a href="class-exoldship.html" class="deprecated" title="http://example.org/OldShip">' in read(out, "class-exdinghy.html")
	assert re.search(r'href="class-exoldship.html" class="rdfclass deprecated"', read(out, "shape-exoldshipshape.html"))
	usage = json.loads(read(out, "usage.js")[len("var USAGE = "):].rstrip().rstrip(";"))
	assert usage["deprecated"] == ["prop-exoldname"]


def test_charts_leave_out_deprecated():
	"""the Overview's charts leave the deprecated entities out (backlog #66); their
	subclasses take their place, under the deprecated one's parent"""
	from ..gendocs.viz.viz_html_multi import entity_info, statistics_charts
	g = Ontospy(data=DATA, rdf_format="turtle", verbose=False)
	charts = {key: (bubble, pack) for key, _, bubble, pack, _ in statistics_charts(g)}
	assert "properties" not in charts  # its only property is deprecated
	bubble, pack = charts["classes"]
	for tree in (bubble, pack):
		names = json.dumps(tree)
		assert "OldShip" not in names and "Dinghy" in names
	vessel = [d for d in pack["children"] if d["name"].endswith("Vessel")][0]
	assert sorted(c["name"].split(":")[-1] for c in vessel["children"]) == ["Dinghy", "Ship"]

	# the drawer still knows them, to strike them through
	info = entity_info(g)
	old = [i for i, e in info["classes"].items() if e[0].endswith("OldShip")][0]
	assert old in info["deprecated"]


def test_drawer_full_description(tmp_path):
	"""the drawer shows the whole description, with its line breaks (backlog #66)"""
	from ..gendocs.viz.viz_html_multi import entity_info
	long = "word " * 200
	data = DATA + '\nex:Vessel rdfs:comment """%s\n\nSecond paragraph.""" .\n' % long
	info = entity_info(Ontospy(data=data, rdf_format="turtle", verbose=False))
	vessel = [e for e in info["classes"].values() if e[0].endswith("Vessel")][0]
	assert vessel[3] == long.strip() + "\n\nSecond paragraph."
