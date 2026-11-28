# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Unit tests for the `ontospy index` command.

$ pytest ontospy/tests/test_index_cli.py

"""

import json

from click.testing import CliRunner

from ..cli import main_cli
from ..index import dump_index, dump_jsonl

TTL = '''
@prefix : <http://example.org/c#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:B a owl:Class ; rdfs:label "Bé"@en ; rdfs:subClassOf :A .
:A a owl:Class .
'''


def build(tmp_path, *args):
    src = tmp_path / "src.ttl"
    src.write_text(TTL, encoding="utf-8")
    res = CliRunner().invoke(main_cli, ["index", str(src), "--id", "c", "-o", str(tmp_path / "out")]
                             + list(args))
    assert res.exit_code == 0, res.output
    return res


def test_index_prints_only_the_path(tmp_path):
    res = build(tmp_path)
    path = tmp_path / "out" / "c.ontospy-sqlite"
    assert res.output.strip() == str(path)
    assert path.exists()


def test_index_options_reach_the_manifest(tmp_path):
    build(tmp_path, "--title", "T", "--version", "9", "--licence", "CC0",
          "--source-url", "http://example.org/src", "--namespace", "http://example.org/c#",
          "--namespace", "http://example.org/z#")
    manifest = json.loads((tmp_path / "out" / "c.manifest.json").read_text())
    assert manifest["title"] == "T"
    assert manifest["version"] == "9"
    assert manifest["licence"] == "CC0"
    assert manifest["source_url"] == "http://example.org/src"
    assert manifest["namespaces"] == ["http://example.org/c#", "http://example.org/z#"]


def test_dump_is_json_lines_of_the_dump(tmp_path):
    build(tmp_path)
    path = str(tmp_path / "out" / "c.ontospy-sqlite")
    res = CliRunner().invoke(main_cli, ["index", "--dump", path])
    assert res.exit_code == 0, res.output
    lines = res.output.strip().splitlines()
    assert lines == dump_jsonl(path)
    records = [json.loads(x) for x in lines]
    assert all(list(r)[0] == "table" for r in records)
    dump = dump_index(path)
    assert len(records) == sum(len(rows) for rows in dump.values())
    for table, rows in dump.items():
        assert [{k: v for k, v in r.items() if k != "table"} for r in records
                if r["table"] == table] == rows
    assert "Bé" in res.output  # not escaped


def test_missing_id_fails(tmp_path):
    src = tmp_path / "src.ttl"
    src.write_text(TTL)
    res = CliRunner().invoke(main_cli, ["index", str(src)])
    assert res.exit_code == 1


def test_missing_source_fails(tmp_path):
    res = CliRunner().invoke(main_cli, ["index", str(tmp_path / "nope.ttl"), "--id", "x",
                                        "-o", str(tmp_path)])
    assert res.exit_code == 1
    assert not (tmp_path / "x.ontospy-sqlite").exists()
