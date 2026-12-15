# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The remote sources behind `ontospy utils -d` and `ontospy lib --bootstrap` (backlog #54):
online directories and hardcoded URIs rot, so check they still answer. Marked `remote`
(see conftest.py), so not run in CI:

$ pytest ontospy/tests/test_discover_remote.py
"""

import pytest

from ..core import BOOTSTRAP_ONTOLOGIES
from ..core.ontospy import Ontospy
from ..core import actions


def test_lov_list():
	"""LOV's vocabulary list answers, with the fields `utils -d` shows."""
	r = actions.requests.get(actions.LOV_API + "list", timeout=60)
	r.raise_for_status()
	vocabs = r.json()
	assert len(vocabs) > 100
	assert all(v.get("uri") and v.get("nsp") and v.get("titles") for v in vocabs)


def test_lov_latest_file():
	"""LOV gives a downloadable copy of a vocabulary's latest version, and it loads."""
	url = actions._lov_latest_file("foaf")
	assert url and url.startswith("https://lov.linkeddata.es/")
	g = Ontospy(url, verbose=False)
	assert g.all_classes


def test_obo_registry():
	"""The OBO Foundry registry answers, with active ontologies that have a PURL (backlog #58)."""
	r = actions.requests.get(actions.OBO_REGISTRY, timeout=60)
	r.raise_for_status()
	active = [x for x in r.json()["ontologies"] if x.get("activity_status") == "active" and x.get("ontology_purl")]
	assert len(active) > 100
	assert all(x.get("id") for x in active)


def test_obo_size_and_load():
	"""A small OBO ontology: its size is reported uncompressed, and it loads."""
	url = actions.OBO_PURL + "pw.owl"
	size = actions._remote_size(url)
	assert size and size > 1024 * 1024  # about 5 MB; compressed it would be much less
	g = Ontospy(url, verbose=False)
	assert len(g.all_classes) > 1000


@pytest.mark.parametrize("uri", BOOTSTRAP_ONTOLOGIES)
def test_bootstrap_ontology_loads(uri):
	"""Each ontology `ontospy lib --bootstrap` imports still loads."""
	g = Ontospy(uri, verbose=False)
	assert g.all_classes or g.all_properties
