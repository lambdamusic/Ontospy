---
title: Changelog
---

# Changelog

Summary of changes.

## Dec, 2026: v 2.9

- Fix: an entity whose English label is tagged with a region (`@en-US`, `@en-GB`) and which also has a label in another language was titled in the other language (a regression in 2.8): FIBO BE's SpecialPurposeVehicle showed "fonds commun de placement". A label in a regional variant of the preferred language now comes right after one in the language itself, before untagged ones; the same for descriptions, and for an index's title. Of the 9,529 entities of the 35 ontologies on the examples site, 2 change. Language tags are also compared ignoring case
- Fix: docs built from a file with no ontology header (no `owl:Ontology`, as with schema.org or Dublin Core Terms) were titled with the file's full path, so every page's title and navbar showed the builder's user name and folders (eg `/Users/<name>/rdf/schemaorg-30.1.ttl`). Now the file name alone (`schemaorg-30.1.ttl`); a URL is kept as it is. Without `-o`, `gendocs` names its output folder after the title, so that folder's name is shorter too
- Multi-page html (`--type 2`, `html-complex`), navigation:
    - Shapes are listed in the sidebar, like classes, properties, concepts and individuals; the navbar tab for concepts is called "Concepts" (it was "SKOS"), as everywhere else; the kinds come in the same order in the navbar, the sidebar and the A-Z page
    - Fix: the shapes tree page's breadcrumb said "Concepts"; on a concept page with no broader concept, the root of the small tree at the top linked to the properties tree, and on a shape page to the classes tree; now each links to its own kind's tree
    - An individual's page is `individual-<name>.html` (it was `entity-<name>.html`), like `class-`, `prop-`, `concept-` and `shape-` for the other kinds. Links to the old names stop working
    - For custom templates: the small tree at the top of the five entity pages is a macro, `family_tree` in `html-multi/browser/family_tree.html`, rather than five copies of the same markup; unused blocks (an old dropdown menu and search form in `navbar.html`, a toggle button in `base.html`) are gone
