# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The normalised dump of an index (docs/index-spec.md §8).
"""

import json
import sqlite3

# the tables in the dump (every one but search), in schema order
TABLES = ("manifest", "prefixes", "entities", "labels", "edges", "annotations")

# id columns, and the key their IRI goes under in the dump
ID_COLUMNS = {"entity_id": "entity", "subject_id": "subject", "object_id": "object"}

# manifest values that differ between two builds of the same sources
BLANKED = ("build_date", "producer")


def dump_index(path):
    """Return the normalised dump of the index at path, as {table: [row dicts]}: every table
    but search, with ids replaced by IRIs, build_date and producer blanked, and the rows
    sorted (entities by IRI, the others by every column)."""
    db = sqlite3.connect("file:%s?mode=ro" % str(path), uri=True)
    try:
        iris = dict(db.execute("SELECT id, iri FROM entities"))
        dump = {}
        for table in TABLES:
            cursor = db.execute("SELECT * FROM %s" % table)
            columns = [c[0] for c in cursor.description]
            rows = []
            for values in cursor:
                row = {}
                for column, value in zip(columns, values):
                    if table == "entities" and column == "id":
                        continue
                    if column in ID_COLUMNS:
                        row[ID_COLUMNS[column]] = iris[value]
                    else:
                        row[column] = value
                if table == "manifest" and row["key"] in BLANKED:
                    row["value"] = ""
                rows.append(row)
            if table == "entities":
                rows.sort(key=lambda r: r["iri"])
            else:
                rows.sort(key=sort_key)
            dump[table] = rows
    finally:
        db.close()
    return dump


def dump_jsonl(path):
    """Return the dump of the index at path as JSON Lines, one row per line, each with a
    "table" key first, the tables in schema order (the format of `ontospy index --dump`)."""
    dump = dump_index(path)
    lines = []
    for table in TABLES:
        for row in dump[table]:
            record = {"table": table}
            record.update(row)
            lines.append(json.dumps(record, ensure_ascii=False))
    return lines


def sort_key(row):
    """Sort by every column, in order, with NULLs first."""
    return tuple((v is not None, v if v is not None else "") for v in row.values())
