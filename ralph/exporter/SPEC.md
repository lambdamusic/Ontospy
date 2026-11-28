# Spec: exporter

## Goal

Build `ontospy index`: a Python API and a CLI command that turn one or more ontology files into an index, a self-contained SQLite file (`<id>.ontospy-sqlite`) in the format of [`docs/index-spec.md`](../../docs/index-spec.md) v0.1. The iOS app ontospy-ios reads these files, and nothing else. Backlog: Ontospy `#51`.

The spec is the source of truth. `ontospy/tests/test_index.py` holds acceptance tests written by hand against it, with facts checked against the fixtures (FOAF, SKOS core, FIBO FND Parties 2026Q3, and small inline graphs). The loop is done when every item below is ticked and the whole offline suite passes.

## Constraints

- **Code lives in a new package, `ontospy/index/`**: `__init__.py` exports `build_index`, `read_manifest`, `dump_index`, `IndexFormatError` and `FORMAT_VERSION = "0.1"`. Split the rest as you see fit (e.g. `schema.py` for the DDL, `build.py`, `dump.py`). Use 4-space indentation, as `ontospy/core/` does.
- **API**:
  - `build_index(sources, out_dir, id, title=None, version=None, licence=None, source_url=None, namespaces=None, include_base_schemas=False, producer="user", default_lang="en")` returns the path of the written `<out_dir>/<id>.ontospy-sqlite` as a string. It also writes `<out_dir>/<id>.manifest.json`, overwrites existing files, and creates `out_dir` if needed.
  - `read_manifest(path)` returns the manifest as a dict, with `counts`, `source_files` and `namespaces` parsed from JSON. It raises `IndexFormatError` for a format it can't read (§2: a different MAJOR, or while MAJOR is 0, a newer MINOR).
  - `dump_index(path)` returns the normalised dump of §8 as `{table: [row dicts]}`.
- **Load with Ontospy**: `Ontospy(uri_or_path=sources, hide_base_schemas=not include_base_schemas, hide_individuals=False, pref_lang=default_lang, verbose=False)`. Use its entities, `bestLabel()`, `bestDescription()`, `rdf_source()` and `entityTriples()`. Take edges from the raw graph (`rdflib_graph`), as spec §6.2 says.
- **Dependencies:** only the standard library (`sqlite3`, `json`) and what Ontospy already uses. Check that the `sqlite3` build has FTS5, and fail with a clear message if it doesn't.
- **Output must be deterministic:** no ordering that depends on sets or dicts of rdflib terms without sorting. `build_date` and `producer` are the only fields that may differ between two builds of the same sources.
- **Don't change existing Ontospy behaviour.** If the exporter needs a change in `ontospy/core/`, keep it minimal and backward compatible, and note it under "Raised".
- **Don't edit `docs/index-spec.md` or weaken `ontospy/tests/test_index.py`.** If the spec and the tests disagree, or a test looks wrong, raise it under "Raised" and move on to the next item. New tests go in new files (`ontospy/tests/test_index_*.py`) or as new test functions.
- Don't edit anything under `ralph/` except the `SPEC.md` checkboxes and the "Log" and "Raised" sections of `PROGRESS.md`.
- Run focused tests with `ralph/exporter/test.sh ontospy/tests/test_index.py -x`, and the whole offline suite (`ralph/exporter/test.sh`) before ticking an item.

## Checklist

Built in this order: each item leaves the tests that depend on it passing.

- [x] **Package and file.** `ontospy/index/` with the API above. The schema is the DDL of spec §5, verbatim. `build_index` writes the two files, and `read_manifest` does the version check. Tests: `test_file_names`, `test_format_version_refused`. (The module imports must work from this item on, so stub what comes later.)
- [x] **Entities and kinds** (§4, §5, §6.3). One row per entity Ontospy builds, with `kind` mapped as in the §4 table: plain `rdf:Property` is `property`; `skos:ConceptScheme` instances are `concept_scheme`; each `owl:Ontology` header is `ontology`. Also `qname`, `local_name`, `namespace`, `label` (`bestLabel(default_lang)`, never empty), `description` (`bestDescription()`), `defined_by` (`rdfs:isDefinedBy`) and `deprecated`. Tests: `test_class_entity` (except the snippet asserts), `test_property_kinds`, `test_plain_rdf_property`, `test_concepts_schemes_individuals` (kinds).
- [x] **Snippets** (§6.4). `rdf_source(format="turtle")`, with the `@prefix` lines stripped. Tests: the snippet asserts in `test_class_entity`, and `test_snippet_inlines_restrictions`.
- [x] **Prefixes and labels tables** (§5, §6.3). Tests: `test_prefixes`, `test_labels_table`.
- [x] **Edges** (§6.2), from the raw graph, for the listed predicates only:
  - blank-node objects are skipped, and so are `owl:unionOf` domains;
  - `skos:narrower` is inverted into `skos:broader`, and `skos:hasTopConcept` into `skos:topConceptOf`;
  - self-loops are dropped.
  Tests: `test_class_edges`, `test_domain_range_and_characteristics`, `test_property_edges`, `test_skos_edges_normalised`, and the individuals query in `test_concepts_schemes_individuals`.
