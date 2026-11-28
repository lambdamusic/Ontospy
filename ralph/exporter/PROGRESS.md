# Progress: exporter

## Runs

<!-- One line per run, written by loop.sh: start, iterations used, outcome. -->
- 20261128-174013: started 2026-11-28 17:40, 15/20 iterations, model opus, outcome: done (0 unchecked)

## Spend

<!-- One line per run, written by loop.sh: total_cost_usd summed over the run's iterations. -->
- 20261128-174013: $10.6884 total_cost_usd over 15 iterations

## Log

<!-- One line per iteration, appended by the agent. -->
- 20261128-174013 #1: Package and file — done: added ontospy/index/ (schema.py with the §5 DDL, FTS5 check and §2 version check; build.py with build_index writing both files and read_manifest; dump.py stub) plus ontospy/tests/test_index_schema.py; the other test_index.py failures belong to later items.
- 20261128-174013 #2: Entities and kinds — done: added ontospy/index/entities.py (one row per Ontospy entity sorted by IRI, kind priority ontology > class > property kinds > concept > concept_scheme > individual, concept schemes from the raw graph) wired into build_index, plus ontospy/tests/test_index_entities.py.
- 20261128-174013 #3: Snippets — done: entity_row now fills snippet from rdf_source(format="turtle") with the leading @prefix block stripped (multi-line literals kept), plus ontospy/tests/test_index_snippets.py.
- 20261128-174013 #4: Prefixes and labels tables — done: entities.py writes prefixes from Ontospy's in-use namespaces (o.namespaces) and labels from the raw graph's rdfs:label/skos:prefLabel/skos:altLabel literals per entity, sorted, plus ontospy/tests/test_index_labels.py.
- 20261128-174013 #5: Edges — done: added ontospy/index/edges.py (the §6.2 predicates from the raw graph, narrower/hasTopConcept inverted, blank/literal objects and self-loops dropped, sorted) wired into build_index, with external rows for edge objects that have none, plus ontospy/tests/test_index_edges.py.
- 20261128-174013 #6: Inferred domains and ranges — done: edges.py adds collect_inferred_edges (from domains_inferred/ranges_inferred, blank nodes and self-loops dropped, sorted), written with inferred = 1 and given external rows like asserted edges, plus ontospy/tests/test_index_inferred.py.
- 20261128-174013 #7: External entities — done: entities.py adds is_external (no subject triple, or an RDF/RDFS/OWL/XSD IRI while base schemas are hidden) and build_index drops such entities, so they get external rows with the kind from their referring edge, plus ontospy/tests/test_index_external.py.
- 20261128-174013 #8: Annotations — done: added ontospy/index/annotations.py (every literal/IRI-object subject triple of the defined entities, minus label literals, §6.2-predicate IRI triples and the bestDescription() source triples, sorted) wired into build_index, plus ontospy/tests/test_index_annotations.py.
- 20261128-174013 #9: Manifest — done: added ontospy/index/manifest.py (title/description/version from the owl:Ontology headers, the default namespace as the most common among defined entities, counts per kind of the non-external rows) wired into build_index, plus ontospy/tests/test_index_manifest.py.
- 20261128-174013 #10: Search — done: added ontospy/index/search.py (one contentless FTS5 row per non-external entity with rowid = entities.id; other_labels = the distinct label texts other than the best label, sorted; words = local name split on camelCase, _ and -) wired into build_index, plus ontospy/tests/test_index_search.py.
- 20261128-174013 #11: Dump — done: ontospy/index/dump.py's dump_index reads every table but search, drops entities.id, maps entity_id/subject_id/object_id to entity/subject/object IRIs, blanks build_date and producer, and sorts (entities by IRI, others by every column, NULLs first), plus ontospy/tests/test_index_dump.py; test_index_stable_across_hash_seeds and test_cli still fail and belong to the next items.
- 20261128-174013 #12: Stable across hash seeds — done: only snippets varied (rdflib orders inlined restrictions by blank-node id), so entities.snippet now serialises a copy of the entity graph with canonical blank-node ids (rdflib.compare.to_canonical_graph, same namespace manager), plus a seed test on an inline graph.
- 20261128-174013 #13: CLI — done: added the `ontospy index` command to ontospy/cli.py (builds and prints the path, or `--dump` prints dump_jsonl(), a new JSON Lines helper in ontospy/index/dump.py) and skipped the group's version banner for it, plus ontospy/tests/test_index_cli.py.
- 20261128-174013 #14: Golden files — done: added ontospy/tests/test_index_golden.py (FOAF, SKOS and FIBO Parties dumps as dump_jsonl() lines vs ontospy/tests/golden/index/<id>.jsonl, written on first run with a failure, source_files reduced to file names) and the three golden files it wrote.
- 20261128-174013 #15: Size check — done: added ontospy/tests/test_index_size.py (builds the FIBO Parties index, prints sizes, asserts < 1 MB gzipped); fibo-fnd-parties.ontospy-sqlite is 110592 bytes raw, 12278 bytes gzip-compressed.

