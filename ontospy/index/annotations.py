# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The annotations of an index (docs/index-spec.md §6.6).
"""

import rdflib

from ..core.utils import stringsByLanguage
from .edges import EDGE_PREDICATES, INVERTED_PREDICATES
from .entities import LABEL_PREDICATES

# the predicates bestDescription() tries, in its order (§6.3)
DESCRIPTION_PREDICATES = (rdflib.RDFS.comment, rdflib.namespace.DCTERMS.description,
                          rdflib.namespace.DC.description, rdflib.namespace.SKOS.definition)

# §6.2 predicates with an IRI object are edges, or dropped as self-loops
EDGE_LIKE = set(EDGE_PREDICATES) | {asserted for asserted, _ in INVERTED_PREDICATES}


def description_source(graph, s, default_lang):
    """The (predicate, objects) that bestDescription() takes the description from, or
    (None, set())."""
    for p in DESCRIPTION_PREDICATES:
        values = list(graph.objects(s, p))
        if values:
            if len(values) == 1:
                return p, set(values)
            return p, set(stringsByLanguage(values, default_lang))
    return None, set()


def annotation_rows(graph, ids, default_lang):
    """The annotations rows (§6.6) of the entities in ids ({iri: id}): every triple with
    the entity as subject and a literal or IRI object that isn't a label, an edge or the
    description's source, as (entity_id, predicate, value, is_iri, lang, datatype), sorted."""
    rows = set()
    for iri, entity_id in ids.items():
        s = rdflib.URIRef(iri)
        desc_p, desc_objects = description_source(graph, s, default_lang)
        for p, v in graph.predicate_objects(s):
            if isinstance(v, rdflib.Literal):
                if p in LABEL_PREDICATES or (p == desc_p and v in desc_objects):
                    continue
                rows.add((entity_id, str(p), str(v), 0, v.language or "",
                          str(v.datatype) if v.datatype else None))
            elif isinstance(v, rdflib.URIRef):
                if p in EDGE_LIKE or (p == desc_p and v in desc_objects):
                    continue
                rows.add((entity_id, str(p), str(v), 1, "", None))
    return sorted(rows, key=lambda r: tuple("" if x is None else x for x in r))


def write_annotations(db, rows):
    db.executemany("INSERT INTO annotations (entity_id, predicate, value, is_iri, lang, datatype) "
                   "VALUES (?, ?, ?, ?, ?, ?)", rows)
