# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Golden-file tests for `ontospy index` (docs/index-spec.md §8): the dumps of the FOAF, SKOS
and FIBO Parties indexes, as JSON Lines in the format of `ontospy index --dump`, compared
with ontospy/tests/golden/index/<id>.jsonl.

The golden files record what the code does, not what is right. To regenerate them, delete
them and run this test twice: the first run writes each missing file and fails, the second
passes.

$ pytest ontospy/tests/test_index_golden.py

"""

import json
import os

import pytest

from ..index import build_index, dump_jsonl

HERE = os.path.dirname(os.path.abspath(__file__))
RDF = os.path.join(HERE, "rdf")
GOLDEN = os.path.join(HERE, "golden", "index")

# id, source, build_index options (as in test_index.py)
INDEXES = [
    ("foaf", "foaf.rdf", {}),
    ("skos", "skos-core.rdf", {}),
    ("fibo-fnd-parties", "fibo-fnd-parties-2026Q3.rdf", {"licence": "MIT"}),
]


def golden_lines(path):
    """The dump as JSON Lines, with source_files reduced to file names, so the golden
    files don't depend on where the repo is checked out."""
    lines = []
    for line in dump_jsonl(path):
        record = json.loads(line)
        if record["table"] == "manifest" and record["key"] == "source_files":
            names = [os.path.basename(f) for f in json.loads(record["value"])]
            record["value"] = json.dumps(names)
            line = json.dumps(record, ensure_ascii=False)
        lines.append(line)
    return lines


@pytest.mark.parametrize("id, source, options", INDEXES, ids=[i[0] for i in INDEXES])
def test_index_golden(tmp_path, id, source, options):
    path = build_index([os.path.join(RDF, source)], str(tmp_path), id=id, **options)
    lines = golden_lines(path)
    golden = os.path.join(GOLDEN, "%s.jsonl" % id)
    if not os.path.exists(golden):
        os.makedirs(GOLDEN, exist_ok=True)
        with open(golden, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        pytest.fail("golden file %s was missing and has been written; run the test again" % golden)
    with open(golden, encoding="utf-8") as f:
        expected = f.read().splitlines()
    assert lines == expected
