# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Ontospy indexes: self-contained SQLite files in the format of docs/index-spec.md (backlog #51).
"""

from .schema import FORMAT_VERSION, IndexFormatError
from .build import build_index, read_manifest
from .dump import dump_index, dump_jsonl
