# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
Acceptance tests for `ontospy index` (backlog #51), against the index format spec,
docs/index-spec.md (v0.1). The facts asserted here were checked by hand against the
fixtures: FOAF, SKOS core, FIBO FND Parties (release 2026Q3), and small inline graphs.

These tests are the pass/fail signal of the exporter's Ralph loop (ralph/exporter/):
don't weaken them to make them pass. If one is wrong, say so under "Raised".

Run like this:

$ pytest ontospy/tests/test_index.py

"""

import json
import os
import sqlite3
import subprocess
import sys

import pytest

from ..index import build_index, read_manifest, dump_index, IndexFormatError

RDF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rdf")
FOAF = os.path.join(RDF, "foaf.rdf")
SKOS_CORE = os.path.join(RDF, "skos-core.rdf")
FIBO_PARTIES = os.path.join(RDF, "fibo-fnd-parties-2026Q3.rdf")

RDFS_SUBCLASSOF = "http://www.w3.org/2000/01/rdf-schema#subClassOf"
RDFS_SUBPROPERTYOF = "http://www.w3.org/2000/01/rdf-schema#subPropertyOf"
RDFS_DOMAIN = "http://www.w3.org/2000/01/rdf-schema#domain"
RDFS_RANGE = "http://www.w3.org/2000/01/rdf-schema#range"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
OWL_INVERSEOF = "http://www.w3.org/2002/07/owl#inverseOf"
SKOS_BROADER = "http://www.w3.org/2004/02/skos/core#broader"
SKOS_RELATED = "http://www.w3.org/2004/02/skos/core#related"
SKOS_TOPCONCEPTOF = "http://www.w3.org/2004/02/skos/core#topConceptOf"

FOAF_NS = "http://xmlns.com/foaf/0.1/"
GEO_NS = "http://www.w3.org/2003/01/geo/wgs84_pos#"
SKOS_NS = "http://www.w3.org/2004/02/skos/core#"
PTY = "https://spec.edmcouncil.org/fibo/ontology/FND/Parties/Parties/"

CONCEPTS_TTL = """
@prefix : <http://example.org/c#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
: a owl:Ontology ; rdfs:label "Concepts test" .
:S a skos:ConceptScheme ; skos:prefLabel "Scheme"@en ; skos:hasTopConcept :E .
:A a skos:Concept ; skos:prefLabel "Alpha"@en ; skos:topConceptOf :S ; skos:inScheme :S .
:B a skos:Concept ; skos:prefLabel "Beta"@en ; skos:broader :A ; skos:related :C .
:C a skos:Concept ; skos:prefLabel "Gamma"@en ; skos:broader :X .
:A skos:narrower :D .
:D a skos:Concept ; skos:prefLabel "Delta"@en .
:E a skos:Concept ; skos:prefLabel "Epsilon"@en .
:Cls a owl:Class ; rdfs:label "Thing class" .
:ind1 a :Cls ; rdfs:label "first individual" .
"""

BASE_TTL = """
@prefix : <http://example.org/b#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
owl:Thing rdfs:label "Thing" .
:A a owl:Class ; rdfs:subClassOf owl:Thing .
"""

# the reader queries of spec §7

ROOTS_SQL = """
SELECT e.iri FROM entities e
WHERE e.kind = :kind AND e.external = 0
  AND NOT EXISTS (
    SELECT 1 FROM edges x JOIN entities p ON p.id = x.object_id
    WHERE x.subject_id = e.id AND x.predicate = :pred AND p.external = 0)
"""

SEARCH_SQL = """
SELECT e.iri, CASE
    WHEN lower(e.label) = lower(:q) OR lower(e.local_name) = lower(:q) THEN 0
    WHEN lower(e.label) LIKE lower(:q) || '%' THEN 1
    WHEN EXISTS (SELECT 1 FROM labels l WHERE l.entity_id = e.id
                 AND lower(l.text) LIKE '%' || lower(:q) || '%') THEN 2
    ELSE 3 END AS tier
FROM search s JOIN entities e ON e.id = s.rowid
WHERE search MATCH :fts
ORDER BY tier, length(e.label), bm25(search, 10.0, 5.0, 5.0, 3.0, 1.0)
LIMIT 50
"""

INDIVIDUALS_BY_CLASS_SQL = """
SELECT c.iri, i.iri FROM edges x
JOIN entities i ON i.id = x.subject_id
JOIN entities c ON c.id = x.object_id
WHERE x.predicate = :type AND i.kind = 'individual'
"""


# helpers

def connect(path):
	db = sqlite3.connect(str(path))
	db.row_factory = sqlite3.Row
	return db


def entity(db, iri):
	row = db.execute("SELECT * FROM entities WHERE iri = ?", (iri,)).fetchone()
	assert row is not None, "no entity row for %s" % iri
	return row


def objects(db, iri, predicate):
	return {r[0] for r in db.execute(
		"SELECT o.iri FROM edges x JOIN entities s ON s.id = x.subject_id "
		"JOIN entities o ON o.id = x.object_id WHERE s.iri = ? AND x.predicate = ?",
		(iri, predicate))}


def roots(db, kind, predicate):
	return {r[0] for r in db.execute(ROOTS_SQL, {"kind": kind, "pred": predicate})}


def search(db, q):
	fts = '"' + q.replace('"', '""') + '"*'
	return [(r[0], r[1]) for r in db.execute(SEARCH_SQL, {"q": q, "fts": fts})]


def write(tmp_path, name, text):
	p = tmp_path / name
	p.write_text(text)
	return str(p)


# fixtures: each index is built once per module

@pytest.fixture(scope="module")
def foaf(tmp_path_factory):
	out = tmp_path_factory.mktemp("foaf")
	return build_index([FOAF], str(out), id="foaf")


@pytest.fixture(scope="module")
def skos(tmp_path_factory):
	out = tmp_path_factory.mktemp("skos")
	return build_index([SKOS_CORE], str(out), id="skos")


@pytest.fixture(scope="module")
def fibo(tmp_path_factory):
	out = tmp_path_factory.mktemp("fibo")
	return build_index([FIBO_PARTIES], str(out), id="fibo-fnd-parties", licence="MIT")


@pytest.fixture(scope="module")
def concepts(tmp_path_factory):
	out = tmp_path_factory.mktemp("concepts")
	src = out / "concepts.ttl"
	src.write_text(CONCEPTS_TTL)
	return build_index([str(src)], str(out), id="concepts")


# §1, §3: the file and the manifest

def test_file_names(foaf):
	assert os.path.basename(str(foaf)) == "foaf.ontospy-sqlite"
	side = os.path.join(os.path.dirname(str(foaf)), "foaf.manifest.json")
	assert os.path.exists(side)
	with open(side) as f:
		assert json.load(f)["format_version"] == "0.1"


def test_manifest(foaf):
	m = read_manifest(str(foaf))
	assert m["format_version"] == "0.1"
	assert m["id"] == "foaf"
	assert m["title"] == "Friend of a Friend (FOAF) vocabulary"  # from dc:title
	assert m["producer"].startswith("ontospy ") and m["producer"].endswith("(user)")
	assert m["default_lang"] == "en"
	assert [os.path.basename(x) for x in m["source_files"]] == ["foaf.rdf"]
	assert m["namespaces"] == [FOAF_NS]
	assert m["build_date"].endswith("Z")


def test_manifest_counts(foaf):
	counts = read_manifest(str(foaf))["counts"]
	assert counts["class"] == 16
	assert counts["object_property"] == 34
	assert counts["datatype_property"] == 27
	assert counts["annotation_property"] == 7
	assert counts.get("property", 0) == 0


def test_manifest_title_from_header_label(fibo):
	m = read_manifest(str(fibo))
	assert m["title"] == "Parties Ontology"
	assert m["licence"] == "MIT"
	assert m["namespaces"] == [PTY]


def test_manifest_default_namespace(skos):
	"""The most common namespace of the defined entities, not the header's IRI (…/skos/core)"""
	assert read_manifest(str(skos))["namespaces"] == [SKOS_NS]


def test_manifest_table_matches_json(foaf):
	db = connect(foaf)
	rows = dict(db.execute("SELECT key, value FROM manifest").fetchall())
	assert rows["format_version"] == "0.1"
	assert json.loads(rows["counts"]) == read_manifest(str(foaf))["counts"]


# §2: versioning

@pytest.mark.parametrize("version,ok", [("0.1", True), ("0.2", False), ("1.0", False), ("1.1", False)])
def test_format_version_refused(foaf, tmp_path, version, ok):
	copy = tmp_path / "copy.ontospy-sqlite"
	copy.write_bytes(open(str(foaf), "rb").read())
	db = sqlite3.connect(str(copy))
	db.execute("UPDATE manifest SET value = ? WHERE key = 'format_version'", (version,))
	db.commit()
	db.close()
	if ok:
		assert read_manifest(str(copy))["format_version"] == version
	else:
		with pytest.raises(IndexFormatError):
			read_manifest(str(copy))


# §4, §5, §6: entities, kinds, labels, snippets

def test_class_entity(foaf):
	db = connect(foaf)
	e = entity(db, FOAF_NS + "Person")
	assert e["kind"] == "class"
	assert e["qname"] == "foaf:Person"
	assert e["local_name"] == "Person"
	assert e["namespace"] == FOAF_NS
	assert e["label"] == "Person"
	assert e["description"] == "A person."
	assert e["defined_by"] == FOAF_NS
	assert e["external"] == 0
	assert "foaf:Person" in e["snippet"]
	assert "rdfs:subClassOf" in e["snippet"]
	assert "@prefix" not in e["snippet"]


def test_property_kinds(foaf, skos):
	db = connect(foaf)
	assert entity(db, FOAF_NS + "knows")["kind"] == "object_property"
	assert entity(db, FOAF_NS + "name")["kind"] == "datatype_property"
	assert entity(db, FOAF_NS + "mbox")["label"] == "personal mailbox"
	db = connect(skos)
	assert entity(db, SKOS_NS + "broader")["kind"] == "object_property"
	assert entity(db, SKOS_NS + "prefLabel")["kind"] == "annotation_property"
	assert entity(db, SKOS_NS + "notation")["kind"] == "datatype_property"
	assert entity(db, SKOS_NS + "broader")["label"] == "has broader"


def test_plain_rdf_property(tmp_path):
	src = write(tmp_path, "p.ttl", """
	@prefix : <http://example.org/p#> .
	@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
	@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
	:title a rdf:Property ; rdfs:label "title" .
	""")
	db = connect(build_index([src], str(tmp_path), id="p"))
	assert entity(db, "http://example.org/p#title")["kind"] == "property"


def test_labels_table(foaf):
	db = connect(foaf)
	rows = db.execute(
		"SELECT l.predicate, l.lang, l.text FROM labels l JOIN entities e ON e.id = l.entity_id "
		"WHERE e.iri = ?", (FOAF_NS + "Person",)).fetchall()
	assert ("http://www.w3.org/2000/01/rdf-schema#label", "", "Person") in [tuple(r) for r in rows]


def test_annotations_table(foaf):
	db = connect(foaf)
	rows = [tuple(r) for r in db.execute(
		"SELECT a.predicate, a.value, a.is_iri FROM annotations a JOIN entities e ON e.id = a.entity_id "
		"WHERE e.iri = ?", (FOAF_NS + "Person",))]
	assert ("http://www.w3.org/2003/06/sw-vocab-status/ns#term_status", "stable", 0) in rows
	assert ("http://www.w3.org/2002/07/owl#disjointWith", FOAF_NS + "Organization", 1) in rows
	# labels, edges and the description's source are not repeated here
	preds = {r[0] for r in rows}
	assert "http://www.w3.org/2000/01/rdf-schema#label" not in preds
	assert RDFS_SUBCLASSOF not in preds
	assert "http://www.w3.org/2000/01/rdf-schema#comment" not in preds


def test_snippet_inlines_restrictions(fibo):
	db = connect(fibo)
	e = entity(db, PTY + "PartyRoleIdentifier")
	assert e["label"] == "party role identifier"
	assert e["defined_by"] == PTY
	assert "owl:Restriction" in e["snippet"]
	assert "@prefix" not in e["snippet"]


def test_prefixes(fibo):
	db = connect(fibo)
	prefixes = dict(db.execute("SELECT prefix, namespace FROM prefixes").fetchall())
	assert prefixes["fibo-fnd-pty-pty"] == PTY
	assert prefixes["cmns-id"] == "https://www.omg.org/spec/Commons/Identifiers/"


# §6.2: edges

def test_class_edges(foaf):
	db = connect(foaf)
	assert objects(db, FOAF_NS + "Person", RDFS_SUBCLASSOF) == {
		FOAF_NS + "Agent", GEO_NS + "SpatialThing", "http://www.w3.org/2000/10/swap/pim/contact#Person"}


def test_domain_range_and_characteristics(foaf):
	db = connect(foaf)
	assert objects(db, FOAF_NS + "knows", RDFS_DOMAIN) == {FOAF_NS + "Person"}
	assert objects(db, FOAF_NS + "knows", RDFS_RANGE) == {FOAF_NS + "Person"}
	assert "http://www.w3.org/2002/07/owl#InverseFunctionalProperty" in objects(db, FOAF_NS + "mbox", RDF_TYPE)


def test_property_edges(skos):
	db = connect(skos)
	assert objects(db, SKOS_NS + "broader", RDFS_SUBPROPERTYOF) == {SKOS_NS + "broaderTransitive"}
	assert objects(db, SKOS_NS + "broader", OWL_INVERSEOF) == {SKOS_NS + "narrower"}


def test_skos_edges_normalised(concepts):
	db = connect(concepts)
	c = "http://example.org/c#"
	assert objects(db, c + "B", SKOS_BROADER) == {c + "A"}
	assert objects(db, c + "D", SKOS_BROADER) == {c + "A"}  # from :A skos:narrower :D
	assert objects(db, c + "A", "http://www.w3.org/2004/02/skos/core#narrower") == set()
	assert objects(db, c + "E", SKOS_TOPCONCEPTOF) == {c + "S"}  # from :S skos:hasTopConcept :E
	assert objects(db, c + "A", SKOS_TOPCONCEPTOF) == {c + "S"}
	assert objects(db, c + "B", SKOS_RELATED) == {c + "C"}


def test_edges_point_at_entities(foaf, skos, fibo, concepts):
	for path in (foaf, skos, fibo, concepts):
		db = connect(path)
		orphans = db.execute(
			"SELECT count(*) FROM edges x WHERE x.subject_id NOT IN (SELECT id FROM entities) "
			"OR x.object_id NOT IN (SELECT id FROM entities)").fetchone()[0]
		assert orphans == 0
		self_loops = db.execute("SELECT count(*) FROM edges WHERE subject_id = object_id").fetchone()[0]
		assert self_loops == 0
		blank = db.execute("SELECT count(*) FROM entities WHERE iri LIKE '_:%' OR iri NOT LIKE '%:%'").fetchone()[0]
		assert blank == 0
		empty = db.execute("SELECT count(*) FROM entities WHERE label IS NULL OR label = ''").fetchone()[0]
		assert empty == 0


# §6.5: external entities

def test_described_in_passing_is_not_external(foaf):
	db = connect(foaf)
	e = entity(db, GEO_NS + "SpatialThing")
	assert e["external"] == 0
	assert e["label"] == "Spatial Thing"
	assert e["namespace"] == GEO_NS


def test_base_schema_is_always_external(foaf):
	"""FOAF gives owl:Thing a label, but base schemas are hidden by default"""
	db = connect(foaf)
	e = entity(db, "http://www.w3.org/2002/07/owl#Thing")
	assert e["external"] == 1
	assert e["kind"] == "class"
	assert e["label"] == "Thing"
	assert e["snippet"] is None


def test_external_kinds(foaf, fibo, concepts):
	db = connect(foaf)
	assert entity(db, "http://www.w3.org/2000/01/rdf-schema#Literal")["kind"] == "class"  # a range
	assert entity(db, "http://purl.org/dc/terms/Agent")["kind"] == "class"  # owl:equivalentClass
	label = entity(db, "http://www.w3.org/2000/01/rdf-schema#label")  # foaf:name subPropertyOf it
	assert label["external"] == 1 and label["kind"] == "datatype_property"
	db = connect(fibo)
	idf = entity(db, "https://www.omg.org/spec/Commons/Identifiers/Identifier")
	assert idf["external"] == 1 and idf["kind"] == "class" and idf["label"] == "Identifier"
	assert entity(db, "https://spec.edmcouncil.org/fibo/ontology/FND/Places/Addresses/hasAddress")["kind"] == "object_property"
	assert entity(db, "https://spec.edmcouncil.org/fibo/ontology/FND/Places/Addresses/PhysicalAddress")["external"] == 1
	db = connect(concepts)
	x = entity(db, "http://example.org/c#X")
	assert x["external"] == 1 and x["kind"] == "concept"


def test_fibo_defines_what_it_restricts(fibo):
	"""Parties.rdf adds restrictions to cmns-pts:Party, so by §6.5 it defines it"""
	db = connect(fibo)
	e = entity(db, "https://www.omg.org/spec/Commons/PartiesAndSituations/Party")
	assert e["external"] == 0
	assert e["label"] == "Party"
	assert "owl:Restriction" in e["snippet"]


def test_external_entities_not_counted_or_searched(fibo):
	db = connect(fibo)
	counts = read_manifest(str(fibo))["counts"]
	defined = db.execute("SELECT count(*) FROM entities WHERE external = 0").fetchone()[0]
	assert sum(counts.values()) == defined
	searched = db.execute("SELECT count(*) FROM search").fetchone()[0]
	assert searched == defined


def test_include_base_schemas(tmp_path):
	src = write(tmp_path, "b.ttl", BASE_TTL)
	db = connect(build_index([src], str(tmp_path / "hidden"), id="b"))
	assert entity(db, "http://www.w3.org/2002/07/owl#Thing")["external"] == 1
	db = connect(build_index([src], str(tmp_path / "shown"), id="b", include_base_schemas=True))
	assert entity(db, "http://www.w3.org/2002/07/owl#Thing")["external"] == 0


# §4, §7: concepts, schemes, individuals, roots

def test_concepts_schemes_individuals(concepts):
	db = connect(concepts)
	c = "http://example.org/c#"
	assert entity(db, c + "A")["kind"] == "concept"
	assert entity(db, c + "S")["kind"] == "concept_scheme"
	assert entity(db, c + "ind1")["kind"] == "individual"
	assert entity(db, c)["kind"] == "ontology"
	pairs = {tuple(r) for r in db.execute(INDIVIDUALS_BY_CLASS_SQL, {"type": RDF_TYPE})}
	assert pairs == {(c + "Cls", c + "ind1")}


def test_roots(foaf, skos, concepts):
	r = roots(connect(foaf), "class", RDFS_SUBCLASSOF)
	assert {FOAF_NS + "Agent", FOAF_NS + "Document", FOAF_NS + "Project", GEO_NS + "SpatialThing"} <= r
	assert FOAF_NS + "Person" not in r
	assert "http://www.w3.org/2002/07/owl#Thing" not in r
	assert roots(connect(skos), "class", RDFS_SUBCLASSOF) == {
		SKOS_NS + "Concept", SKOS_NS + "ConceptScheme", SKOS_NS + "Collection"}
	c = "http://example.org/c#"
	assert roots(connect(concepts), "concept", SKOS_BROADER) == {c + "A", c + "C", c + "E"}


# §6.7: search

def test_search_exact_first(foaf):
	results = search(connect(foaf), "person")
	assert FOAF_NS + "Person" in [iri for iri, _ in results[:2]]
	assert results[0][1] == 0


def test_search_camelcase_words(foaf):
	iris = [iri for iri, _ in search(connect(foaf), "thing")]
	assert GEO_NS + "SpatialThing" in iris
	assert "http://www.w3.org/2002/07/owl#Thing" not in iris  # external


def test_search_label_prefix(skos):
	"""skos:prefLabel's label is "preferred label": a label prefix, tier 1"""
	results = search(connect(skos), "pref")
	assert results[0] == (SKOS_NS + "prefLabel", 1)


# §8: dump and stability

def test_dump(foaf):
	d = dump_index(str(foaf))
	assert set(d) >= {"manifest", "prefixes", "entities", "labels", "edges", "annotations"}
	manifest = {r["key"]: r["value"] for r in d["manifest"]}
	assert manifest["build_date"] == "" and manifest["producer"] == ""
	edge = d["edges"][0]
	assert set(edge) == {"subject", "predicate", "object", "inferred"}  # ids replaced by IRIs
	assert d["entities"] == sorted(d["entities"], key=lambda r: r["iri"])


SCRIPT = """
import json, sys
sys.path.insert(0, %r)
from ontospy.index import build_index, dump_index
p = build_index([%r], %r, id="fibo")
print(json.dumps(dump_index(p), sort_keys=True))
"""


def test_index_stable_across_hash_seeds(tmp_path):
	root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
	outputs = set()
	for seed in ["1", "2", "3"]:
		out = tmp_path / seed
		out.mkdir()
		script = SCRIPT % (root, FIBO_PARTIES, str(out))
		env = dict(os.environ, PYTHONHASHSEED=seed)
		res = subprocess.run([sys.executable, "-c", script], env=env,
							 capture_output=True, text=True, check=True)
		outputs.add(res.stdout.strip().splitlines()[-1])
	assert len(outputs) == 1


# the command line

def test_cli(tmp_path):
	from click.testing import CliRunner
	from ..cli import main_cli
	runner = CliRunner()
	res = runner.invoke(main_cli, ["index", FOAF, "--id", "foaf", "-o", str(tmp_path)])
	assert res.exit_code == 0, res.output
	path = tmp_path / "foaf.ontospy-sqlite"
	assert path.exists()
	res = runner.invoke(main_cli, ["index", "--dump", str(path)])
	assert res.exit_code == 0, res.output
	lines = [json.loads(x) for x in res.output.strip().splitlines()]
	assert {x["table"] for x in lines} >= {"manifest", "entities", "edges"}
