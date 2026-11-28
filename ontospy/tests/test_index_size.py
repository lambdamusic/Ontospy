# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Size check for `ontospy index`: the FIBO FND Parties index must stay under 1 MB once
gzip-compressed (data for ontospy-ios #6). Run with -s to see the raw and compressed sizes.

$ pytest ontospy/tests/test_index_size.py -s

"""

import gzip
import os

from ..index import build_index

HERE = os.path.dirname(os.path.abspath(__file__))
RDF = os.path.join(HERE, "rdf")

MAX_GZIP_BYTES = 1024 * 1024


def test_fibo_parties_index_size(tmp_path):
    path = build_index(
        [os.path.join(RDF, "fibo-fnd-parties-2026Q3.rdf")],
        str(tmp_path),
        id="fibo-fnd-parties",
        licence="MIT",
    )
    with open(path, "rb") as f:
        raw = f.read()
    compressed = len(gzip.compress(raw))
    print(
        "\nfibo-fnd-parties.ontospy-sqlite: %d bytes raw, %d bytes gzip-compressed"
        % (len(raw), compressed)
    )
    assert compressed < MAX_GZIP_BYTES
