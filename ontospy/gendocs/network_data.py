# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The data of the network visualizations (backlog #28): the classes of the model (T-box)
and their instances (A-box) as one graph, with flat arrays of numbers for the edges, so
that it stays small enough for graphs with many thousands of instances.

Instances are read from the rdflib graph directly, not from `all_individuals`: gendocs
doesn't extract individuals by default, and building an entity per instance is slow on
large data.
"""

import rdflib
from rdflib import RDF, RDFS, OWL
from rdflib.namespace import SKOS, DCTERMS, FOAF

from ..core.utils import uri2niceString

# above this, instances are left out (evenly across the classes), and the page says so
MAX_NETWORK_INSTANCES = 250000

LABEL_PROPS = [RDFS.label, SKOS.prefLabel, DCTERMS.title, FOAF.name,
               rdflib.URIRef("http://schema.org/name"), rdflib.URIRef("https://schema.org/name")]


def _label(graph, uri, namespaces):
    for p in LABEL_PROPS:
        for o in graph.objects(uri, p):
            if isinstance(o, rdflib.Literal) and (not o.language or o.language.startswith("en")):
                return str(o)
    if isinstance(uri, rdflib.BNode):
        return "(blank node)"
    local = str(uri).rstrip("/#").replace("#", "/").rsplit("/", 1)[-1]
    return local or uri2niceString(uri, namespaces)


def build_network_data(g, max_instances=MAX_NETWORK_INSTANCES):
    """
    Returns a dict, written as JSON in the page:

    {"classes": [[panel id, label, qname], ...],        node i, for i < len(classes)
     "instances": [[label, URI or ""], ...],            node len(classes) + j
     "props": [[panel id or None, title, qname], ...],  the properties used by edges
     "sub": [child, parent, child, parent, ...],        rdfs:subClassOf, class -> class
     "type": [instance, class, ...],                    rdf:type, instance -> class
     "link": [subject, object, prop, ...],              instance -> instance, via a property
     "dr": [domain, range, prop, ...],                  a property's domain -> its range
     "instances_total": number of instances found, before max_instances}

    Edges refer to nodes by their position: classes first, then instances. A blank-node
    instance has "" for its URI.
    """
    graph = g.rdflib_graph
    namespaces = g.namespaces
    classes = list(g.all_classes)
    class_index = {c.uri: i for i, c in enumerate(classes)}
    n_classes = len(classes)

    not_instances = set(class_index)
    not_instances.update(p.uri for p in g.all_properties)
    not_instances.update(o.uri for o in g.all_ontologies)
    not_instances.update(s.uri for s in g.all_shapes)

    # instances, with their classes
    types = {}
    for c in classes:
        for s in graph.subjects(RDF.type, c.uri):
            if s not in not_instances:
                types.setdefault(s, []).append(class_index[c.uri])
    instances_total = len(types)
    instance_uris = sorted(types, key=lambda u: (isinstance(u, rdflib.BNode), str(u)))
    if max_instances is not None and instances_total > max_instances:
        step = instances_total / max_instances
        instance_uris = [instance_uris[int(k * step)] for k in range(max_instances)]
    instance_index = {u: n_classes + j for j, u in enumerate(instance_uris)}

    props, prop_index = [], {}
    onto_props = {p.uri: p for p in g.all_properties}

    def prop(uri):
        if uri not in prop_index:
            p = onto_props.get(uri)
            prop_index[uri] = len(props)
            if p:
                props.append([p.id, p.title, p.qname])
            else:
                qname = uri2niceString(uri, namespaces)
                props.append([None, qname, qname])
        return prop_index[uri]

    sub = []
    for i, c in enumerate(classes):
        for parent in c.parents():
            if parent.uri in class_index:
                sub += [i, class_index[parent.uri]]

    type_edges, link = [], []
    for u in instance_uris:
        n = instance_index[u]
        for ci in types[u]:
            type_edges += [n, ci]
        for p, o in graph.predicate_objects(u):
            if p != RDF.type and o in instance_index:
                link += [n, instance_index[o], prop(p)]

    dr = []
    for p in g.all_properties:
        domains = [x for x in p.domains if getattr(x, "uri", None) in class_index]
        ranges = [x for x in p.ranges if getattr(x, "uri", None) in class_index]
        for d in domains:
            for r in ranges:
                dr += [class_index[d.uri], class_index[r.uri], prop(p.uri)]

    return {
        "classes": [[c.id, c.bestLabel() or c.qname, c.qname] for c in classes],
        "instances": [[_label(graph, u, namespaces),
                       "" if isinstance(u, rdflib.BNode) else str(u)] for u in instance_uris],
        "props": props,
        "sub": sub,
        "type": type_edges,
        "link": link,
        "dr": dr,
        "instances_total": instances_total,
    }
