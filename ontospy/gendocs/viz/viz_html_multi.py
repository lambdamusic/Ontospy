# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
#
#
# ==================
# VIZ HTML MULTI - html visualization with multiple files, one per entity
# ==================
#
# The sidebar's list of entities is written once, in sidebar.js, and built in the browser
# (templates/html-multi/sidebar.html), rather than repeated in every page, which made the
# output grow with the square of the number of entities: 1.6 GB for Brick, 27 GB for
# FOVT (backlog #21). The same for the Usage tables of the class pages, in usage.js.

import os, sys
import json

from ..utils import *
from ..actions import *
from ..viz_factory import VizFactory
from ...core.utils import uri2niceString, slugify, firstStringInList
from rdflib import URIRef
from rdflib.namespace import DC, DCTERMS, FOAF, OWL, RDFS
from pygments.formatters import HtmlFormatter



def is_class_defined_as_shacl_node_shape(entity) -> bool:
    """This function identifies all RDFS or OWL Classes that define themselves as SHACL Node Shapes."""
    is_NodeShape = False
    is_Class = False

    # check if the entity is a NodeShape
    for triple in entity.rdflib_graph.triples((entity.uri, RDF.type, SH.NodeShape)): is_NodeShape = True
    if is_NodeShape == False:
        return False

    # check if the entity is a SHACL Class (i.e. an OWL Class or RDFS Class)
    for triple in entity.rdflib_graph.triples((entity.uri, RDF.type, OWL.Class)): is_Class = True
    if is_Class == False:
        for triple in entity.rdflib_graph.triples((entity.uri, RDF.type, RDFS.Class)): is_Class = True

    return (is_NodeShape and is_Class)


def sidebar_js(g):
    """The entities of the sidebar, as a script defining SIDEBAR: for each section a list
    of [id, title, page (without .html), qname], the qname left out when it's the title;
    and "deprecated", the ids of the entities marked owl:deprecated (backlog #61)"""
    def entries(entities):
        out = []
        for e in entities:
            entry = [e.id, e.title, e.slug]
            if e.qname != e.title:
                entry.append(e.qname)
            out.append(entry)
        return out
    data = {
        "classes": entries(g.all_classes),
        "properties": entries(g.all_properties),
        "concepts": entries(g.all_skos_concepts),
        "shapes": entries(g.all_shapes),
        "individuals": entries(g.all_individuals),
    }
    data["deprecated"] = [e.id for entities in (g.all_classes, g.all_properties, g.all_skos_concepts,
                                                g.all_shapes, g.all_individuals)
                          for e in entities if e.deprecated]
    # "</" escaped, in case the file is ever inlined in a <script>
    return ("var SIDEBAR = %s;\n" % json.dumps(data, ensure_ascii=False)).replace("</", "<\\/")


def usage_groups(c):
    """The ids of the classes whose properties make up the Usage table of class c, in
    order: c, its ancestors, then owl:Thing (properties with no domain); only those
    with properties"""
    return [k.id for group in c.domain_of_inferred for k, v in group.items() if v]


def usage_js(g):
    """The rows of the Usage tables of the class pages, as a script defining USAGE:

    {"groups": {class id: [title, qname, page (without .html), [property ids]]},
     "props": {property id: [title, qname, page, rdf type, description,
                             [[range page or None, title, qname], ...]]},
     "deprecated": [pages of the deprecated entities among them]}

    Written once, rather than a table on every class page that repeated the properties
    of the top classes: on FOVT 377 KB of a 400 KB page (backlog #21). A page names its
    groups (usage_groups) and builds the table in the browser (custom/js/usage.js)."""
    groups, props = {}, {}
    deprecated = set()  # pages of the deprecated classes, properties and ranges (backlog #61)

    def note(x):
        if getattr(x, "deprecated", False) and not getattr(x, "ext_model", False):
            deprecated.add(x.slug)

    for c in g.all_classes:
        for group in c.domain_of_inferred:
            for k, v in group.items():
                if v and k.id not in groups:
                    groups[k.id] = [k.title, k.qname, k.slug, [p.id for p in v]]
                    note(k)
                    for p in v:
                        if p.id not in props:
                            ranges = p.ranges or p.ranges_inferred
                            props[p.id] = [p.title, p.qname, p.slug, p.rdftype_qname,
                                           p.bestDescription() or "",
                                           [[None if r.ext_model else r.slug, r.title, r.qname]
                                            for r in ranges]]
                            note(p)
                            for r in ranges:
                                note(r)
    data = {"groups": groups, "props": props, "deprecated": sorted(deprecated)}
    return ("var USAGE = %s;\n" % json.dumps(data, ensure_ascii=False)).replace("</", "<\\/")



