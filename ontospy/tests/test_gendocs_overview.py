# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The landing page and the Ontologies page of the multi-page html (backlog #62, #67): the
landing page (index.html) shows the graph's ontologies (one: its panel; several: a summary
linking to the Ontologies page), the entity hierarchy and the namespaces; ontologies.html,
for several ontologies, has a panel per ontology; statistics.html has the triples, the
entity types and the density chart.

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
	assert [(prop, str(v)) for prop, v, _ in ships.versions] == [("owl:versionInfo", "1.2")]
	# by namespace, and by rdfs:isDefinedBy, which wins over the namespace (Harbour is in ships#)
	assert names(ships.entities["classes"]) == ["Ship", "Tanker"]
	assert names(ships.entities["properties"]) == ["dockedAt"]
	assert names(ports.entities["classes"]) == ["Harbour", "Port"]
	assert allmodules.count == 0
	assert names(elsewhere["classes"]) == ["Vehicle"]


def test_landing_and_ontologies_pages(tmp_path):
	"""several ontologies: a summary on the landing page, the panels on the Ontologies page"""
	out = str(tmp_path)
	build_visualization(load(), HTML_MULTI, path=out)

	index = read(out, "index.html")
	assert "<h3>Home</h3>" in index
	assert '<h3 class="panel-title">Ontologies (3)</h3>' in index
	summary = re.search(r'<table class="table table-condensed ontologies-summary">(.*?)</table>', index, re.S).group(1)
	assert re.findall(r'<a href="ontologies.html#[^"]+"[^>]*>([^<]*)</a>', summary) == [
		"Ships", "Ports", "All modules", "Defined elsewhere"]
	assert 'class="panel panel-default ontology-panel"' not in index  # the panels: on the Ontologies page
	# two columns: the ontologies and the metrics, the namespaces beside them; then the hierarchy
	grid = re.search(r'<div class="row home-grid">\s*<div class="col-md-7">(.*?)<div class="col-md-5">(.*?)</div>\s*</div>', index, re.S)
	assert "Ontologies (3)" in grid.group(1) and ">Metrics<" in grid.group(1)
	assert "Namespaces (" in grid.group(2)
	assert index.index("Namespaces (") < index.index('id="chart-pack-classes"')
	assert index.count('class="row home-grid"') == 1  # the entities defined elsewhere: a row of the summary
	assert '<span class="label label-info"></span>' not in index  # no blank prefix badge

	# the navbar: an Ontologies tab, Statistics at the end
	ship_page = read(out, [f for f in os.listdir(out) if f.startswith("class-") and f.endswith("ship.html")][0])
	assert '<a href="ontologies.html">Ontologies</a>' in ship_page
	assert '<a href="statistics.html">Statistics</a>' in ship_page
	assert ship_page.index("entities-az.html") < ship_page.index('<a href="statistics.html">')

	onto = read(out, "ontologies.html")
	panels = re.findall(r'<div class="panel panel-default ontology-panel"[^>]*>\s*<div class="panel-heading">\s*(?:<button[^>]*>[^<]*</button>\s*)?<h3 class="panel-title">([^<]*)</h3>', onto)
	assert panels == ["Ships", "Ports", "All modules", "Defined elsewhere"]  # the largest first
	assert '<summary>Headers without entities (1)</summary>' in onto
	assert "2 classes, 1 property" in onto  # Ships

	# the summary table lists them all, in the panels' order, linked to the panels
	summary = re.search(r'<table class="table table-condensed ontologies-summary">(.*?)</table>', onto, re.S).group(1)
	assert re.findall(r'<a href="#[^"]+"[^>]*>([^<]*)</a>', summary) == ["Ships", "Ports", "All modules", "Defined elsewhere"]
	assert '<a href="#defined-elsewhere"' in summary and 'id="defined-elsewhere"' in onto
	# the rule for which ontology an entity belongs to: with the entities in none of them
	elsewhere_panel = onto[onto.index('id="defined-elsewhere"'):]
	assert 'title="An entity belongs to the ontology its rdfs:isDefinedBy names' in elsewhere_panel

	stats = read(out, "statistics.html")
	assert "<h3>Statistics</h3>" in stats and 'id="chart-bubble-classes"' in stats


SINGLE = """
@prefix : <http://example.org/ships#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://example.org/ships> a owl:Ontology .
:Ship a owl:Class ; rdfs:subClassOf <http://other.example.org/Vehicle> .
"""


def test_single_ontology_on_the_landing_page(tmp_path):
	"""one ontology: its panel and the entities defined elsewhere on the landing page, no
	summary; no Ontologies tab, and ontologies.html redirects to the landing page"""
	out = str(tmp_path)
	build_visualization(Ontospy(data=SINGLE, rdf_format="turtle", verbose=False), HTML_MULTI, path=out)
	index = read(out, "index.html")
	assert "ontologies-summary" not in index and '<h3 class="panel-title">Summary</h3>' not in index
	assert 'class="panel panel-default ontology-panel" id="ontology-' in index
	assert '<h3 class="panel-title">Ontology Metadata</h3>' in index and "<dt>URI</dt>" in index
	assert re.findall(r'<h5 class="meta-group">(\w+)</h5>', index) == ["Metadata", "Defines"]  # no groups: one heading, then Defines
	assert 'id="defined-elsewhere"' in index and 'title="An entity belongs' in index
	# two rows of two columns: the metadata and the namespaces, the entities defined
	# elsewhere and the metrics; then the hierarchy
	rows = index.split('<div class="row home-grid">')[1:]
	assert len(rows) == 2
	assert 'id="ontology-' in rows[0] and "Namespaces (" in rows[0]
	assert 'id="defined-elsewhere"' in rows[1] and ">Metrics<" in rows[1]
	assert index.index('id="ontology-') < index.index('id="chart-pack-classes"')
	assert 'href="ontologies.html"' not in index  # no tab
	assert 'http-equiv="refresh" content="0; url=index.html"' in read(out, "ontologies.html")


