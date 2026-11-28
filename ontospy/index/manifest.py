# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The manifest values that come from the ontology itself (docs/index-spec.md §3).
"""

import collections

import rdflib

DCTERMS = rdflib.namespace.DCTERMS
DC = rdflib.namespace.DC

TITLE_PREDICATES = (DCTERMS.title, DC.title)
DESCRIPTION_PREDICATES = (DCTERMS.description, DC.description)


def best_literal(graph, subject, predicate, default_lang):
    """The subject's literal for predicate in default_lang, else one without a language,
    else the first in sorted order; or None."""
    values = sorted((v for v in graph.objects(subject, predicate) if isinstance(v, rdflib.Literal)),
                    key=lambda v: (v.language or "", str(v)))
    for lang in (default_lang, None):
        for v in values:
            if v.language == lang and str(v).strip():
                return str(v).strip()
    for v in values:
        if str(v).strip():
            return str(v).strip()
    return None


def header_value(headers, graph, predicates, fallback, default_lang):
    """The first header's (sorted by IRI) value for the first predicate that has one,
    else fallback(header) for the first header that gives one; or None."""
    for x in headers:
        for p in predicates:
            v = best_literal(graph, x.uri, p, default_lang)
            if v:
                return v
    for x in headers:
        v = str(fallback(x) or "").strip()
        if v:
            return v
    return None


def ontology_fields(headers, graph, default_lang):
    """{title, description, version} from the owl:Ontology headers, any of them None."""
    headers = sorted(headers, key=lambda x: str(x.uri))
    return {
        "title": header_value(headers, graph, TITLE_PREDICATES,
                              lambda x: x.bestLabel(default_lang, qname_allowed=False),
                              default_lang),
        "description": header_value(headers, graph, DESCRIPTION_PREDICATES,
                                    lambda x: x.bestDescription(), default_lang),
        "version": header_value(headers, graph, (rdflib.OWL.versionInfo,),
                                lambda x: None, default_lang),
    }


def default_namespaces(rows):
    """[the most common namespace among the rows], ties broken by sorting; or []."""
    tally = collections.Counter(r["namespace"] for r in rows if r["namespace"])
    if not tally:
        return []
    return [sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]]


def kind_counts(rows):
    """{kind: number of rows}, sorted by kind."""
    tally = collections.Counter(r["kind"] for r in rows)
    return {k: tally[k] for k in sorted(tally)}