# The most circles the statistics page's pack chart draws. The pack repeats an entity
# under each of its parents, so with multiple inheritance it can far outgrow the number
# of entities: 221k circles for FOVT's 12k classes, which kept the page from loading
# (backlog #45). Above this, the chart is left out, with a note.
MAX_PACK_NODES = 20000


def _count_nodes(tree):
    return 1 + sum(_count_nodes(x) for x in tree.get("children", []))


def _without(nodes, ids):
    """A chart tree (build_D3treeStandard, build_D3bubbleChart) without the entities in
    ids: each is dropped, and its children take its place, so they stay in the chart"""
    out = []
    for d in nodes:
        if d["objid"] in ids:
            out += _without(d.get("children", []), ids)
        elif "children" in d:
            d = dict(d, children=_without(d["children"], ids))
            if not d["children"]:  # all of them deprecated: a leaf now
                del d["children"]
                d.setdefault("size", 1)
            out.append(d)
        else:
            out.append(d)
    return out


def _deprecated_ids(g):
    return {e.id for entities in (g.all_classes, g.all_properties, g.all_skos_concepts)
            for e in entities if e.deprecated}


def statistics_charts(g, max_pack_nodes=MAX_PACK_NODES):
    """For the Overview: (key, label, bubble chart tree, pack tree, number of pack nodes)
    for each kind of entity the graph has, built as for the D3 vizs; the pack tree is None
    when it has more than max_pack_nodes. Deprecated entities are left out (backlog #66):
    the charts show the shape of the current hierarchy"""
    deprecated = _deprecated_ids(g)
    out = []
    for key, label, toplayer, root in [
            ("classes", "Classes", g.toplayer_classes, "owl:Thing"),
            ("properties", "Properties", g.toplayer_properties, "Properties"),
            ("concepts", "Concepts", g.toplayer_skos, "Concepts")]:
        if not toplayer:
            continue
        bubble = _without(build_D3bubbleChart(0, 99, 1, toplayer), deprecated)
        pack = _without(build_D3treeStandard(0, 99, 1, toplayer), deprecated)
        if not pack:  # all deprecated
            continue
        pack = {'children': pack, 'name': root, 'id': "None"}
        nodes = _count_nodes(pack)
        out.append((key, label, {'children': bubble, 'name': root, 'id': "None"},
                    pack if nodes <= max_pack_nodes else None, nodes))
    return out


def entity_info(g, max_description=None):
    """For the drawer of the charts, the basics of each entity, by kind and id:

        [title, qname, page (without .html), description, [parent ids], [child ids],
         URI, label]

    plus, for properties, [domains] and [ranges], each as [id or None, name]. `URI` is 0
    when the qname
    expands to it with "namespaces" ({prefix: namespace}), which saves most of their size;
    `label` (rdfs:label, skos:prefLabel) is 0 when there's none, 1 when it's the
    qname's local name, as for most of schema.org's (backlog #68). Also
    "deprecated", the ids of the deprecated entities.

    The description is in full, unless max_description (characters) is given: on
    schema.org that adds 60 KB"""
    namespaces = {prefix: str(uri) for prefix, uri in g.namespaces}

    def short(text):
        text = "\n".join(" ".join(line.split()) for line in (text or "").strip().splitlines())
        if max_description and len(text) > max_description:
            text = text[:max_description].rsplit(" ", 1)[0] + "…"
        return text

    def named(entities):
        # an entity of the graph, or a URI outside it (eg xsd:string)
        return [[e.id, e.title] if hasattr(e, "id") else [None, uri2niceString(e, g.namespaces)]
                for e in entities]

    def uri(e):
        prefix, _, local = e.qname.rpartition(":")
        return 0 if prefix in namespaces and namespaces[prefix] + local == str(e.uri) else str(e.uri)

    def label(e):
        text = str(e.bestLabel(qname_allowed=False))
        return 1 if text and text == e.qname.rpartition(":")[2] else (text or 0)

    def info(e):
        return [e.title, e.qname, e.slug, short(e.bestDescription()),
                [p.id for p in e.parents()], [c.id for c in e.children()],
                uri(e), label(e)]

    return {
        "classes": {c.id: info(c) for c in g.all_classes},
        "properties": {p.id: info(p) + [named(p.domains), named(p.ranges)] for p in g.all_properties},
        "concepts": {c.id: info(c) for c in g.all_skos_concepts},
        "deprecated": sorted(_deprecated_ids(g)),
        "namespaces": namespaces,
    }

