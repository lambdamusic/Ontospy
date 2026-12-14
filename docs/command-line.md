---
title: Command line
---

# Command line

Installing Ontospy also installs the `ontospy` command. Each of its subcommands has its own `--help`.

```text
$ ontospy --help

Usage: ontospy [OPTIONS] [COMMAND] [ARGS]...

  Ontospy allows to extract and visualise ontology information included in RDF
  data. Use one of the commands listed below to find out more, or visit
  http://lambdamusic.github.io/ontospy

Options:
  -v, --verbose  VERBOSE: print out debug messages.
  -h, --help     Show this message and exit.

Commands:
  scan     SCAN: get ontology data from RDF source and print out a report.
  gendocs  GENDOCS: generate documentation in html or markdown format.
  lib      LIBRARY: work with a local library of RDF models.
  shell    SHELL: launch ontospy's interactive mode.
  ser      SERIALIZE: tranform an RDF graph to a format of choice.
  index    INDEX: build a SQLite index of an ontology and print its path.
  utils    UTILS: miscellaneous bits and pieces.
```

## Scanning an ontology

`ontospy scan` loads an RDF source (a file, a URL or, with `-e`, a SPARQL endpoint) and prints out a report of the ontologies, classes, properties, concepts and shapes it finds:

```bash
$ ontospy scan http://purl.org/spar/frbr
```

```text
$ ontospy scan --help

Usage: ontospy scan [OPTIONS] [SOURCES]...

  SCAN: get ontology data from RDF source and print out a report.

Options:
  -x, --extra        EXTRA-DATA: extract implicit types and predicates using
                     basic inference rules. Note: by default ontospy extracts
                     only classes/properties which are explictly declared.
  -i, --individuals  INDIVIDUALS: extract class instances as well. Note: by
                     default ontospy extracts direct instances of explicitly
                     declared classes. Use with -x option to get all possible
                     instances.
  -r, --raw          RAW-DATA: print out the raw RDF data received.
  -e, --endpoint     ENDPOINT: the url passed is a sparql endpoint (beta).
  -f, --format TEXT  RDF-FORMAT: the serialization format of the input file
                     (default=inferred)
  -v, --verbose      VERBOSE: print out debug messages.
  -h, --help         Show this message and exit.
```

## Building an index

`ontospy index` turns one or more ontology files into an **index**: a single SQLite file, `<id>.ontospy-sqlite`, with the ontology's entities, hierarchy, labels, annotations, a Turtle snippet for each entity and a full-text search table, for apps that browse ontologies without parsing RDF. A copy of its manifest is written next to it as `<id>.manifest.json`. The format is described in [Index format](index-spec.md).

```bash
$ ontospy index http://xmlns.com/foaf/spec/index.rdf --id foaf
```

Several files are merged into one index, e.g. the modules of a large ontology; `owl:imports` are not followed, so list every file you want in it. `--dump` prints an existing index as JSON Lines, one table after the other, which is handy for comparing two builds:

```bash
$ ontospy index --dump foaf.ontospy-sqlite
```

```text
$ ontospy index --help

Usage: ontospy index [OPTIONS] [SOURCES]...

  INDEX: build a SQLite index of an ontology and print its path.

Options:
  --id TEXT               ID: the index id, used for the file name
                          <id>.ontospy-sqlite.
  -o, --outputpath TEXT   OUTPUT-PATH: the folder to write the index to
                          (default: current folder).
  --title TEXT            TITLE: the index title (default: from the ontology
                          header).
  --version TEXT          VERSION: the ontology version (default:
                          owl:versionInfo).
  --licence TEXT          LICENCE: the licence of the ontology.
  --source-url TEXT       SOURCE-URL: where the ontology can be found online.
  --namespace TEXT        NAMESPACE: a namespace the ontology defines
                          (repeatable; default: the most common one).
  --include-base-schemas  INCLUDE-BASE-SCHEMAS: index RDF, RDFS, OWL and XSD
                          entities too, not as external ones.
  --lang TEXT             LANGUAGE: default language for labels and
                          descriptions (default=en).
  --dump TEXT             DUMP: print the normalised dump of an existing index
                          as JSON Lines.
  -h, --help              Show this message and exit.
```

## The other commands

-   `ontospy gendocs`: generate documentation for an ontology, see [Generating documentation](gendocs.md)
-   `ontospy lib`: work with a local library of ontologies, so they can be quickly reloaded later: list and open them (`--show`), or fill the library with some popular ones (`--bootstrap`)
-   `ontospy shell`: an interactive mode for exploring ontologies, optionally preloaded with an RDF source (requires the [shell extra](installation.md#standard-version-plus-shell))
-   `ontospy ser`: convert an RDF graph to another serialization, eg RDF/XML to Turtle (`-f`)
-   `ontospy utils`: test a JSON-LD file in the online playground (`-j`), or find ontologies in the [Linked Open Vocabularies](https://lov.linkeddata.es) or [OBO Foundry](https://obofoundry.org) directories and import them (`-d`)
