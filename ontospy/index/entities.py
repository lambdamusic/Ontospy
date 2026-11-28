# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The entities of an index and their kinds (docs/index-spec.md §4, §5, §6.3).
"""

import rdflib
from rdflib.compare import to_canonical_graph

SKOS = rdflib.namespace.SKOS
OWL = rdflib.OWL


def collect_entities(o):
    """Return [(kind, entity)] for every entity Ontospy built, sorted by IRI. An IRI in
    several of Ontospy's lists gets the kind of the first one below (§4)."""
    object_props = {p.uri for p in o.all_properties_object}
    datatype_props = {p.uri for p in o.all_properties_datatype}
    annotation_props = {p.uri for p in o.all_properties_annotation}

    def property_kind(p):
        if p.uri in object_props:
            return "object_property"
        if p.uri in datatype_props:
            return "datatype_property"
        if p.uri in annotation_props:
            return "annotation_property"
        return "property"

    groups = [
        [("ontology", x) for x in o.all_ontologies],
        [("class", x) for x in o.all_classes],
        [(property_kind(x), x) for x in o.all_properties],
        [("concept", x) for x in o.all_skos_concepts],
        [("concept_scheme", x) for x in concept_schemes(o)],
        [("individual", x) for x in o.all_individuals],
    ]
    out = {}
    for group in groups:
        for kind, x in group:
            if isinstance(x.uri, rdflib.URIRef) and str(x.uri) not in out:
                out[str(x.uri)] = (kind, x)
    return [out[iri] for iri in sorted(out)]


def concept_schemes(o):
    """The skos:ConceptScheme instances, which Ontospy has no list for."""
    uris = sorted({s for s in o.rdflib_graph.subjects(rdflib.RDF.type, SKOS.ConceptScheme)
                   if isinstance(s, rdflib.URIRef)})
    return [x for x in (o.build_entity_from_uri(u) for u in uris) if x is not None]


# the namespaces whose IRIs are always external while base schemas are hidden (§6.5)
BASE_NAMESPACES = (str(rdflib.RDF), str(rdflib.RDFS), str(OWL), str(rdflib.XSD))


def is_external(x, graph, include_base_schemas=False):
    """True if the entity is external (§6.5): no triple in the graph has it as subject,
    or, while base schemas are hidden, its IRI is in the RDF, RDFS, OWL or XSD namespace."""
    iri = str(x.uri)
    if not include_base_schemas and iri.startswith(BASE_NAMESPACES):
        return True
    return (x.uri, None, None) not in graph


def split_iri(iri):
    """(namespace, local_name) for an IRI: the local name follows the last '#', else the
    last '/', else the last ':'. The namespace is the IRI minus the local name."""
    for sep in ("#", "/", ":"):
        if sep in iri:
            local = iri.rsplit(sep, 1)[1]
            return iri[:len(iri) - len(local)], local
    return "", iri


def entity_row(kind, x, default_lang):
    """The entities columns of §5 that come from the entity itself, as a dict."""
    iri = str(x.uri)
    namespace, local_name = split_iri(iri)
    label = str(x.bestLabel(default_lang) or "") or local_name or iri
    description = str(x.bestDescription() or "") or None
    defined_by = sorted(str(v) for v in x.getValuesForProperty(rdflib.RDFS.isDefinedBy))
    # "true"^^xsd:boolean, or a plain "true" as some vocabularies write it
    deprecated = any(str(v).lower() == "true" for v in x.getValuesForProperty(OWL.deprecated)
                     if isinstance(v, rdflib.Literal))
    return {
        "iri": iri,
        "kind": kind,
        "qname": x.qname or iri,
        "local_name": local_name,
        "namespace": namespace,
        "label": label,
        "description": description,
        "defined_by": defined_by[0] if defined_by else None,
        "deprecated": 1 if deprecated else 0,
        "external": 0,
        "snippet": snippet(x),
    }


def snippet(x):
    """The entity's Turtle, with the @prefix lines stripped (§6.4), or None if it has
    no triples. Only the leading block is stripped, so multi-line literals are kept.
    Serialised as rdf_source() does, but with canonical blank-node ids: the serializer
    orders objects by id, and the parser's ids change with the hash seed."""
    if not x.rdf_source(format="turtle"):
        return None
    g = rdflib.Graph()
    g.namespace_manager = x.rdflib_graph.namespace_manager
    for t in to_canonical_graph(x.rdflib_graph):
        g.add(t)
    s = g.serialize(format="turtle")
    if isinstance(s, bytes):
        s = s.decode("utf-8")
    lines = s.splitlines()
    while lines and (not lines[0].strip() or lines[0].startswith("@prefix")):
        lines.pop(0)
    return "\n".join(lines).strip() or None


ENTITY_COLUMNS = ("iri", "kind", "qname", "local_name", "namespace", "label", "description",
                  "defined_by", "deprecated", "external", "snippet")


def write_entities(db, rows):
    """Insert the rows and return {iri: id}."""
    sql = "INSERT INTO entities (%s) VALUES (%s)" % (
        ", ".join(ENTITY_COLUMNS), ", ".join("?" * len(ENTITY_COLUMNS)))
    ids = {}
    for row in rows:
        cur = db.execute(sql, [row[c] for c in ENTITY_COLUMNS])
        ids[row["iri"]] = cur.lastrowid
    return ids


LABEL_PREDICATES = (rdflib.RDFS.label, SKOS.prefLabel, SKOS.altLabel)


def label_rows(graph, ids):
    """The labels rows (§6.3): every rdfs:label, skos:prefLabel and skos:altLabel literal
    of the entities in ids ({iri: id}), as (entity_id, predicate, lang, text), sorted."""
    rows = set()
    for iri, entity_id in ids.items():
        for p in LABEL_PREDICATES:
            for v in graph.objects(rdflib.URIRef(iri), p):
                if isinstance(v, rdflib.Literal):
                    rows.add((entity_id, str(p), v.language or "", str(v)))
    return sorted(rows)


def write_labels(db, rows):
    db.executemany("INSERT INTO labels (entity_id, predicate, lang, text) VALUES (?, ?, ?, ?)",
                   rows)


def write_prefixes(db, namespaces):
    """The prefixes table (§5) from Ontospy's (prefix, namespace) bindings, which are
    those the graph uses. The first binding of a prefix wins, in sorted order."""
    seen = {}
    for prefix, ns in sorted((str(p), str(n)) for p, n in namespaces):
        seen.setdefault(prefix, ns)
    db.executemany("INSERT INTO prefixes (prefix, namespace) VALUES (?, ?)", sorted(seen.items()))
