# Ontospy

Python library and command line tool (`ontospy`) for inspecting RDF vocabularies and ontologies (RDFS, OWL, SKOS, SHACL) and generating documentation from them. MIT licence. Python 3.10+; CI runs the tests on 3.10 to 3.14.

If there's a `CLAUDE.local.md` next to this file (gitignored: a maintainer's notes on their own setup and release process), read it too; where the two differ, it wins.

## Layout

- `ontospy/core/`: loading (`rdf_loader.py`), the model (`ontospy.py`: the `Ontospy` graph; `entities.py`: classes, properties, concepts, shapes, individuals), SPARQL and SHACL helpers, the local library (`manager.py`) and the CLI actions (`actions.py`).
- `ontospy/cli.py`: the `ontospy` command (click): `scan`, `gendocs`, `lib`, `shell`, `ser`, `index`, `utils`.
- `ontospy/gendocs/`: documentation output. One module per visualization in `viz/`, Jinja templates in `media/templates/`, the catalogue in `CONFIG.py`, rendering in `viz_factory.py`.
- `ontospy/index/`: `ontospy index`, an ontology exported as one SQLite file. The format is specified in `docs/index-spec.md`.
- `ontospy/shell/`: the interactive shell (`ontospy shell`, needs the `SHELL` extra).
- `ontospy/tests/`: pytest tests; RDF fixtures in `tests/rdf/`, golden files in `tests/golden/`.
- `docs/`: the documentation site (Markdown, built with Zensical).

## Setup and tests

```bash
pip install -e .
pip install pytest
pytest -m "not remote"     # the offline suite, as CI runs it
```

- Tests that need the network are marked `remote` by `ontospy/tests/conftest.py` (the modules in `REMOTE_TEST_MODULES`). CI skips them; run them locally when touching loading, `utils -d` or `lib --bootstrap`: online sources and hardcoded URIs rot (`test_discover_remote.py` checks them).
- `ontospy/tests/local/` is gitignored, for private tests; it's marked `remote` too.
- Prefer a small inline fixture (`Ontospy(data=..., rdf_format="turtle")`) over a new file in `tests/rdf/`.
- rdflib gives blank nodes new ids on every parse, so generated output differs between runs wherever a blank node is named: mask them when comparing two builds.

## Documentation generation (gendocs)

- Each visualization has a number and an ID (`--type 2` or `--type html-complex`). Numbers are never reused: 7 to 10 belong to visualizations removed in 2.6, and new ones take numbers above 10 (`CONFIG.py`).
- Pages are rendered by `VizFactory._renderTemplate()` with a copy of `basic_context_data` plus the page's own context: nothing carries over from one page to the next.
- The multi-page html writes the sidebar and the Usage tables once (`sidebar.js`, `usage.js` next to the pages), so its output grows with the number of entities, not its square. Keep it that way.
- Users can override templates with their own `jinja2env`: a change to a template's structure belongs in the changelog.
- After changing a template or a viz, build the affected visualizations for a few ontologies before and after, and compare the output.

## `ontospy index`

`docs/index-spec.md` is the contract with the apps that read an index. A change to what an index contains changes the spec, and follows its versioning rules (§2: `format_version`). The golden-file tests (`test_index_golden.py`) compare a normalised dump (`ontospy index --dump`), so their diffs are readable.

## Docs site

- Sources in `docs/`, config and navigation in `zensical.toml`. A new page needs an entry in `nav`.
- Preview: `pip install zensical`, then `tools/run-docs-preview.sh` (http://localhost:8111/Ontospy/).
- Link between pages with their `.md` file names. Page URLs stay `name.html` (`use_directory_urls = false`).
- The site is built and deployed by `.github/workflows/docs.yml` on pushes to `master`.

## Changes

- Every user-visible change gets a line in `docs/pages/changelog.md`, under "Unreleased": what changed for the user, in plain words, with numbers where they help (sizes, times). Link GitHub issues as `[issue-N](https://github.com/lambdamusic/Ontospy/issues/N)`.
- In commit messages and PRs, `#N` links to GitHub issue or PR N. Don't use `#N` for anything else.
- Releases are made by the maintainer. Don't run `tools/run-make-release.sh`: it uploads to PyPI.
