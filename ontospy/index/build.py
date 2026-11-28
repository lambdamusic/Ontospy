# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Build an index (docs/index-spec.md v0.1) from one or more ontology files.
"""

import datetime
import json
import os
import sqlite3

from ..VERSION import __version__
from ..core.ontospy import Ontospy
from .entities import (collect_entities, is_external, entity_row, write_entities, label_rows,
                       write_labels, write_prefixes)
from .annotations import annotation_rows, write_annotations
from .edges import collect_edges, collect_inferred_edges, external_rows, write_edges
from .manifest import default_namespaces, kind_counts, ontology_fields
from .search import search_rows, write_search
from .schema import FORMAT_VERSION, check_fts5, create_schema, check_version, IndexFormatError

# manifest keys whose value is JSON, in the table and in read_manifest()
JSON_KEYS = ("source_files", "counts", "namespaces")


def build_index(sources, out_dir, id, title=None, version=None, licence=None, source_url=None,
                namespaces=None, include_base_schemas=False, producer="user", default_lang="en"):
    """Build <out_dir>/<id>.ontospy-sqlite and <out_dir>/<id>.manifest.json, and return the
    path of the first."""
    check_fts5()
    if isinstance(sources, str):
        sources = [sources]
    sources = [str(s) for s in sources]

    o = Ontospy(uri_or_path=sources, hide_base_schemas=not include_base_schemas,
                hide_individuals=False, pref_lang=default_lang, verbose=False)

    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "%s.ontospy-sqlite" % id)
    if os.path.exists(path):
        os.remove(path)

    db = sqlite3.connect(path)
    try:
        create_schema(db)
        # external entities are left to the edges that refer to them (§6.5)
        entities = [(kind, x) for kind, x in collect_entities(o)
                    if not is_external(x, o.rdflib_graph, include_base_schemas)]
        rows = [entity_row(kind, x, default_lang) for kind, x in entities]
        ids = write_entities(db, rows)
        write_prefixes(db, o.namespaces)
        labels = label_rows(o.rdflib_graph, ids)
        write_labels(db, labels)
        write_search(db, search_rows(rows, ids, labels))
        edges = collect_edges(o.rdflib_graph, set(ids))
        inferred = collect_inferred_edges(o.all_properties, set(ids))
        kinds = {r["iri"]: r["kind"] for r in rows}
        all_ids = dict(ids)
        all_ids.update(write_entities(db, external_rows(edges + inferred, kinds, o.namespaces)))
        write_edges(db, edges, all_ids)
        write_edges(db, inferred, all_ids, inferred=1)
        write_annotations(db, annotation_rows(o.rdflib_graph, ids, default_lang))
        header = ontology_fields([x for kind, x in entities if kind == "ontology"],
                                 o.rdflib_graph, default_lang)
        manifest = {
            "format_version": FORMAT_VERSION,
            "id": id,
            "title": title or header["title"] or id,
            "description": header["description"],
            "version": version or header["version"],
            "source_url": source_url,
            "licence": licence,
            "producer": "ontospy %s (%s)" % (__version__, producer),
            "build_date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source_files": source_names(sources),
            "counts": kind_counts(rows),
            "default_lang": default_lang,
            "namespaces": list(namespaces or []) or default_namespaces(rows),
        }
        manifest = {k: v for k, v in manifest.items() if v is not None}
        write_manifest(db, manifest)
        db.commit()
    finally:
        db.close()

    with open(os.path.join(out_dir, "%s.manifest.json" % id), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return path


def source_names(sources):
    """The sources as recorded in the manifest: URLs in full, local files by name only, so
    an index shared with others doesn't carry the paths of the machine it was built on"""
    return [str(s) if "://" in str(s) else os.path.basename(os.path.normpath(str(s)))
            for s in sources]


def write_manifest(db, manifest):
    db.executemany("INSERT INTO manifest (key, value) VALUES (?, ?)", [
        (k, json.dumps(v, ensure_ascii=False) if k in JSON_KEYS else str(v))
        for k, v in sorted(manifest.items())])


def read_manifest(path):
    """Return the manifest of the index at path as a dict, with the JSON values parsed.
    Raise IndexFormatError if its format_version can't be read (§2)."""
    path = str(path)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    try:
        rows = db.execute("SELECT key, value FROM manifest").fetchall()
    except sqlite3.DatabaseError as e:
        raise IndexFormatError("Not an Ontospy index: %s (%s)" % (path, e))
    finally:
        db.close()
    manifest = dict(rows)
    if "format_version" not in manifest:
        raise IndexFormatError("Not an Ontospy index, no format_version: %s" % path)
    check_version(manifest["format_version"])
    for k in JSON_KEYS:
        if k in manifest:
            manifest[k] = json.loads(manifest[k])
    return manifest
