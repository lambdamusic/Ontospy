# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The index's SQLite schema: the DDL of docs/index-spec.md §5, verbatim.
"""

import sqlite3

FORMAT_VERSION = "0.1"

DDL = """
CREATE TABLE manifest (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE prefixes (
  prefix    TEXT PRIMARY KEY,          -- '' for the default namespace
  namespace TEXT NOT NULL
);

CREATE TABLE entities (
  id          INTEGER PRIMARY KEY,     -- rowid, also the FTS rowid
  iri         TEXT NOT NULL UNIQUE,    -- exact, case-sensitive (see #40)
  kind        TEXT NOT NULL,           -- §4
  qname       TEXT NOT NULL,           -- e.g. foaf:Person; the full IRI if no prefix fits
  local_name  TEXT NOT NULL,
  namespace   TEXT NOT NULL,           -- the IRI minus local_name
  label       TEXT NOT NULL,           -- best label (§6.3), never empty
  description TEXT,                    -- best description (§6.3)
  defined_by  TEXT,                    -- rdfs:isDefinedBy, if any (e.g. the FIBO module)
  deprecated  INTEGER NOT NULL DEFAULT 0,  -- owl:deprecated true
  external    INTEGER NOT NULL DEFAULT 0,  -- 1 = referred to but not defined (§6.5)
  snippet     TEXT                     -- Turtle (§6.4); NULL for external entities
);
CREATE INDEX entities_kind ON entities(kind, label);

CREATE TABLE labels (
  entity_id INTEGER NOT NULL REFERENCES entities(id),
  predicate TEXT NOT NULL,             -- rdfs:label, skos:prefLabel, skos:altLabel (full IRIs)
  lang      TEXT NOT NULL DEFAULT '',  -- '' when untagged
  text      TEXT NOT NULL
);
CREATE INDEX labels_entity ON labels(entity_id);

CREATE TABLE edges (
  subject_id INTEGER NOT NULL REFERENCES entities(id),
  predicate  TEXT NOT NULL,            -- full IRI, one of §6.2
  object_id  INTEGER NOT NULL REFERENCES entities(id),
  inferred   INTEGER NOT NULL DEFAULT 0  -- 1 = not asserted, e.g. domain inherited from a superproperty
);
CREATE INDEX edges_subject ON edges(subject_id, predicate);
CREATE INDEX edges_object  ON edges(object_id, predicate);

CREATE TABLE annotations (
  entity_id INTEGER NOT NULL REFERENCES entities(id),
  predicate TEXT NOT NULL,             -- full IRI
  value     TEXT NOT NULL,             -- literal text, or an IRI
  is_iri    INTEGER NOT NULL DEFAULT 0,
  lang      TEXT NOT NULL DEFAULT '',
  datatype  TEXT                       -- for typed literals
);
CREATE INDEX annotations_entity ON annotations(entity_id);

CREATE VIRTUAL TABLE search USING fts5(
  label, other_labels, qname, words, description,
  content='',                          -- contentless: rowid = entities.id
  tokenize='unicode61 remove_diacritics 2',
  prefix='2 3'
);
"""


class IndexFormatError(Exception):
    """An index this version of Ontospy can't read or write."""


def check_fts5():
    """Fail with a clear message if this Python's sqlite3 was built without FTS5."""
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE probe USING fts5(x)")
    except sqlite3.OperationalError:
        raise IndexFormatError(
            "This Python's sqlite3 (SQLite %s) has no FTS5 support, which the index format needs. "
            "Use a Python built against an SQLite with FTS5 enabled." % sqlite3.sqlite_version)
    finally:
        db.close()


def create_schema(db):
    db.executescript(DDL)


def check_version(version):
    """Raise IndexFormatError for a format_version a reader of FORMAT_VERSION can't read (§2)."""
    try:
        major, minor = [int(x) for x in str(version).split(".")]
        known_major, known_minor = [int(x) for x in FORMAT_VERSION.split(".")]
    except ValueError:
        raise IndexFormatError("Malformed index format_version: %r" % (version,))
    if major != known_major or (major == 0 and minor > known_minor):
        raise IndexFormatError(
            "Index format %s is not supported: this version of Ontospy reads format %s."
            % (version, FORMAT_VERSION))