IMPORTS = """
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

<http://example.org/ships> a owl:Ontology ; dcterms:title "Ships" ;
    owl:imports <http://example.org/ports>, <http://elsewhere.example.org/units> ;
    owl:versionIRI <http://example.org/ships/2.0> ;
    dcterms:license <https://creativecommons.org/licenses/by/4.0/> ;
    dcterms:modified "2026-12-01" ;
    dcterms:creator "Ada", "Alan" ; dcterms:publisher <http://example.org/press> .
<http://example.org/ports> a owl:Ontology ; dcterms:title "Ports" .
<http://example.org/ships#Ship> a owl:Class .
"""


def test_imports_versions_metadata_and_source(tmp_path):
	"""an ontology's panel folds its entities, imports and versions (linked to their panel
	when in the graph, by URI or version IRI), credits and the rest of its metadata; a button shows
	its RDF source (backlog #67)"""
	g = Ontospy(data=IMPORTS + "<http://example.org/ports> owl:versionIRI <http://example.org/ports/3.0> .\n"
		"<http://example.org/ships> owl:imports <http://example.org/ports/3.0> .\n", rdf_format="turtle", verbose=False)
	infos = ontologies_info(g)[0]
	ships = [i for i in infos if i.title == "Ships"][0]
	ports = [i for i in infos if i.title == "Ports"][0]
	assert [(str(u), i.title if i else None) for u, i in ships.imports] == [
		("http://elsewhere.example.org/units", None), ("http://example.org/ports", "Ports"),
		("http://example.org/ports/3.0", "Ports")]
	assert [(prop, str(v), n.title if n else None) for prop, v, n in ships.versions] == [
		("owl:versionIRI", "http://example.org/ships/2.0", None)]  # its own: not linked
	assert [(p, [str(v) for v in vs]) for p, vs in ships.credits()] == [
		("dcterms:creator", ["Ada", "Alan"]), ("dcterms:publisher", ["http://example.org/press"])]
	folded = [prop for prop, _ in ships.metadata()]  # without the imports, versions, credits
	assert [p for p in folded if p.endswith(("imports", "versionIRI", "license", "modified", "creator", "publisher"))] == [
		"dcterms:license", "dcterms:modified"]

	out = str(tmp_path)
	build_visualization(g, HTML_MULTI, path=out)
	onto = read(out, "ontologies.html")
	# the metadata, visible, under sub-headings
	ships_panel = onto[onto.index('id="%s"' % ships.anchor):onto.index('id="%s"' % ports.anchor)]
	assert re.findall(r'<h5 class="meta-group">(\w+)</h5>', ships_panel) == ["Versions", "Credits", "Imports", "Other", "Defines"]
	assert re.findall(r'<h5 class="meta-group">(\w+)</h5>', onto[onto.index('id="%s"' % ports.anchor):]) == ["Versions", "Other", "Defines"]
	assert '<h3 class="panel-title">Ships</h3>' in onto  # headed by its title
	# an import: its URI, linked to its panel when in the graph
	assert '<a href="#%s" title="Ports">http://example.org/ports</a>' % ports.anchor in onto
	assert '<a href="http://elsewhere.example.org/units" target="_blank">' in onto
	assert "label-default\">version" not in onto  # no version badge: the versions are folded
	# the source, hidden, shown by a button in the panel's heading
	assert onto.count('class="btn btn-default btn-xs pull-right source-toggle"') == 2
	assert '<div class="ontology-source" hidden><div class="highlight">' in onto
	# the ontology panels cut at the same height, with a "Show all" link
	assert 'document.querySelectorAll(".ontology-panel")' in onto


def test_drawer_data():
	"""the drawer's data (backlog #68): the children's ids, the URI (0 when its qname
	expands to it), the label (0: none, 1: the qname's local name)"""
	from ..gendocs.viz.viz_html_multi import entity_info
	g = Ontospy(data=DATA + '''
		:Ship rdfs:label "Ship" . :Tanker rdfs:label "Oil tanker" .''', rdf_format="turtle", verbose=False)
	info = entity_info(g)
	by_name = {e[1].split(":")[-1]: (i, e) for kind in ("classes", "properties") for i, e in info[kind].items()}
	ship_id, ship = by_name["Ship"]
	tanker_id, tanker = by_name["Tanker"]
	assert ship[5] == [tanker_id] and tanker[4] == [ship_id]
	port = by_name["Port"][1]
	assert port[6] == 0  # its qname and the namespaces give the URI
	prefix, _, local = port[1].rpartition(":")
	assert info["namespaces"][prefix] + local == "http://example.org/ports#Port"
	# the default namespace: Ontospy names its prefix after the URI (ships:), so in full
	assert ship[6] == "http://example.org/ships#Ship"
	assert (ship[7], tanker[7], port[7]) == (1, "Oil tanker", 0)
	assert len(ship) == 8