ONTOLOGY_TITLE_PREDICATES = [DCTERMS.title, DC.title, RDFS.label]
ONTOLOGY_DESCRIPTION_PREDICATES = [DCTERMS.abstract, DCTERMS.description, DC.description, RDFS.comment]


def _best_value(o, predicates):
    """The best literal of the first predicate that has one, in the graph's preferred
    language (see `firstStringInList`); or "" """
    for p in predicates:
        values = [v for v in o.getValuesForProperty(p) if str(v).strip()]
        if values:
            return str(firstStringInList(values, o._pref_lang)).strip()
    return ""


# OWL's own properties of an ontology, about its versions (backlog #67): a section of
# its panel apart from the Metadata, as are the imports
VERSION_PREDICATES = [OWL.versionInfo, OWL.versionIRI, OWL.priorVersion,
                      OWL.backwardCompatibleWith, OWL.incompatibleWith]


# who made an ontology (backlog #67): a section of its panel apart from the Metadata.
# Attribution vocabularies vary: a property not listed here stays in the Metadata.
CREDIT_PREDICATES = [DCTERMS.creator, DC.creator, FOAF.maker,
                     URIRef("http://schema.org/author"), URIRef("https://schema.org/author"),
                     URIRef("http://schema.org/creator"), URIRef("https://schema.org/creator"),
                     DCTERMS.contributor, DC.contributor, DCTERMS.publisher, DC.publisher,
                     DCTERMS.rightsHolder]


class OntologyInfo(object):
    """An ontology of the graph, for the Overview and Ontologies pages (backlog #62): its
    title and description, the entities it defines, by kind, its imports,
    versions and credits, and the rest of its metadata (backlog #67)"""

    def __init__(self, ontology):
        self.ontology = ontology
        self.uri = ontology.uri
        self.title = _best_value(ontology, ONTOLOGY_TITLE_PREDICATES) or str(ontology.uri)
        self.description = _best_value(ontology, ONTOLOGY_DESCRIPTION_PREDICATES)
        self.anchor = "ontology-" + slugify(str(ontology.uri))
        self.entities = {kind: [] for kind, _ in ENTITY_KINDS}
        # [(URI, the OntologyInfo if in the graph, else None)], by ontologies_info()
        self.imports = []
        # [(property qname, value, the OntologyInfo it names if in the graph, else None)], idem
        self.versions = []
        self.source = ""  # its RDF, highlighted, set by the viz

    def _qnames(self, predicates):
        return {self.ontology._build_qname(p) for p in predicates}

    def credits(self):
        """its creators, contributors, publisher, as metadata() gives them"""
        credit = self._qnames(CREDIT_PREDICATES)
        return [(prop, values) for prop, values in self.ontology.metadata() if prop in credit]

    def metadata(self):
        """its metadata, without the imports, versions and credits, which have their own
        sections"""
        apart = self._qnames(VERSION_PREDICATES + [OWL.imports] + CREDIT_PREDICATES)
        return [(prop, values) for prop, values in self.ontology.metadata() if prop not in apart]

    @property
    def count(self):
        return sum(len(x) for x in self.entities.values())


# the kinds of entities an ontology can define, in the order of the navbar
ENTITY_KINDS = [("classes", "all_classes"), ("properties", "all_properties"),
                ("concepts", "all_skos_concepts"), ("shapes", "all_shapes")]


