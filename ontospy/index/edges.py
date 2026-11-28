# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The edges of an index (docs/index-spec.md §6.2), and the external entity rows their
objects need (§6.5).
"""

import rdflib

from .entities import split_iri

RDF = rdflib.RDF
RDFS = rdflib.RDFS
OWL = rdflib.OWL
SKOS = rdflib.namespace.SKOS

# predicates stored as asserted, subject -> object
EDGE_PREDICATES = (RDFS.subClassOf, OWL.equivalentClass, RDFS.subPropertyOf, OWL.inverseOf,
                   RDFS.domain, RDFS.range, RDF.type, SKOS.broader, SKOS.related,
                   SKOS.inScheme, SKOS.topConceptOf)

# predicates stored inverted: (asserted, stored)
INVERTED_PREDICATES = ((SKOS.narrower, SKOS.broader), (SKOS.hasTopConcept, SKOS.topConceptOf))

# the kind of an external object, by the edge that refers to it, in the order of the
# §6.5 table: the first row wins. None means the subject's property kind.
EXTERNAL_KINDS = (
    ((RDFS.subClassOf, OWL.equivalentClass, RDFS.domain, RDFS.range, RDF.type), "class"),
    ((RDFS.subPropertyOf, OWL.inverseOf), None),
    ((SKOS.broader, SKOS.related), "concept"),
    ((SKOS.inScheme, SKOS.topConceptOf), "concept_scheme"),
)

PROPERTY_KINDS = ("object_property", "datatype_property", "annotation_property", "property")


def collect_edges(graph, subjects):
    """The asserted edges of §6.2 whose subject is in subjects (a set of IRIs), as sorted
    (subject, predicate, object) IRI triples. Blank-node and literal objects, and so
    owl:unionOf domains, are skipped; self-loops are dropped."""
    edges = set()

    def add(s, p, obj):
        if isinstance(s, rdflib.URIRef) and isinstance(obj, rdflib.URIRef) \
                and str(s) in subjects and s != obj:
            edges.add((str(s), str(p), str(obj)))

    for p in EDGE_PREDICATES:
        for s, obj in graph.subject_objects(p):
            add(s, p, obj)
    for asserted, stored in INVERTED_PREDICATES:
        for s, obj in graph.subject_objects(asserted):
            add(obj, stored, s)
    return sorted(edges)


def collect_inferred_edges(properties, subjects):
    """The rdfs:domain and rdfs:range edges that the Ontospy properties inherit from their
    superproperties (domains_inferred, ranges_inferred), for the subjects in subjects, as
    sorted (subject, predicate, object) IRI triples. Blank-node objects and self-loops are
    dropped, as for the asserted edges."""
    edges = set()
    for prop in properties:
        s = prop.uri
        if str(s) not in subjects:
            continue
        for p, objects in ((RDFS.domain, prop.domains_inferred), (RDFS.range, prop.ranges_inferred)):
            for x in objects:
                if isinstance(x.uri, rdflib.URIRef) and x.uri != s:
                    edges.add((str(s), str(p), str(x.uri)))
    return sorted(edges)


def external_kind(predicates_and_subject_kinds):
    """The kind of an external object from the (predicate, subject kind) pairs of the
    edges that refer to it (§6.5)."""
    for rank, (predicates, kind) in enumerate(EXTERNAL_KINDS):
        matches = sorted(sk for p, sk in predicates_and_subject_kinds if p in predicates)
        if matches:
            if kind is not None:
                return kind
            props = [k for k in matches if k in PROPERTY_KINDS]
            return props[0] if props else "property"
    return "class"


def qname_for(iri, namespaces):
    """prefix:local for the longest namespace in namespaces ([(prefix, ns)]) that iri
    starts with, else the full IRI."""
    best = None
    for prefix, ns in sorted(namespaces):
        if iri.startswith(ns) and len(iri) > len(ns) and (best is None or len(ns) > len(best[1])):
            best = (prefix, ns)
    if best is None:
        return iri
    return "%s:%s" % (best[0], iri[len(best[1]):])


def external_rows(edges, kinds, namespaces):
    """Entity rows for the edge objects not in kinds ({iri: kind}), sorted by IRI: external,
    labelled with the local name, no snippet (§6.5)."""
    refs = {}
    for s, p, obj in edges:
        if obj not in kinds:
            refs.setdefault(obj, []).append((rdflib.URIRef(p), kinds[s]))
    namespaces = [(str(p), str(n)) for p, n in namespaces]
    rows = []
    for iri in sorted(refs):
        namespace, local_name = split_iri(iri)
        rows.append({
            "iri": iri,
            "kind": external_kind(refs[iri]),
            "qname": qname_for(iri, namespaces),
            "local_name": local_name,
            "namespace": namespace,
            "label": local_name or iri,
            "description": None,
            "defined_by": None,
            "deprecated": 0,
            "external": 1,
            "snippet": None,
        })
    return rows


def write_edges(db, edges, ids, inferred=0):
    db.executemany("INSERT INTO edges (subject_id, predicate, object_id, inferred) VALUES (?, ?, ?, ?)",
                   [(ids[s], p, ids[obj], inferred) for s, p, obj in edges])
