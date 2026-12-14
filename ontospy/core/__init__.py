# !/usr/bin/env python
#  -*- coding: UTF-8 -*-

from ..VERSION import __version__, VERSION

import logging
logging.basicConfig()

from configparser import ConfigParser
import sys, os
import pickle as cPickle

from .ontospy import Ontospy
from .utils import printDebug

# ===========
# ***
# TESTING FLAG : DISABLE CACHING SO TO FORCE RECONSTRUCTION OF GRAPH EACH TIME
# ***
# ===========

GLOBAL_DISABLE_CACHE = False

# ===========
#
# STATIC VARIABLES AND PATHS
#
# ===========

# python package installation
_dirname, _filename = os.path.split(os.path.abspath(__file__))

# local repository constants
ONTOSPY_LOCAL = os.path.join(os.path.expanduser('~'), '.ontospy')
ONTOSPY_LOCAL_CACHE = ONTOSPY_LOCAL + "/.cache/" + VERSION
ONTOSPY_LOCAL_CACHE_TOP = ONTOSPY_LOCAL + "/.cache/"

ONTOSPY_LIBRARY_DEFAULT = ONTOSPY_LOCAL + "/models/"

# checked 2026-12-14: each of these loads (backlog #54)
BOOTSTRAP_ONTOLOGIES = [
    "http://xmlns.com/foaf/spec/",
    # purl.org/dc/terms/ answers 403 to ontospy's request; the file it redirects to
    "https://www.dublincore.org/specifications/dublin-core/dcmi-terms/dublin_core_terms.ttl",
    "http://rdfs.org/sioc/ns#",
    "http://www.w3.org/2004/02/skos/core",
    # rdfs.org/ns/void# redirects to vocab.deri.ie, which no longer answers; LOV's copy
    "https://lov.linkeddata.es/dataset/lov/vocabs/void/versions/2011-03-06.n3",
    "http://purl.org/goodrelations/v1",
    "http://www.ontologydesignpatterns.org/ont/dul/DUL.owl",
    "http://www.ifomis.org/bfo/1.1",
    #  DEPRECATED
    # "http://topbraid.org/schema/schema.ttl",
    # "http://www.cidoc-crm.org/rdfs/cidoc_crm_v6.0-draft-2015January.rdfs",
    # "http://purl.uniprot.org/core/",
    # "http://purl.org/spar/cito/",
    # "http://ns.nature.com/terms/",
]

# sample endpoints
BOOTSTRAP_ENDPOINTS = [
    "http://dbpedia.org/sparql",
    "http://data.semanticweb.org/sparql",
    "http://linkedgeodata.org/sparql",
    "http://sparql.data.southampton.ac.uk/"
]