def ontologies_info(g):
    """The ontologies of the graph, each with the entities it defines, for the Overview and
    Ontologies pages (backlog #62): (the ontologies, sorted by URI; the entities defined in
    none of them, by kind).

    An entity is defined by the ontology its rdfs:isDefinedBy names, else by the ontology
    whose URI is the longest prefix of its own (its namespace); else by none, eg a
    superclass from another ontology that the graph only refers to."""
    infos = [OntologyInfo(o) for o in sorted(g.all_ontologies, key=lambda o: str(o.uri))]
    by_uri = {str(i.uri).rstrip("/#"): i for i in infos}
    elsewhere = {kind: [] for kind, _ in ENTITY_KINDS}
    for kind, attr in ENTITY_KINDS:
        for e in getattr(g, attr):
            owner = None
            for d in sorted(e.getValuesForProperty(RDFS.isDefinedBy)):
                owner = owner or by_uri.get(str(d).rstrip("/#"))
            if owner is None:
                prefixes = [u for u in by_uri if str(e.uri).startswith(u)]
                if prefixes:
                    owner = by_uri[max(prefixes, key=len)]
            (owner.entities[kind] if owner else elsewhere[kind]).append(e)
    # an import (or a prior version) names an ontology by its URI, or its version IRI (as
    # FIBO's modules do)
    by_import = dict(by_uri)
    for i in infos:
        for v in i.ontology.rdflib_graph.objects(i.uri, OWL.versionIRI):
            by_import.setdefault(str(v).rstrip("/#"), i)
    for i in infos:
        i.imports = [(u, by_import.get(str(u).rstrip("/#")))
                     for u in sorted(i.ontology.rdflib_graph.objects(i.uri, OWL.imports), key=str)]
        i.versions = []
        for p in VERSION_PREDICATES:
            for v in sorted(i.ontology.rdflib_graph.objects(i.uri, p), key=str):
                named = by_import.get(str(v).rstrip("/#")) if isinstance(v, URIRef) else None
                i.versions.append((i.ontology._build_qname(p), v, named if named is not i else None))
    return infos, elsewhere


