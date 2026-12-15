# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The Overview and the Ontologies page of the multi-page html (backlog #62): index.html is
the graph at a glance (it was the Statistics page), ontologies.html has a panel per
ontology with the entities it defines, and statistics.html redirects to the Overview.

$ pytest ontospy/tests/test_gendocs_overview.py
"""

import os
import re

from .. import Ontospy
from ..gendocs.actions import build_visualization
from ..gendocs.CONFIG import VISUALIZATIONS_LIST
from ..gendocs.viz.viz_html_multi import ontologies_info

DATA = """
@prefix : <http://example.org/ships#> .
@prefix ports: <http://example.org/ports#> .
@prefix other: <http://other.example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

<http://example.org/ships> a owl:Ontology ; dcterms:title "Ships" ; owl:versionInfo "1.2" .
<http://example.org/ports> a owl:Ontology ; rdfs:label "Ports" .
<http://example.org/all> a owl:Ontology ; dcterms:title "All modules" .

:Ship a owl:Class ; rdfs:subClassOf other:Vehicle .
:Tanker a owl:Class ; rdfs:subClassOf :Ship .
:dockedAt a owl:ObjectProperty ; rdfs:domain :Ship ; rdfs:range ports:Port .
ports:Port a owl:Class .
:Harbour a owl:Class ; rdfs:isDefinedBy <http://example.org/ports> .
"""

HTML_MULTI = [n for n, v in enumerate(VISUALIZATIONS_LIST["Visualizations"]) if v["ID"] == "html-complex"][0]


def load():
	return Ontospy(data=DATA, rdf_format="turtle", verbose=False)


def names(entities):
	"""the local names, sorted: Ontospy chooses the prefixes of the qnames"""
	return sorted(re.split(r"[#/]", str(e.uri))[-1] for e in entities)


def read(folder, name):
	return open(os.path.join(folder, name), encoding="utf-8").read()


def test_ontologies_info():
	infos, elsewhere = ontologies_info(load())
	by_title = {i.title: i for i in infos}
	assert sorted(by_title) == ["All modules", "Ports", "Ships"]
	ships, ports, allmodules = by_title["Ships"], by_title["Ports"], by_title["All modules"]
	assert ships.version == "1.2"
	# by namespace, and by rdfs:isDefinedBy, which wins over the namespace (Harbour is in ships#)
	assert names(ships.entities["classes"]) == ["Ship", "Tanker"]
	assert names(ships.entities["properties"]) == ["dockedAt"]
	assert names(ports.entities["classes"]) == ["Harbour", "Port"]
	assert allmodules.count == 0
	assert names(elsewhere["classes"]) == ["Vehicle"]


def test_overview_and_ontologies_pages(tmp_path):
	out = str(tmp_path)
	build_visualization(load(), HTML_MULTI, path=out)

	index = read(out, "index.html")
	assert "<h3>Overview</h3>" in index  # the numbers are in their own boxes
	assert "Ontologies (3)" in index and 'href="ontologies.html#' in index
	assert 'id="chart-pack-classes"' in index  # the charts of the former Statistics page
	assert '<span class="label label-info"></span>' not in index  # no blank prefix badge

	# the navbar: an Ontologies tab, no Statistics tab
	assert '<a href="ontologies.html">Ontologies</a>' in index
	ship_page = [f for f in os.listdir(out) if f.startswith("class-") and f.endswith("ship.html")][0]
	assert 'href="statistics.html"' not in read(out, ship_page)

	onto = read(out, "ontologies.html")
	panels = re.findall(r'<div class="panel panel-default ontology-panel"[^>]*>\s*<div class="panel-heading">\s*<h3 class="panel-title">([^<]*)</h3>', onto)
	assert panels == ["Ships", "Ports", "All modules", "Defined elsewhere"]  # the largest first
	assert '<summary>Headers without entities (1)</summary>' in onto
	assert "2 classes, 1 property" in onto  # Ships

	# the summary table lists them all, in the panels' order, linked to the panels
	summary = re.search(r'<table class="table table-condensed ontologies-summary">(.*?)</table>', onto, re.S).group(1)
	assert re.findall(r'<a href="#[^"]+"[^>]*>([^<]*)</a>', summary) == ["Ships", "Ports", "All modules", "Defined elsewhere"]
	assert '<a href="#defined-elsewhere"' in summary and 'id="defined-elsewhere"' in onto
	# the rule for which ontology an entity belongs to: with the entities in none of them
	elsewhere_panel = onto[onto.index('id="defined-elsewhere"'):]
	assert "Note: an entity belongs to the ontology its <code>rdfs:isDefinedBy</code> names" in elsewhere_panel
	assert "of them define entities" not in onto

	redirect = read(out, "statistics.html")
	assert 'http-equiv="refresh" content="0; url=index.html"' in redirect


SINGLE = """
@prefix : <http://example.org/ships#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/ships> a owl:Ontology .
:Ship a owl:Class ; rdfs:subClassOf <http://other.example.org/Vehicle> .
"""


def test_single_ontology_has_no_summaries(tmp_path):
	"""one ontology: no Ontologies panel on the Overview, no Summary on the Ontologies page
	(both would repeat its counts); its panel and the entities defined elsewhere stay"""
	out = str(tmp_path)
	build_visualization(Ontospy(data=SINGLE, rdf_format="turtle", verbose=False), HTML_MULTI, path=out)
	index = read(out, "index.html")
	assert "ontologies-summary" not in index and "Ontologies (1)" not in index
	onto = read(out, "ontologies.html")
	assert "ontologies-summary" not in onto and '<h3 class="panel-title">Summary</h3>' not in onto
	assert 'class="panel panel-default ontology-panel" id="ontology-' in onto
	assert 'id="defined-elsewhere"' in onto and "Note: an entity belongs" in onto
