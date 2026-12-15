# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Docs built from one source with no ontology header are titled with the file's name, not
its path: the path, with the builder's user name and folders, was in the <title> and the
navbar of every page (backlog #64).

$ pytest ontospy/tests/test_gendocs_title.py
"""

import glob
import os

from .. import Ontospy
from ..gendocs.actions import build_visualization
from ..gendocs.CONFIG import VISUALIZATIONS_LIST
from ..gendocs.viz_factory import source_title

DATA = """
@prefix ex: <http://example.org/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
ex:Alpha a owl:Class .
"""

HTML_MULTI = [n for n, v in enumerate(VISUALIZATIONS_LIST["Visualizations"]) if v["ID"] == "html-complex"][0]


def test_source_title():
	assert source_title("/home/someone/rdf/schemaorg-30.1.ttl") == "schemaorg-30.1.ttl"
	assert source_title("file:///home/someone/rdf/dcterms.ttl") == "dcterms.ttl"
	assert source_title("https://example.org/vocab.ttl") == "https://example.org/vocab.ttl"
	assert source_title("File: <file object>") == "File: <file object>"
	assert source_title("Graph: <http://example.org/g>") == "Graph: <http://example.org/g>"


def test_title_has_no_local_path(tmp_path):
	folder = tmp_path / "private-folder-name"
	folder.mkdir()
	src = folder / "vocab.ttl"
	src.write_text(DATA)
	g = Ontospy(str(src), verbose=False)
	assert not g.all_ontologies  # no header, so the title comes from the source

	out = tmp_path / "out"
	build_visualization(g, HTML_MULTI, path=str(out))

	pages = glob.glob(os.path.join(str(out), "**", "*.html"), recursive=True)
	assert pages
	for p in pages:
		html = open(p, encoding="utf-8").read()
		assert "private-folder-name" not in html, p
	assert "<title>Ontospy > vocab.ttl</title>" in open(os.path.join(str(out), "index.html"), encoding="utf-8").read()