class KompleteViz(VizFactory):
    """

    """


    def __init__(self, ontospy_graph, title="", theme="", *args, non_redundant=False, **kwargs):
        """
        Init

        non_redundant: in the tree pages, leave out children that are also descendants
        of another child, eg for reasoned graphs (PR #87)
        """
        super(KompleteViz, self).__init__(ontospy_graph, title, *args, **kwargs)
        self.non_redundant = non_redundant
        self.theme = validate_theme(theme)
        # only the chosen Bootswatch theme, not all of them
        self.static_files = [
                "custom",
                "libs/bootswatch3_2/" + self.theme,
                "libs/bootswatch3_2/fonts",
                "libs/bootstrap-3_3_7-dist",
                "libs/jquery/1_12_4/",
                "libs/chartjs-2_4_0",
                "libs/d3-v7"
                ]

    def _buildTemplates(self):
        """
        OVERRIDING THIS METHOD from Factory
        """
        # SIDEBAR - the entities, for all pages
        self._save2File(sidebar_js(self.ontospy_graph).encode("utf-8"), "sidebar.js", self.output_path)
        # USAGE - the properties of each class, for the Usage tables of the class pages
        self._save2File(usage_js(self.ontospy_graph).encode("utf-8"), "usage.js", self.output_path)

        # the ontologies of the graph and the entities each defines, for the Overview and
        # the Ontologies page (backlog #62)
        ontologies, elsewhere = ontologies_info(self.ontospy_graph)
        for o in ontologies:
            o.source = self.highlight_code(o.ontology).get("pygments_code", "")

        # the ontologies' panels, and the charts' data (backlog #62)
        ontology_context = {"ontologies": ontologies, "elsewhere": elsewhere,
                            "pygments_code_css": HtmlFormatter().get_style_defs(".highlight")}
        charts = statistics_charts(self.ontospy_graph)

        def charts_context(chart):
            """the data the hierarchy ("pack") or density ("bubble") chart needs; "</"
            escaped, since it goes in a <script>"""
            if not charts:
                return {}
            return {
                "CHARTS": [(key, label) for key, label, _, _, _ in charts],
                "CHARTS_DATA": json.dumps(
                    {key: {"bubble": bubble} if chart == "bubble" else {"pack": pack, "pack_nodes": nodes}
                     for key, _, bubble, pack, nodes in charts},
                    ensure_ascii=False).replace("</", "<\\/"),
                "ENTITY_INFO": json.dumps(
                    entity_info(self.ontospy_graph), ensure_ascii=False).replace("</", "<\\/"),
            }

        # LANDING PAGE (index.html) - the ontologies (one: its panel; several: a summary),
        # the entity hierarchy, the namespaces
        contents = self._renderTemplate("html-multi/index.html", extraContext=dict(
            ontology_context, theme=self.theme, **charts_context("pack")))
        main_url = self._save2File(contents, "index.html", self.output_path)

        # ONTOLOGIES - a panel per ontology, for several; for one, its panel is on the
        # landing page, and this page redirects there so that links keep working
        if len(ontologies) > 1:
            contents = self._renderTemplate("html-multi/ontologies.html", extraContext=dict(
                ontology_context, theme=self.theme))
        else:
            contents = self._renderTemplate("html-multi/redirect.html", extraContext={
                "target": "index.html", "target_name": "the home page"})
        self._save2File(contents, "ontologies.html", self.output_path)

        # STATISTICS - the triples, the entities by type, the entity density
        contents = self._renderTemplate("html-multi/statistics.html", extraContext=dict(
            theme=self.theme, **charts_context("bubble")))
        self._save2File(contents, "statistics.html", self.output_path)

        browser_output_path = self.output_path

        # ENTITIES A-Z
        extra_context = {"ontograph": self.ontospy_graph, "theme": self.theme}
        contents = self._renderTemplate("html-multi/browser/browser_entities_az.html", extraContext=extra_context)
        FILE_NAME = "entities-az.html"
        self._save2File(contents, FILE_NAME, browser_output_path)



        if self.ontospy_graph.all_classes:

            # CLASSES = ENTITIES TREE
            extra_context = {"ontograph": self.ontospy_graph, "theme": self.theme,
                            "treetype" : "classes",
                'treeTable' : formatHTML_EntityTreeTable(self.ontospy_graph.ontologyClassTree(self.non_redundant))}
            contents = self._renderTemplate("html-multi/browser/browser_entities_tree.html", extraContext=extra_context)
            FILE_NAME = "entities-tree-classes.html"
            self._save2File(contents, FILE_NAME, browser_output_path)

            # BROWSER PAGES - CLASSES ======

            for entity in self.ontospy_graph.all_classes:
                extra_context = {"main_entity": entity,
                                "main_entity_type": "class",
                                "theme": self.theme,
                                "ontograph": self.ontospy_graph,
                                "usage_groups": usage_groups(entity)
                                }
                extra_context.update(self.highlight_code(entity))
                contents = self._renderTemplate("html-multi/browser/browser_classinfo.html", extraContext=extra_context)
                FILE_NAME = entity.slug + ".html"
                self._save2File(contents, FILE_NAME, browser_output_path)


        if self.ontospy_graph.all_properties:

            # PROPERTIES = ENTITIES TREE
            extra_context = {"ontograph": self.ontospy_graph, "theme": self.theme,
                            "treetype" : "properties",
                'treeTable' : formatHTML_EntityTreeTable(self.ontospy_graph.ontologyPropTree(self.non_redundant))}
            contents = self._renderTemplate("html-multi/browser/browser_entities_tree.html", extraContext=extra_context)
            FILE_NAME = "entities-tree-properties.html"
            self._save2File(contents, FILE_NAME, browser_output_path)

            # BROWSER PAGES - PROPERTIES ======

            for entity in self.ontospy_graph.all_properties:
                extra_context = {"main_entity": entity,
                                "main_entity_type": "property",
                                "theme": self.theme,
                                "ontograph": self.ontospy_graph
                                }
                extra_context.update(self.highlight_code(entity))
                contents = self._renderTemplate("html-multi/browser/browser_propinfo.html", extraContext=extra_context)
                FILE_NAME = entity.slug + ".html"
                self._save2File(contents, FILE_NAME, browser_output_path)


        if self.ontospy_graph.all_skos_concepts:

            # CONCEPTS = ENTITIES TREE

            extra_context = {"ontograph": self.ontospy_graph, "theme": self.theme,
                            "treetype" : "concepts",
                'treeTable' : formatHTML_EntityTreeTable(self.ontospy_graph.ontologyConceptTree(self.non_redundant))}
            contents = self._renderTemplate("html-multi/browser/browser_entities_tree.html", extraContext=extra_context)
            FILE_NAME = "entities-tree-concepts.html"
            self._save2File(contents, FILE_NAME, browser_output_path)

            # BROWSER PAGES - CONCEPTS ======

            for entity in self.ontospy_graph.all_skos_concepts:
                extra_context = {"main_entity": entity,
                                "main_entity_type": "concept",
                                "theme": self.theme,
                                "ontograph": self.ontospy_graph
                                }
                extra_context.update(self.highlight_code(entity))
                contents = self._renderTemplate("html-multi/browser/browser_conceptinfo.html", extraContext=extra_context)
                FILE_NAME = entity.slug + ".html"
                self._save2File(contents, FILE_NAME, browser_output_path)


        if self.ontospy_graph.all_shapes:

            # SHAPES = ENTITIES TREE

            extra_context = {"ontograph": self.ontospy_graph, "theme": self.theme,
                            "treetype" : "shapes", 'treeTable' : formatHTML_EntityTreeTable(self.ontospy_graph.ontologyShapeTree(self.non_redundant)) }
            contents = self._renderTemplate("html-multi/browser/browser_entities_tree.html", extraContext=extra_context)
            FILE_NAME = "entities-tree-shapes.html"
            self._save2File(contents, FILE_NAME, browser_output_path)

            # BROWSER PAGES - SHAPES ======

            for entity in self.ontospy_graph.all_shapes:

                # Check entities if they are SHACL NodeShapes and OWL Classes
                if is_class_defined_as_shacl_node_shape(entity):
                    # locate the class, and replace the parents/children for the tree-diagram
                    for c in self.ontospy_graph.all_classes:
                        if c.uri == entity.uri:
                            entity.parents = c.parents
                            entity.children = c.children

                extra_context = {"main_entity": entity,
                                "main_entity_type": "shape",
                                "theme": self.theme,
                                "ontograph": self.ontospy_graph
                                }
                extra_context.update(self.highlight_code(entity))
                contents = self._renderTemplate("html-multi/browser/browser_shapeinfo.html", extraContext=extra_context)
                FILE_NAME = entity.slug + ".html"
                self._save2File(contents, FILE_NAME, browser_output_path)



        if self.ontospy_graph.all_individuals:

            # INDIVIDUALS (FLAT) TREE

            extra_context = {
                    "ontograph": self.ontospy_graph, 
                    "theme": self.theme,
                    "treetype" : "individuals",
                    'treeTable' : formatHTML_EntityTreeTable(self.ontospy_graph.ontologyIndividualsTree())}
            contents = self._renderTemplate("html-multi/browser/browser_entities_tree.html", extraContext=extra_context)
            FILE_NAME = "entities-tree-individuals.html"
            self._save2File(contents, FILE_NAME, browser_output_path)
            
            # BROWSER PAGES - CLASSES ======
            for entity in self.ontospy_graph.all_individuals:
                extra_context = {"main_entity": entity,
                                "main_entity_type": "individual",
                                "theme": self.theme,
                                "ontograph": self.ontospy_graph
                                }
                extra_context.update(self.highlight_code(entity))
                contents = self._renderTemplate(
                        "html-multi/browser/browser_individualinfo.html",
                        extraContext=extra_context)
                FILE_NAME = entity.slug + ".html"
                self._save2File(contents, FILE_NAME, browser_output_path)


        return main_url




class KompleteVizMultiModel(KompleteViz):
    """
    Specialized version that supports customizing where the static url / folder are.

    The idea is to pass a location which can be shared by multiple html outputs. (eg multiple html-complex ontology folders)

    eg

    python -m ontospy.viz.scripts.export_all -o ~/Desktop/test2/ --theme random
    """


    def __init__(self, ontospy_graph, title="", theme="", static_url="", output_path_static="", **kwargs):
        """
        Init
        """
        super(KompleteVizMultiModel, self).__init__(ontospy_graph, title, theme, **kwargs)
        self.static_files = ["custom", "libs"]
        self.theme = validate_theme(theme)
        self.static_url = static_url  # eg "../static"
        self.output_path_static = output_path_static  # eg full path to a top level
        # note: the following serves to make sure self.static_url is passed correctly
        self.basic_context_data = self._build_basic_context()






# if called directly, for testing purposes pick a random ontology

if __name__ == '__main__':

    TEST_ONLINE = False
    try:

        g = get_onto_for_testing(TEST_ONLINE)

        v = KompleteViz(g, title="", theme=random_theme())
        v.build()
        v.preview()

        sys.exit(0)

    except KeyboardInterrupt as e:  # Ctrl-C
        raise e