## Raised

<!-- Design questions and bugs found during runs, added by the agent. Move them into the backlog after the run, then delete them here. -->
- 20261128-174013 #2: when an IRI is in several of Ontospy's lists (e.g. a concept scheme that is also an individual), the spec doesn't say which kind wins; chose ontology > class > object/datatype/annotation property > property > concept > concept_scheme > individual. Also, test_external_entities_not_counted_or_searched now fails (it passed only while there were no entities, 0 == 0); the Manifest and Search items fix it.
- 20261128-174013 #4: labels are written only for the entities Ontospy built; external entities added later (§6.5), e.g. owl:Thing, which FOAF labels, get none. §6.3 says "every" label, but external entities take their label from the local name, so leaving them out of `labels` seemed right; confirm.
- 20261128-174013 #5: Edges can't pass without rows for their objects (e.g. owl:InverseFunctionalProperty), so edges.py already adds external rows for edge objects Ontospy didn't build (kind from the §6.5 table, label = local name, qname from the prefixes). The External entities item still has to mark built entities with no triples, and base-schema IRIs, as external (test_external_kinds).
- 20261128-174013 #7: external entities are dropped from Ontospy's list and rebuilt only from edges, so (a) one Ontospy built that no edge refers to gets no row ("only edges create entity rows", §6.5), and (b) a base-schema IRI the graph describes (FOAF's owl:Thing) keeps no outgoing edges or labels; confirm that's intended.
- 20261128-174013 #8: annotations leave out every IRI-object triple with a §6.2 predicate (incl. skos:narrower/hasTopConcept), so dropped self-loops (X subClassOf X) don't reappear as annotations; and when the description joins several literals (bestDescription picks a language group), only that group is left out, so other-language comments stay as annotations. Confirm both.
- 20261128-174013 #9: manifest choices to confirm: (a) with several owl:Ontology headers (FIBO modules), title/description/version come from the first header by IRI that has one; (b) `version` prefers the --version argument over owl:versionInfo, and `description` falls back to the header's bestDescription() (rdfs:comment); (c) the ontology header entities count towards the default namespace, so in a tie the header's namespace can win.
- 20261128-174013 #12: the new seed test lives in ontospy/tests/test_index_zz_diag.py, the name of a throwaway diagnostic file that the shell allowlist wouldn't let me rename; please rename it to test_index_stable.py. Also, snippets no longer come straight from rdf_source(): same Turtle, but restrictions can appear in a different order than gendocs shows.
- 20261128-174013 #13: click 8.2's CliRunner mixes stderr into `output`, so the "Ontospy X.Y" banner main_cli prints to stderr broke test_cli's JSON parsing; main_cli now skips the banner when the subcommand is `index` (other commands unchanged); confirm. Also the long form of `-o` is `--outputpath`, as in gendocs.
- 20261128-174013 #14: the golden files in ontospy/tests/golden/index/ record what the code does, not what is right; please review them by hand. Also, manifest `source_files` stores the paths as given (absolute in tests), so two builds of the same sources from different places differ beyond build_date/producer; the golden test reduces them to file names, but should build_index store basenames instead?