- [x] **Inferred domains and ranges** (§6.2). Add `inferred = 1` edges for domains and ranges that a property inherits from a superproperty, using Ontospy's `domains_inferred` and `ranges_inferred`. Add a test with a small inline graph (`:p rdfs:subPropertyOf :q . :q rdfs:domain :C .` gives `:p domain :C`, inferred).
- [x] **External entities** (§6.5). Every edge object without its own row gets one, with `external = 1`, a label from the local name and no snippet. The `kind` comes from the referring edge, using the §6.5 table. While base schemas are hidden, RDF, RDFS, OWL and XSD IRIs are always external, and `include_base_schemas=True` lifts that rule. Tests: `test_described_in_passing_is_not_external`, `test_base_schema_is_always_external`, `test_external_kinds`, `test_fibo_defines_what_it_restricts`, `test_include_base_schemas`, `test_edges_point_at_entities`, `test_roots`.
- [x] **Annotations** (§6.6). Every other subject triple with a literal or IRI object, except those already stored as labels, as edges, or as the description's source triple. Test: `test_annotations_table`.
- [x] **Manifest** (§3). The keys in the §3 table, with the title order, the `namespaces` default (the most common namespace among the entities that aren't external), and `counts` per kind, with external entities excluded. Mirror it in the `manifest` table and in `<id>.manifest.json`. Tests: `test_manifest`, `test_manifest_counts`, `test_manifest_title_from_header_label`, `test_manifest_default_namespace`, `test_manifest_table_matches_json`.
- [x] **Search** (§6.7). One FTS5 row per entity that isn't external, with `rowid = entities.id`, and the columns `label`, `other_labels`, `qname`, `words` and `description`. `words` is the local name split on camelCase, `_` and `-`. Tests: `test_search_exact_first`, `test_search_camelcase_words`, `test_search_label_prefix`, `test_external_entities_not_counted_or_searched`.
- [x] **Dump** (§8). `dump_index`: every table except `search`, each sorted (entities by IRI, the others by every column), with ids replaced by IRIs (`subject`, `object`, `entity` keys), and `build_date` and `producer` blanked. Test: `test_dump`.
- [x] **Stable across hash seeds.** Test: `test_index_stable_across_hash_seeds`. If it fails, find the unsorted iteration and sort it; don't change the test.
- [x] **CLI.** `ontospy index SOURCES... --id ID [-o OUT_DIR] [--title T] [--version V] [--licence L] [--source-url U] [--namespace NS ...] [--include-base-schemas] [--lang en]` builds an index and prints its path. `ontospy index --dump FILE.ontospy-sqlite` prints the dump as JSON Lines, one row per line, each with a `"table"` key. Follow the style of the other commands in `ontospy/cli.py`. Test: `test_cli`.
- [x] **Golden files** (§8). Add `ontospy/tests/test_index_golden.py`. It builds the FOAF, SKOS and FIBO Parties indexes and compares their dumps, as JSON Lines in the CLI's format, with `ontospy/tests/golden/index/<id>.jsonl`. If a golden file is missing, the test writes it and fails with a message saying so. Running it a second time must then pass. (You can't run the CLI yourself; the shell allowlist covers only the test script and git.) Its docstring says how to regenerate the files: delete them and run the test twice. These files record what the code does, not what is right, so add one line under "Raised" asking for them to be reviewed by hand.
- [x] **Size check.** Add a test that builds the FIBO Parties index and asserts it is under 1 MB gzip-compressed, and prints the raw and compressed sizes (see them with `ralph/exporter/test.sh <that test file> -s`). Put both figures in the item's "Log" line, as data for ontospy-ios `#6`.