- Multi-page html: entities marked `owl:deprecated true` are shown as such. Their page has a "deprecated" tag next to the title, and they are struck through and greyed out wherever they're listed: the trees, the sidebar, the A-Z page, the small tree at the top of a page, and the panels of other entities' pages (eg superclasses, a shape's targets, the Usage tables); before, nothing told them apart. They are still listed, so links to them keep working. In Brick 1.4.4, 204 classes and shapes are deprecated; in ODRL, 41 terms; in OWL-Time, 4 classes. Entities have a `deprecated` attribute (Python)
- Multi-page html: the home page shows the graph's ontologies, which makes a graph with many of them (eg FIBO's 45 modules) easier to navigate:
    - The home page (`index.html`), "Home", has two columns. For one ontology: its **Ontology Metadata** panel (below) beside the namespaces (one per row), then the entities defined elsewhere beside the Metrics. For several: an **Ontologies** panel with the 8 that define the most entities, a row for the entities defined in none of them and a link to the Ontologies page, with the Metrics under it, beside the namespaces. The panels side by side are the same height; a long one is cut short with a "Show all" link (opening its Turtle source, or following a link into it, shows it in full). Then the entity hierarchy chart
    - A new **Ontologies** tab (`ontologies.html`), for a graph with several ontologies: a summary table of them all, the largest first, linked to their panels; a panel per ontology, with its title, URI, version, description and the entities it defines (by `rdfs:isDefinedBy`, else by namespace). Ontologies that define no entities (eg FIBO's metadata modules) are grouped and folded at the end, followed by the entities defined in none of them (eg superclasses from another ontology). The ontology panels are all cut at the same height, with a "Show all" link for the longer ones (fibo-be: 45 panels of up to ~2,000px each). For a single ontology there's no tab, and `ontologies.html` redirects to the home page
    - The **Statistics** tab, now at the end of the navbar, shows the number of triples, the entities by type and the entity density chart
    - An ontology's panel ("Ontology Metadata" on the home page, its title on the Ontologies page) shows its URI, then all its metadata, visible, as rows (property on the left, value on the right), grouped under sub-headings: **Versions** (OWL's version properties: `owl:versionInfo`, `owl:versionIRI`, `owl:priorVersion`, `owl:backwardCompatibleWith`, `owl:incompatibleWith`), **Credits** (creators, contributors, publisher, rights holder, in Dublin Core, FOAF or schema.org), **Imports** (`owl:imports`; past 10, the rest under a toggle), **Other**, and **Defines**, what it defines (the entities listed under a toggle). A **Turtle source** button in its heading shows the ontology header's RDF, highlighted as on the entity pages. Imports and versions are shown as their URI; one naming an ontology in the graph links to its panel (its title on hover), also by version IRI, as FIBO's imports do (Executives imports 6 of fibo-be's modules); others link to their address. The version tag next to the ontology's URI is gone: its version is under Versions (fibo-be's tag showed the whole version IRI)
    - Fix: the chart drawer (a click on an entity in the hierarchy or density chart) was white with light text, unreadable, with dark themes (eg darkly); it takes the page's background
    - The hierarchy and density charts leave out deprecated entities, so they show the current hierarchy; an entity under a deprecated one moves up to its parent (Brick: 204 fewer classes, 577 fewer circles). The drawer still links to deprecated entities, struck through, with a "deprecated" tag when opened. The drawer shows an entity's whole description, with its line breaks (it was cut at 300 characters; schema.org's home and Statistics pages grow by 60 KB each), and has a visible "Esc" button to close it; its "Open the … page" button opens the page in a new tab, so the chart stays as it was. With dark themes, the hierarchy chart no longer sits on a white square
    - The chart drawer shows more, in this order: the entity's URI (a link), its label and description, its superclasses and subclasses (or superproperties and subproperties, broader and narrower) as lists of links with their number (it gave only the number of children); past 10 items, an "and N more" link. A top class's superclass is owl:Thing, a link that zooms the hierarchy out all the way. A click on a link in the drawer also moves the charts to that entity: the hierarchy zooms to it (to its parent, for an entity with no sub-entities), the density chart marks its circle, and a chart showing another kind of entity switches to its kind (a property from a class's drawer). schema.org's home and Statistics pages grow by 30 KB each. `drawBubbleChart` and `drawPackChart` (`shared/js_d3_charts.html`) return a handle with `select(objid, zoom)`
    - A URI shown in code style (an entity's or an ontology's, in the multi-page html, the single page and the D3 visualizations' panels) links to its address, in a new tab; it keeps its style, underlined on hover
    - Fix: the default namespace (empty prefix) had a blank badge in the namespaces table; it shows ":"
    - For custom templates: `index.html` and `statistics.html` are rewritten; new templates `ontologies.html`, `ontology_macros.html` (the ontology panels), `entity_charts.html` (the hierarchy and density charts with their drawer, shared by the two pages) and `redirect.html`
- Ontology metadata, in every visualization that shows it: an RDF list is shown as its items (Brick's two creators were nested `rdf:first` / `rdf:rest` pairs), and the html outputs show a blank node's name (eg a creator's `foaf:name`) once, as its label, not again in the list under it
- Docs built from a graph with several ontologies, or from several files, are titled "RDF graph (45 ontologies)" or "RDF graph (3 sources)" (they were "RDF knowledge graph (45 ontologies)" and "RDF knowledge graph 3 sources"). Without `-o`, `gendocs` names its output folder after the title, so that folder's name changes too
- SHACL shapes that are blank nodes (eg `sh:property [ sh:path ex:name ]`) keep their page names from one build to the next. They used to be named after rdflib's blank-node id, new on every parse, so each rebuild renamed their pages and broke links to them (Brick: 388 pages). Such a shape is now named after the shape that points at it and its path, in its page name, title and listings: `bsh:Active_EnergyQuantityShape › brick:hasUnit`, page `shape-bshactive_energyquantityshape-brickhasunit.html`. Two shapes with the same name get "(2)", "(3)" in the order of their content; a shape nothing points at is named by a digest of its triples (`_:anon-5a65511d`). Their URI panel says they have no URI, rather than showing the blank-node id (multi-page html, single page, Markdown). Alternatives of `sh:or`, `sh:and`, `sh:xone` and values of `sh:not` are listed in sorted order, which also changed on every build
- For custom templates: the shape pages' URI panel (`html-multi/browser/browser_shapeinfo.html`, `html-single/html-single.html`, `markdown/markdown_shapeinfo.md`) tests `each.is_Bnode`
- Multi-page html: the small tree at the top of an entity page (class, property, concept, shape, individual) shows the parents, the entity and its children once each, in three rows that fit the page. It used to repeat the entity and all its children under each parent, so a class with several parents (FOAF's Person, schema.org's LocalBusiness) was drawn several times, in a tree up to 9,600 px wide whose parents were off-screen to the right; and its fixed 3,000 px width made every entity page scroll sideways. A row of more than 25 shows its first 20 entries and a "Show all" link; long names end in an ellipsis, in full in the tooltip; the boxes take the theme's text colour, so they're readable on dark themes.
- For custom templates: `html-multi/browser/family_tree.html` (the `family_tree` macro) and `static/custom/css/familytree.css` are rewritten; the tree's markup is `div.family-tree` with `ul.ft-row` rows instead of nested lists in `div.tree-container`
- New, experimental: `--type 12` (`network-3d`), the classes and their instances as one 3D network, drawn with three.js (bundled, nothing loaded from the web). It shows the subclass tree, the instances' types, the links between instances and each property's domain to its range, and has four layouts: classes above and instances below, a plane per level of the class tree (classes coloured by level, one or more levels shown at a time), a sphere and force-directed. Click a node to select it and again for its details; Focus (or the F key) shows only it and what is around it. Brick (1,794 classes, 644 instances) builds in about 5 seconds, 8 MB
- `ontospy gendocs --showtypes` lists the visualizations by ID, in two groups (documentation, then interactive views), with a short description each; their numbers are in a note at the end, and `--type` takes either. The interactive chooser (`ontospy gendocs` without `--type`) shows the same list with a letter each (a to g): type a letter, an ID or a number, or press enter to quit (it was `q`)

## Dec, 2026: v 2.8

- New command, `ontospy index`: builds an index of an ontology, one self-contained SQLite file (`<id>.ontospy-sqlite`) with its entities, hierarchy edges, labels, annotations, Turtle snippets and a full-text search table, for apps that browse ontologies without parsing RDF (the first is an iOS app). Several files can be merged into one index (e.g. the modules of FIBO FND). `ontospy index --dump` prints an index as JSON Lines. The format is specified in [`docs/index-spec.md`](../index-spec.md), version 0.1
- An entity's best label (`bestLabel()`, used for titles everywhere: the html docs, the visualizations, the shell) is chosen in a fixed order: a label in the preferred language (`--preflang`, English by default), else an untagged one, else one in any language, with `rdfs:label` before `skos:prefLabel` at each step. Before, any `rdfs:label` beat an English `skos:prefLabel`, and with several labels and none in the preferred language, which one was shown could change from one run to the next (it depended on Python's hash seed). Descriptions are chosen the same way and joined in a fixed order. Docs change only for entities with labels in several languages
- Fix: an entity with two labels in the preferred language showed the last one rdflib returned, which also varied between runs; now the first in alphabetical order
- `ontospy utils -d` (finding ontologies online) works again. LOV's API had moved, so its list failed to load; a vocabulary picked from it is now loaded from LOV's own copy of its latest version, so it loads even when its original address no longer answers (as with VoID). Keywords are matched regardless of case. prefix.cc is no longer offered: its https certificate expired a year ago, and most of its entries are namespaces that can't be loaded as ontologies
- `ontospy utils -d` can also search the [OBO Foundry](https://obofoundry.org)'s life-science ontologies (its active ones, about 190). Before loading an ontology it shows the file's size, and for one over 30 MB it estimates the time and memory needed and asks first: some OBO ontologies are very large (NCBITaxon is 2 GB, and Ontospy needs roughly 40 MB of memory per MB of file). Where there's a slim edition (NCBITaxon's taxslim) it's suggested
- `ontospy lib --bootstrap`: Dublin Core Terms, SKOS and VoID are read from addresses that work today (Dublin Core's site, SKOS's current namespace, LOV's copy of VoID)
- Fix: in the multi-page html, the page of a class with no triples of its own (one only referred to, eg a superclass defined in another ontology) showed the Turtle of another entity in its Implementation panel: whichever page was built before it. It now says that the entity is referred to but defined elsewhere. In FIBO BE, 53 class pages were affected
- Fix: saving an ontology to the library from `utils -d` failed if the library hadn't been used before; on first use the library's `config.ini` was written in the current folder rather than in `~/.ontospy`; and an ontology saved from an `https` address got a file name starting with `https:`

## Oct, 2026: v 2.7

- schema.org's `domainIncludes` and `rangeIncludes` are read in its `https://schema.org/` namespace too, which its current files use (eg version 30.1). Before, only `http://schema.org/` was, so the properties of a current schema.org file had no domains or ranges, and every class's Usage table listed all of them
- Multi-page html (`--type 2`, `html-complex`)
    - Much smaller output for large ontologies. Every page used to repeat the sidebar's full list of entities, and every class page the properties of all its superclasses in its Usage table, so the output grew with the square of the number of entities. Both are now written once, in `sidebar.js` and `usage.js` next to the pages, and shown in the browser. Only the chosen Bootswatch theme is copied, not all 14. Compared with 2.6: [Brick](https://brickschema.org/) 1.4.4 from 1.67 GB to 144 MB (and from 25s to 8s), schema.org from 432 to 36 MB, UCO from 324 to 42 MB, Pizza from 15 to 6 MB. [FOVT](http://purl.obolibrary.org/obo/fovt.owl) (12k classes) now builds in about 20s, after 27s loading, into 382 MB
    - The sidebar and the Usage tables need JavaScript, and `sidebar.js` and `usage.js` must stay next to the pages. Without JavaScript, the sidebar shows only its section headers. The docs still work when opened from disk (`file://`)
    - The statistics page shows the hierarchy (nested circles) and the density (bubbles) of the classes, properties and SKOS concepts, in place of the polar charts of the top classes and concepts. A click on an entity opens a drawer with its description, parents, domain and range and number of children, and a link to its page. The number of triples is shown as a number. A hierarchy too large to draw (over 20,000 circles, since an entity with several parents appears under each of them) is left out, with a note: FOVT's classes would need 221,000
    - A class with no properties at all no longer shows an empty Usage table
    - Lists in the entity pages (superclasses, shapes, instances, subproperties...) are indented, rather than their bullets sitting on the panel's border
    - Fix a JavaScript error on every shape page
- Interactive visualizations (D3 dendrogram, bubble chart, pack hierarchy)
    - Ported to d3 v7, bundled with Ontospy. d3 v2, d3 v3, jQuery 1.7.1 and slideReveal are removed
    - One side panel for the three, with back and close buttons. It shows what the multi-page html shows: see also, property types, a class's shapes, its Usage table and SHACL property shapes, and the ontology's metrics and namespaces. Links to entities that have no details (eg `owl:Thing`, `xsd:string`) are plain text
    - Bubble chart: the full name of an entity is shown on hover, and its short name inside the circle. Parents and children are labelled the same way, so `--preflabel` and `--preflang` apply to both. A class with several parents is one bubble, not one under each parent: on FOVT, 12k bubbles instead of 288k
    - Pack hierarchy: labels are shown only for the children of the circle in focus, so they no longer overlap. A click on the circle in focus, or on a leaf, opens the side panel. A breadcrumb shows where you are, and a click outside the circles zooms out
    - Fix the tabs' links when an ontology has no classes
- Fix two `SyntaxWarning: invalid escape sequence` messages printed on the first run after installing
- Custom templates (`jinja2env`): if you override the multi-page html's `sidebar.html`, `base.html`, `statistics.html` or `browser/browser_classinfo.html`, or the D3 templates, compare them with the new ones, which changed in structure
- [Examples](https://lambdamusic.github.io/ontospy-examples/): added schema.org 30.1 and Brick 1.4.4, which were too large for the site before. Now 35 ontologies, 327 MB in all

## Oct, 2026: v 2.6

- Loading
    - JSON-LD is parsed with rdflib's `Dataset` instead of the deprecated `ConjunctiveGraph`, which a future rdflib release will remove. JSON-LD loaded from a string or an open file no longer drops triples in named graphs
    - `.nt` files are parsed as N-Triples first, rather than as N3: faster, and without a warning per triple. The test suite's warnings go from about 4,200 to 34
    - Faster loading of large ontologies: superclasses, instances and classes are read with rdflib's graph API instead of a SPARQL query per entity, and entities are looked up by URI in an index instead of a scan. Building the model of [FOVT](http://purl.obolibrary.org/obo/fovt.owl) (12k classes) goes from 87s to 12s, after 14s parsing the file, so its total load time from 101s to 27s; [PATO](http://purl.obolibrary.org/obo/pato.owl) (9k classes) from 51s to 6s, after 7s parsing, so from 58s to 13s. Parsing, done by rdflib, is unchanged. SPARQL endpoints are queried as before [issue-44](https://github.com/lambdamusic/Ontospy/issues/44)
- SHACL
    - Shape pages show the shape's constraints in full: its targets, its constraints on the focus node (eg `sh:closed`), the shapes that use it, and a table of its property constraints (path, name and description, min and max count, value type, and the others, eg `sh:in`, `sh:pattern`, `sh:or`). Before, the table was filled only through a target class defined in the same file, so shapes targeting classes from other ontologies showed none
    - Implicit class targets are recognised: a class that is also a `sh:NodeShape` (as in [SPDX](https://spdx.org/rdf/3.0.1/spdx-model.ttl) or [QUDT](https://qudt.org/3.5.2/schema/shacl/qudt)) gets the shape's constraints. So are named (non-blank) property shapes
    - Class pages share the shape pages' table, fixing blank MIN and MAX columns, broken links and escaped `<br>` tags
    - Fix: the property information (type, description, range) was missing for all a shape's properties after the first one the ontology doesn't define
    - Faster: each class's constraints are read once, not again for each subclass
    - `OntoClass.shapedProperties` is removed: nothing used it. A class's shapes are in `OntoClass.all_shapes`, including those of implicit class targets, and its constraints in `OntoClass.shacl_constraints`
- Documentation generation (`gendocs`)
    - Removed four interactive visualizations: D3 Bar hierarchy, D3 Partition table, D3 Rotating cluster and the Sigma.js force-directed graph (`--type` 7 to 10). They drew the same class tree as the others, less legibly. Asking for one now fails with a message saying so; their numbers won't be reused for now. The six left keep their numbers: Html single page, Html multi page, Markdown, D3 Dendrogram, D3 Bubble chart and D3 Pack hierarchy
    - `--type` takes a visualization's ID as well as its number, eg `--type d3-dendogram`, and `--showtypes` lists both
    - Fix `--type 0` and `--type -1` (and 0 in the interactive menu) silently building the last visualizations instead of reporting an invalid choice
    - The package is about 2.5 MB smaller: the removed visualizations' libraries (Sigma.js) and some no visualization used (d3 v4, d3pie, tooltipster) are gone
    - SHACL shapes in the single-page html and the markdown docs, as in the multi-page html: a Shapes section (html) or a page per shape (markdown) with each shape's targets, the shapes that use it, its node constraints and a table of its property constraints, and the constraints table in each class's section or page
    - Single-page html: the page is as wide as the window, rather than about 48,000 pixels; a class tree wider than the page scrolls on its own
    - Single-page html: properties typed only `rdf:Property` get a section, under "Other properties". They were left out: eg QUDT's single page documented 1 of its 167 properties
    - Multi-page html: the Bootswatch themes load their Google Fonts over `https`, so the docs opened from disk (`file://`) use them too, instead of failing on a `//fonts.googleapis.com` address
- Command line
    - A source file that doesn't exist is reported as "File not found", instead of a parse error after trying every RDF serialization. `gendocs` and `ser` stop there and exit with an error, rather than carrying on with an empty graph (`gendocs` used to ask for a format and then write empty documentation)
    - `gendocs` loads the ontology before asking which visualization to build, so a source that fails to load stops it before the question
    - The local library (`ontospy lib`, `gendocs -l`, the shell) lists its files in alphabetical order ignoring case, eg `Brick.ttl` between `bfo.owl` and `cito.rdf` instead of before all the lowercase names
- Shell
    - Properties with no domain or range of their own show those inherited from their superproperties, marked "(inferred)", instead of `owl:Thing`, as the documentation has done since 2.4
    - `info inferred_usage` on a class also lists the properties whose domain or range is that class via a superproperty, under "Inferred from superproperties"
    - Fix the `visualize` command, which always answered "This command requires the ontodocs package"
- [Examples](https://lambdamusic.github.io/ontospy-examples/): added two ontologies that ship with SHACL shapes, SPDX 3.0.1 and the QUDT 3.5.2 schema; removed the DCAT-AP shapes, which constrain classes from other ontologies and so had little to browse. Now 33 ontologies

## Oct, 2026: v 2.5

- Namespaces
    - `Ontospy.namespaces`, and the namespaces section of the documentation, list only the prefixes an ontology uses or declares, plus `rdf`, `rdfs`, `owl` and `xsd`, instead of all of rdflib's ~30 defaults (brick, csvw, dcat, odrl, sosa...). Eg Pizza goes from 30 prefixes to 5. No qnames change
    - `add_namespace()` now also updates `Ontospy.namespaces`
    - SPARQL endpoints: queries send only the prefixes they use, instead of all of rdflib's defaults; eg a query on DBpedia went from 29 `PREFIX` lines to 11. Queries through `Ontospy.query()` can still use rdflib's well-known prefixes (`foaf:`, `schema:`...) without declaring them. If you call `rdflib_graph.query()` directly on an endpoint, declare the prefixes your query uses
- Documentation generation (`gendocs`)
    - Ontology metadata is listed in alphabetical order, each property once, and nested values such as an ontology's editors (blank nodes) are shown with their names and details instead of as node ids
- [Examples](https://lambdamusic.github.io/ontospy-examples/): a refreshed selection of 32 ontologies, adding widely used standards (PROV-O, DCAT 3, Dublin Core Terms, SKOS, SOSA/SSN, W3C ORG, ODRL, GeoSPARQL 1.1, BFO 2020, FIBO Business Entities, the COAR Resource Types thesaurus and the DCAT-AP SHACL shapes); the index shows more titles and descriptions, and opens each example in a new tab

## Oct, 2026: v 2.4

- Large and complex ontologies
    - Fix `RecursionError` on large ontologies, eg [FOVT](http://purl.obolibrary.org/obo/fovt.owl), and on class or property hierarchies with cycles or deep multiple inheritance. FOVT (12k classes) now loads in about 2 minutes, and its documentation builds [issue-142](https://github.com/lambdamusic/Ontospy/issues/142)
    - Faster loading: a SHACL query used to run once per class, it now runs once
    - Fix descriptions and labels whose value is a URI rather than a string, which crashed the documentation
- Properties
    - Properties with no domain or range of their own inherit those of their superproperties; the documentation shows them as "inferred from superproperties" instead of `owl:Thing`, and class "Usage" tables list them under the right class [issue-126](https://github.com/lambdamusic/Ontospy/issues/126)
    - Properties whose type is a subclass of a property type are recognised, eg in [Brick](https://brickschema.org/) `brick:tilt a brick:EntityProperty`, where `brick:EntityProperty rdfs:subClassOf owl:ObjectProperty` [issue-118](https://github.com/lambdamusic/Ontospy/issues/118)
    - A property's main type no longer depends on which of its types sorts first: eg Pizza's `hasBase` showed as `owl:FunctionalProperty`, now `owl:ObjectProperty`. Property pages list all of a property's types [issue-53](https://github.com/lambdamusic/Ontospy/issues/53)
    - Properties whose URIs differ only by case, eg FOAF's `givenname` and `givenName`, are no longer merged, and get a page each in the documentation
    - Fix blank-node ranges being added to a property's domains
- Documentation generation (`gendocs`)
    - The output folder is no longer emptied before generating the documentation: files are overwritten when needed, and Ontospy warns about files it didn't write. The new `--emptyfolder` option (`empty_folder=True` in Python) clears the folder first [issue-60](https://github.com/lambdamusic/Ontospy/issues/60), [issue-62](https://github.com/lambdamusic/Ontospy/issues/62)
    - Non-redundant trees for reasoned ontologies: with `--nonredundant`, a class isn't repeated under a parent when it's already under one of its subclasses. In Python, `ontologyClassTree(non_redundant=True)` and the other tree methods. Based on [pull-87](https://github.com/lambdamusic/Ontospy/pull/87) by Andrea Mignone
    - Metadata values that are URLs are shown as links [issue-61](https://github.com/lambdamusic/Ontospy/issues/61), and entities have a "See also" section for `rdfs:seeAlso` [issue-65](https://github.com/lambdamusic/Ontospy/issues/65)
    - Markdown: individual and concept pages are saved as `.md` again (they were `.ms` since 2022, so links to them were broken)
- [Examples](https://lambdamusic.github.io/ontospy-examples/) regenerated with this version; the index page now shows each ontology's title, description and counts

## Oct, 2026: v 2.3

- Namespace prefixes: the prefixes declared in an RDF file now win over rdflib's defaults. Since rdflib 7, an ontology declaring `schema:` for `http://schema.org/` was shown with `schema1:` names, because rdflib binds `schema` to `https://schema.org/` by default [issue-135](https://github.com/lambdamusic/Ontospy/issues/135)
- Load RDF from existing rdflib graphs, with the new `graph_obj` parameter [issue-111](https://github.com/lambdamusic/Ontospy/issues/111), based on the idea in [pull-114](https://github.com/lambdamusic/Ontospy/pull/114)
- Fix loading from open files (`file_obj`), broken since Python 3
- Paths, strings, open files and rdflib graphs can be combined when creating an `Ontospy` object
- Every `Ontospy` parameter is now documented: `help(ontospy.Ontospy)`
- Documentation generation (`gendocs`)
    - Custom templates: every visualization takes a `jinja2env` parameter, so you can override any of Ontospy's templates with your own, see "Customising the templates" in the docs [pull-138](https://github.com/lambdamusic/Ontospy/pull/138), answers [issue-140](https://github.com/lambdamusic/Ontospy/issues/140) and [issue-143](https://github.com/lambdamusic/Ontospy/issues/143)
    - Markdown: descriptions are no longer wrapped in HTML, so Markdown in them is rendered [pull-133](https://github.com/lambdamusic/Ontospy/pull/133), fixes [issue-64](https://github.com/lambdamusic/Ontospy/issues/64)
    - Markdown: the class pages list properties in Markdown tables instead of HTML [pull-137](https://github.com/lambdamusic/Ontospy/pull/137); descriptions with line breaks or `|` no longer break the tables, and multiple ranges are comma-separated
- Packaging: the licence is declared as an SPDX expression (`License-Expression: MIT`), replacing the deprecated licence classifier

## Oct, 2026: v 2.2

- Support Python 3.12+: replace the removed `SafeConfigParser` with `ConfigParser` [pull-144](https://github.com/lambdamusic/Ontospy/pull/144), fixes [issue-129](https://github.com/lambdamusic/Ontospy/issues/129) and [issue-141](https://github.com/lambdamusic/Ontospy/issues/141)
- Packaging: dependency minimum versions are now enforced on install (eg `rdflib>=6.0.0`), `pygments>=2.15`, and Python 3.10 or later is required; the source distribution (`.tar.gz`) can be installed again
- Fix `gendocs -i` (documenting individuals) failing with `TypeError: 'method' object is not iterable` on every template; the multi page HTML now has pages for individuals again [issue-145](https://github.com/lambdamusic/Ontospy/issues/145)
- Reorganise `ontospy/extras`: the interactive shell (`ontospy shell`) moves to `ontospy/shell`; the old, unmaintained experiments in `extras/hacks` move out of the package to a top-level `archive/` folder
- SPARQL endpoints
    - `load_sparql` now uses rdflib's `SPARQLStore`; pass credentials as a `(user, password)` tuple
    - Results are requested as JSON, which fixes the `Repeat node-elements inside property elements` error with Virtuoso endpoints such as DBpedia
    - `PREFIX` declarations in a query are moved to the graph namespaces, so endpoints don't receive them twice
- `Ontospy.query` takes a new `format` parameter: `list` (default, as before), `csv`, `json`, `txt`, `xml`, or `df` for a pandas DataFrame (requires `pandas`)
- Add `Ontospy.add_namespace(prefix, uri)` to bind or override a namespace prefix
- Entity triples are extracted with `graph.triples()` instead of a `CONSTRUCT` query, which some triplestores returned in unexpected formats
- Fix `RDFLoader.load_file` (missing `self` argument)
- Update the RDF validation services suggested when parsing fails
- Tests run with `pytest` instead of the unmaintained `nose`; CI runs on Python 3.10 to 3.14 [issue-131](https://github.com/lambdamusic/Ontospy/issues/131), incorporating [pull-130](https://github.com/lambdamusic/Ontospy/pull/130) and [pull-132](https://github.com/lambdamusic/Ontospy/pull/132)

## Nov, 2022: v 2.1.0

- D3 visualizations improvements
    - Split pages for different object types
    - Refactor code

## Oct, 2022: v 2.0.0

Full release of version 2. The main library API is the same, but various internals have changed hence this release may be backward-incompatible for users that have custom extensions using Ontospy's source. 

- Remove all Django dependencies, replaced with [Jinja2](https://jinja.palletsprojects.com/en/3.1.x/intro/#installation)
- Rename `ontodocs` module to `gendocs`
- Drop support for python2 
- Remove `setup.cfg` and universal build (only py3)
- Refactor code / clean up 
- Refactor `setup.py` 

## May, 2022: v 2.0.0-alpha

An alpha release of 2.0.0. More refactoring and code improvement is planned before the full 2.0.0 release!

- Merged additional SHACL support branch [pull-107](https://github.com/lambdamusic/Ontospy/pull/107)
- Fix error loading JSONLD graphs [issue-1416](https://github.com/lambdamusic/Ontospy/issues/102)
- Replace lov.okfn.org [issue-110](https://github.com/lambdamusic/Ontospy/issues/110)

## December, 2021: v 1.9.9.4

- Remove deprecated `Ontospy.__computeTopLayer`
- Refactor `Ontospy.get_class` and related methods so to have less duplicated code
  - Added `Ontospy.get_shapes`
- Refactor `Ontospy.nextClass` and related methods so to have less duplicated code
- Refactor `Ontospy.ontologyClassTree` and related methods so to have less duplicated code
- Improve `Ontospy.get_shapes` so that it enforces URI uniqueness only among shapes URIs. This sets the ground for [pull-107](https://github.com/lambdamusic/Ontospy/pull/107).  
- Refactor tests code and clean up tests rdf folder
  - Add `uco_monolithic.ttl` and `scigraph` for shapes tests

## December, 2021: v 1.9.9.3

- Fix bug: https://github.com/lambdamusic/Ontospy/issues/105

## November, 2021: v 1.9.9.2

- Add ability to extract individuals (instances) 
  - `-i` option from command line
  - `hide_individuals=False` parameter in `Ontospy`
- All gendocs visualizations updated so to handle instances
- Improve handling of multi-ontology graphs: ontologies list ordered alphabetically by default
- Add `format` parameter to `scan` command
- Fix for `--verbose` option 

## September, 2021: v 1.9.9

- add `pref_title` and `pref_language` options to ontospy
- update CLI to accept these parameters for documentation generation 
    * eg `ontospy gendocs -l --preflabel label` 
- improve all viz templates to use user provided titles 
- add `|linebreaks` to bestDescription method for better rendering
- various code improvements for tests


## July, 2019: v1.9.8.3

-  `gendocs` option: `no browser` prevents opening html viz in browser 
-  `gendocs -l` added as shortcut of `--lib`


## December, 2018: v1.9.8.1

-   ad hoc ordering of commands
-   examine becomes `scan`

## December, 2018: v1.9.8

-   small bug fixes
-   refactor action visualize / activated 'alpha' dataviz
    -   allow to pass viztype from command line
-   implicit/explicit classes and predicates switch `-x`
    -   this is useful to inspect a small RDF snippet for example too see what predicates are being used
-   option to show raw RDF data `-r`
-   improvements to `shell` command
-   namespaces printed out by default

## December, 2018: v1.9.7

-   removed support for Python 2
-   fixed issue with serialization print
-   comments all go to sterr by default
    => eg now easier to to `ontospy serialize foaf.rdf json-ld > ~/foaf.json`
-   embedded ontodocs plugin within main source code
    -   requires install with `[HTML]` flag
-   `utils` and `quickdocs` commands added to CLI
-   CLI: all commands when called default to HELP
-   fix bug for retrieving ontologies from online repos

## November, 2018: v1.9.6

-   refactoring and tested integration with ontodocs
-   allow calling dataviz (ontodocs) from CLI
-   bug fixing

## November, 2018: v1.9.5.2

-   bug fix for scan command

## October, 2018: v1.9.5.1

-   bug fix with urllib.parse.quote (python3)

## September, 2018: v1.9.5

-   `testjsonld` command: util to send a jsonld file to https://json-ld.org/playground/

## August, 2018: v1.9.4

-   refactor cli using subcommands
-   add utils to load RDF and serialize to another format
-   improve caching command (to clean up cached items folder)
-   print out ontospy version info only when VERBOSE = True
-   improve handling of JSONLD (issue with serializing jsonld https://github.com/RDFLib/rdflib-jsonld/issues/42)
-   rename OntoSpy to Ontospy
-   add schema.org domainIncludes and rangeIncludes properties for building domain and ranges (https://github.com/lambdamusic/Ontospy/pull/46)
-   add shaped properties test (https://github.com/lambdamusic/Ontospy/pull/47/commits/ce9c652bd58d42d2a4be4d2de381402561176e58_)

## June, 2018: v1.9.2

-   improved support for JSONLD \* https://github.com/RDFLib/rdflib/issues/436
-   add html5lib to requirements

## May, 2018: v1.9.1

-   improved ontospy.build\*entity_from_uri()
    -   can pass custom ontospy.RDF\*Entity class as argument
    -   example: see `tests/test_methods.test4`

## May, 2018: v1.9

Refactoring method names:

-   all 'extract*' methods renamed as 'build*' renamed as extract_all
-   build_entity_from_uri: extract all triples for a specific URI (even if not in model) and instantiate RDF_Entity() so that it can be queried further
-   x.rdfgraph renamed as x.rdflib_graph
-   x.serialize renamed as x.rdf_source
-   tidy up all tests code
-   ontospy properties returning entities: all renamed using the all\_\* pattern eg all_classes etc..

## March, 2018: v1.8.8

-   fix https://github.com/lambdamusic/Ontospy/issues/33
-   instances method for classes on-demand
-   simplified describe method
-   cli: no args shows help
-   fix reference to ontodocs
-   Merge pull request #37 from satra/patch-1

## June, 2017: v1.8.1

-   sparql support and renamed various methods etc…
-   added shapes

## April, 2017: v 1.8

- ontospy-docs created (all documentation moved to another notes file)
-   review command line interaction
-   provide simple example from python
-   complete setup.py and installation scripts requirements etc..
-   rename to ontospy-viz?
-   clean up init file! too many things there

## April, 2017: v1.7.7 

- remove VIZ stuff

## March, 2017: v1.7.6

-   wiki online
-   removed dependency on readline for non-shell usage

## February, 2017: v1.7.4

-   allow multi export to be passed a custom folder
    -   so that we can create a predefined ‘sample set’ of ontologies for docs
-   do another multi export with selected set of ontologies
-   publish new ontospy viz outputs
    -   take a selection of outputs from ontospy viz (only good ontologies)
    -   put online 
-   made a release without js interactive viz, but address all problems related to basic viz eg html rendering etc…
-   add entities-tree top level link (with sublinks?)
-   need an index.html file for each viz, not dashboard
-   footer bk color for dark themes must be removed [slate, darkly]
-   improved domain/range panel
-   add label panel or somewhere.. (for class)
-   from class button still looks weird
-   find a way to shorten long URIs, either preview them or add on the fly prefix namespaces @for later
-   clicking on ontology name open original url
-   clicking on ontospy goes to https://github.com/lambdamusic/Ontospy
-   add tree to properties too
-   allow to click on owl:Thing too to go to top level, create page for it
-   add tooltip to family tree diagram
-   bestDescription should join all comment/desc props
    \*\* (test using BFO)
-   clean up legacy exports
-   test update scripts for other d3 viz (for testing etc..)
-   set verbose default = False !
-   static files copy only things on demand (eg d3 only)

## November, 2016: v1.7.1

-   published 1.7.1 (see git for details)
-   updated docs
-   tested for python 3
-   removed dependency on github3.py
-   tested on python3
-   self.graphuri should be different from the SOURCE of the graph!
-   more refactoring in RDFLoader class
-   cli launcher for viz: check that args are passed correctly
-   cli launcher for shell: check that args are passed correctly
-   updated setup.py
-   fixed bugs with bin launchers
-   improved config.py for ontospy-viz
-   fixed bugs with viz
-   renamed VERSION.py
-   updated main for ontospy so to use click
    -   complete refactorin of code
    -   add way to print out more info
-   moved 'manager' actions into main ontospy launcher
-   ontologies listed by default in 2 columns
-   improved sparql-cli by upgrading to latest pygments
    -   works ok with local file being loaded in…


## September, 2016: v1.6.9

-   improved markdown export
-   applied all changes previously added to <dev> branch (eg slug)
    -   in theory dev branch is behind
-   added config.json to store visualization info
-   simplified action_visualize
-   added way to copy static files too
-   changed OWL:Thing to owl:Thing
-  Ontospy graph changes
-   added hide_base_schemas = True to Graph builder
    -   selectively decides whether to query for rdfs:, owl: classes/predicates etc.. [updated query too]
    -   improved verbose options to hide everywhere
- Turtlep-prompt.py
-   bootstrapped a way to load prompt completion dynamically from RDF files
-   removed number from slug fielnames (markdown export etc..)
-   ontospy -r <uri>: loads an interactive session only with that URI!


## August, 2016: v1.6.8

-   completed markdown export
-   added missing namespaces to entity-graphs
-   make export into folder <ontouri>/<viztype>/files..
-   generate MD files - started: done basic template and ontology one - @todo class, prop etc... - can do a tree? yes use ``` and outsup simple termnial tree structure
-   added pygments to dependencies - sudo pip install pygments -U [v 2.2 for turtle lexer]
-   Added turtle lexer to docs
-   removed domain/range from split view docs
-   added viz_splitter_multi to viz selection routine - split logic so to handle multi file saving
-   added inferred properties to viz_splitter_multi - layout still not very good @todo improve
-   'stats' method to ontograph object
-   .slug property to onto entity (filename-safe string)
-   moved all splitter templates to /splitter/.. - updated setup.py and django set up too
-   added all entities to splitter viz - removed all splitter to selection tool
-   started testing adding namespaces to ontology entity, so to make ontology annotations look better - done and it seem to work ok
-   started splitting files for entity-based split output
-   added search boxes
-   refined domain/range display of properties
-   updated diagram for entities with multiple parents
-   improved new splitter view - http://methvin.com/splitter/ [old release] - https://github.com/e1ven/jQuery-Splitter [updated for latest jquery]
-   added -o option for exporting to a file - eg python -m ontospy.ontospy -v -o ~/Desktop/
-   added simple graph family tree - http://thecodeplayer.com/walkthrough/css3-family-tree
-   cleaned up a bit the basic visualization
-   did basic splitter version of viz


## July, 2016: v1.6.7

-   fixed bug with dendogram json links - various other layout improvements to dendogram
-   raw_input fix
-   float number division fix
-   ConfigParser fix
-   unicode method fix
-   dict slicing fix
-   added 'viz_d3bubblechart'
-   updated VISUALIZATIONS_LIST catalog
-   refactored json tree building functions
-   added several other viz for experimenting
-   added standard way to add/test viz - eg >python -m ontospy.viz.viz_html
-   simplified way VISUALIZATIONS_LIST are managed - just import, give unique name and add
-   simplified way test_run for viz is accedded
    -   func = locals()["run"] # main func dynamically run_test_viz(func)
-   viz_d3packhierarchy: - basic working model for viz_d3packhierarchy
-   added new folder [viz]
-   added new static files dir structure in there - added to manifest file
-   remove support for Python 2.6 or less
-   manager: updated commands and dialogs too
-   ontospy: updated commands and shortcuts
-   loading an onto via import uri doesnt update the ls command - fixed
-   fixed bug with printTriples returning warnings
-   removed -l list from manager command
-   updated list command so to show also dates etc..
-   completed info inferred command
-   improved headings on info command
-   updated \_get_prompt
-   improved print outs of info colors
-   improved messages on info parents/descendants etc..
-   added domain_of_inferred = [] and range_of_inferred = [] to classes
-   improved \_printClassDomain and \_printClassRange in shell


## May, 2016: v1.6.6

-   added import command for local files too [from shell] - import web - import local - import repo
-   serialize at ontology level should serialize the whole thing
-   added GLOBAL_DISABLE_CACHE to init.py for testing cache-less
-   updated verbose output of ontology load
-   fixed error with display of domain/ranges not in ontospy entities - eg with schema.org 'dependencies'
*   removed 'display' command
*   added info options: ['toplayer', 'parents', 'children', 'ancestors', 'descendants']
*   added incremental search by passing a pattern
-   cleaned up ontospy.py and moved stuff into init.py
-   fixed ontospy.tests.load_local and ontospy.tests.load_remote
-   test fails with http://purl.org/dc/terms/AgentClass - fixed
-   foaf fails with inspect - fixed
-   moved zen quotes outside
-   improve inspect for ontologies - testing adding serialization section - other improvements
-   inspect ==\* info
-   added 'download' keyword facility
-   improved download
-   removed shell and tree commands
-   added ls <..> tree
-   Threading removed..
-   completed new inspect command
-   added better printdebug info, especially for bootstrap command
-   experimented with threads
-   add JSON LD stuff - https://github.com/RDFLib/rdflib-jsonld
-   _file_ command (contains rename and delete)
-   fixed bug with missing '/' in filenames
-   added _bootstrap_ command for empty repos
*   shell: add ARG to 'download' a specific model
    -   eg download http://www.rkbexplorer.com/ontologies/acm
-   added extra help from console run
-   added changelog on MD file
-   added a version-based caching mechanism
-   import from web feature expanded
-   added 'download' command
-   renamed 'quit' into 'q'
-   screencast
-   various other improvements
-   pyfiglet
-   removed render module
-   add commands for delete, rename from within shell
-   add commands for load from uri
-   add command for visualize


## February, 2016: v1.6.5

-   updated documentation with new template
    -   https://textblob.readthedocs.org/en/dev/
-   small updates to shell
-   show qname also for list
-   fixed error with all() method retuning complex objects
-   rationalized opts lists and help methods
-   refactored messages with help\_.. mechanism
-   added 'shell' command to shell
-   moved manager up one level...
-   added a temporary namespace abbreviation bsaed on file name
-   renamd utils to manager
-   added domain/range info to classes and properties
-   completed display of 'stats' and 'overview'
-   fixed bug with extra '/' in path
-   moved export stuff into -e (ran from main ontospy)
-   importer has become 'ontospy-utils'
-   added a routine to test different RDF serializations - eg so to address http://pliny.cch.kcl.ac.uk/ontology/base.owl
-   show namespaces
-   tree: no need to show IDs anymore - solves also inconsistency with N displayed within ls command
-   add find command - like ls, but with a pattern
-   updated print triples (defined locally)
-   refactored folder structure {core/, extras/}
-   renamed /importer and /exporter
-   printGenericTree>showtype
    -   [prob this is enough not to have to show top level items to trees]
-   updated API: tree / ls
-   fixed django loading error https://docs.djangoproject.com/en/dev/releases/1.7/#standalone-scripts
-   fixed bug with printing 2 columns results in one column with odd etc...
-   better support of library location updating
-   added delete operation
-   added pprint2columns to select ontology function
-   option to select a viz output
-   added basic d3 tree viz
-   fixed bug with 'next'
-   make models dir selectable by user
-   added ontospy-manager
-   simplified main ontospy a lot

## October, 2015: v1.6.4

-   ontospy-doc
-   added option to select from local / cache
-   added domain/range (with some limitations due to not all classes being rendered in ontospy eg owl or rdf ones )
-   added save on github option
-   viz: shows skos concepts too
-   changed 'repo' into 'library'
-   removed cached column from report
-   updated extraction of triples so that blank nodes are followed through
    -   eg `python -m ontospy.tools.genviz ~/.ontospy/models/time.owl`
-   in shell, added commands for toplayer, ancestors etc.....
-   first simple w3c like documentation page like `http://xmlns.com/foaf/spec/`
-   added python -m ontospy.tools.callviz ~/.ontospy/models/philosurfical_2010.owl
-   added a first django based templating mechanism
-   added hidden folder /.index/cache - updated code for creation
-   added server app
-   added simple test to generate a viz from a local file
    -   python -m ontospy.hacks.callviz
-   fixed error with http://ecoinformatics.org/oboe/oboe.1.0/oboe-core.owl when doing --import
-   tested out python webserver - idea: put all exports into folder which is then browsed as a server
-   make the readthedocs documentation the main one - rst, mkdown.. make it very minimal!
-   fixed error with ontospy-web circular imports - now ontospy-web is only standalone
-   updated how to and DOCUMENTATION import ontospy etc..
-   refactored all the code - cleaned up internal modules loading
    _ https://docs.python.org/2/tutorial/modules.html
    _ http://python-notes.curiousefficiency.org/en/latest/python_concepts/import_traps.html
-   fixed bug with --web urllib request
-   moved docs to top level
-   next command
-   various improvements
-   fixed error with pickling max recursion exceeded
-   redirects handling for any ontospy loading

## August, 2015, v1.6.3

-   added command to create/recreate all caches eg --rebuild
-   refined action_listlocal to include dates etc...
-   added actions for skos concepts
-   added support for SKOS
-   updated command line options
-   began adding localization for properties
-   @todo maybe serialize and triples should work only from within a currentEntity - so we can pass also args...
-   setup: added colorama https://pypi.python.org/pypi/colorama
-   added more shell functionalities
-   added new local .ontospy folder for data
-   tried pickling stuff


## June, 2015, v1.6

-   fixed docs errors
-   complete quick start examples in docs
-   added docs to https://readthedocs.org/projects/ontospy/
-   add new package to PyPi
-   did a first cut of documentation
-   removed pizza.ttl by default
-   add option to list local ontologies
-   add command line command to list prefix.cc stuff
-   new namespaces catalog script
-   tested import paths
-   installed in local and it seems to work!
-   completed checking the old tests
-   fixed testing of lode and frbroo
-   added new test for sparql endpoints
-   added more methods on Ontology class i.e. what do we want from it? - get all classes it defines - get all properties it defines
-   test connecting to a sparql endpoint - how to query an endpoint? are the same sparql functions useful? - https://lawlesst.github.io/notebook/rdflib-stardog.html
-   started basic integration of sparql
-   matcher: - match not only classes but also properties against each other - better command line arguments - verbose mode too
-   command line add option for printing label
-   get label method: - get the english one by default! - so try to the matching with CIDOC
*   added colors and labels to tree printing
*   matcher.py : pass two ontologies, match classes
*   fixed ERROR in foaf etc.. with recursive methods
-   cleaned up namespaces
-   removed duplicates in foaf - due to entities being defined more than once with different Class predicate (e.g. RDF or OWL)
-   added v.2 to github DEV branch - from now on use branches to do development! - master is still the most recent active version..
-   added all command line support
-   fixed error loading http://www.cidoc-crm.org/rdfs/cidoc_crm_v5.0.2.rdfs
-   split up annotation props vs others using rdftype val
-   added timing info
-   get domain and ranges info for objprops - attached also to classes
-   added method to run sparql query
-   optimise the allsupers/subs methods -- they really slow down queries!
-   added PARENTS/CHILDREN as the immediate relatives - then DESCENDANTS/ANCESTORS which are calculated at run time - e.g. from class / -- get parent / --recurse up until top!


## Mar, 2015, v1.1

-   all supers / all subs - still using the SPARQL stuff for now. Easier..
-   added tree info for properties too
-   better API = load then scan to get ontologies
-   progress with ontospy3 - can handle multiple ontologies - added test RDF file in folder
-   started adding docs using sphynx
-   Fixed issue with missing templates for webviz - added data folder to manifest file - changed location of viz file to home folder (cross platform)
-   updated the import path and removed the `vocabs` library - now the best way to import should be this:
-   added tests - python test_simple.py
-   on uri2nicestring method, if the uri matches exactly a namespace it is not shortened [issue deriving from NPG portal]

## January, 2015, v1.0

-   updated uri2niceString : Literals are returned as quoted strings
-   updated generation of dict representation of classes: both pred and obj are shortened using uri2niceString
-   began work on ontospy v.2 - done ontology loading bit
-   removed utilsRDF

## October, 2014, v0.8

-   installed package on Pypi
-   added executable: 'sketchonto' (generated via distutils)
-   sketch: added shortcuts - (sub == rdfs:subClassOf) (class == owl:Class)
-   sketch: added commands for a default_sketch
-   added Sketch utility
-   added a dot file export mechanism - so that we can open this stuff quickly in omniGraffle - http://paco.to/2004/omnigraffle-and-graphviz - http://en.wikipedia.org/wiki/DOT_(graph_description_language)
-   refactored ontology loading routine

## July, 2014: v0.5

-   added webViz method that integrates d3 stuff - to be tested more! - added the tree view template too - but data format isn't finished yet (ps check also http://bl.ocks.org/mbostock/4063570) http://bl.ocks.org/mbostock/4339184

## Jan, 2014: v0.1

Ideally, here's what I want to do:

-   load an ontology e.g. a model
-   internalize the ontology, and be able to query a knowledge base (or the same ontology file) using that model - e.g. autocomplete on properties (=dont have to remember all the model details) - e.g. introspection kind of stuff
