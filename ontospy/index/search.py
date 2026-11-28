# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
The search table of an index (docs/index-spec.md §6.7).
"""

import re

# a word boundary inside a local name: _ or -, or a camelCase hump
SPLIT_RE = re.compile(r"[_\-]+|(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def split_words(local_name):
    """The local name split on camelCase, _ and - (SpatialThing -> "Spatial Thing")."""
    return " ".join(w for w in SPLIT_RE.split(local_name or "") if w)


def search_rows(rows, ids, labels):
    """The search rows for the entity rows (dicts, non-external) with their ids ({iri: id})
    and labels rows ((entity_id, predicate, lang, text)), as (rowid, label, other_labels,
    qname, words, description), sorted by rowid. other_labels holds every label text other
    than the best label, once each, sorted."""
    texts = {}
    for entity_id, _, _, text in labels:
        texts.setdefault(entity_id, set()).add(text)
    out = []
    for row in rows:
        entity_id = ids[row["iri"]]
        others = sorted(t for t in texts.get(entity_id, ()) if t != row["label"])
        out.append((entity_id, row["label"], " ".join(others), row["qname"],
                    split_words(row["local_name"]), row["description"] or ""))
    return sorted(out)


def write_search(db, rows):
    db.executemany("INSERT INTO search (rowid, label, other_labels, qname, words, description) "
                   "VALUES (?, ?, ?, ?, ?, ?)", rows)
