# !/usr/bin/env python
#  -*- coding: UTF-8 -*-

from colorama import Fore, Style
import rdflib
import rdflib.collection
from itertools import count
# http://stackoverflow.com/questions/8628123/counting-instances-of-a-class

from . import *
from .utils import *


def _walk_hierarchy(start, next_entities):
    """ depth-first walk from <start> via <next_entities> (eg parents), in pre-order and
    without duplicates; each entity is expanded once, so cycles terminate """
    out, seen = [], set()
    stack = list(reversed(next_entities(start)))
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
        stack.extend(reversed(next_entities(x)))
    return out


class RdfEntity(object):
    """
    Pythonic representation of an RDF resource - normally not instantiated but used for
    inheritance purposes

    <triples> : a structure like this:
    [(rdflib.term.URIRef(u'http://xmlns.com/foaf/0.1/OnlineChatAccount'),
      rdflib.term.URIRef(u'http://www.w3.org/2000/01/rdf-schema#comment'),
      rdflib.term.Literal(u'An online chat account.')),
     (rdflib.term.URIRef(u'http://xmlns.com/foaf/0.1/OnlineChatAccount'),
      rdflib.term.URIRef(u'http://www.w3.org/2000/01/rdf-schema#subClassOf')]

    """

    _ids = count(0)

    def __repr__(self):
        return "<Ontospy: RdfEntity object for uri *%s*>" % (self.uri)

    def __init__(self,
                 uri,
                 rdftype=None,
                 namespaces=None,
                 ext_model=False,
                 is_Bnode=False,
                 pref_title="qname",
                 pref_lang="en",
                 ):
        """
        Init ontology object. Load the graph in memory, then setup all necessary attributes.

        2017-07-23
        ext_model: flag to mark entities that are instantiated but are not part
        of the main model (eg xsd:String range values)
        is_Bnode: flag to identify Bnodes
        """
        self.id = next(self._ids)

        self.uri = uri  # rdflib.Uriref

        self.locale = inferURILocalSymbol(self.uri)[0]
        self.ext_model = ext_model
        self.is_Bnode = is_Bnode
        self._pref_title = pref_title
        self._pref_lang = pref_lang

        self.rdftype = rdftype
        self.triples = None
        self.rdflib_graph = rdflib.Graph()
        self.namespaces = namespaces or []
        self.all_shapes = []

        self.qname = self._build_qname()
        self.rdftype_qname = self._build_qname(rdftype)

        # PS default slug gets overridden later for typed entities
        self.slug = "entity-" + slugify(self.qname)

        self._children = []
        self._parents = []
        self._instance_of = []
        # self.siblings = []

    def rdf_source(self, format="turtle"):
        """ xml, n3, turtle, nt, pretty-xml, trix are built in"""
        if self.triples:
            if not self.rdflib_graph:
                self._buildGraph()
            s = self.rdflib_graph.serialize(format=format)
            if isinstance(s, bytes):
                s = s.decode('utf-8')
            return s
        else:
            return None

    def printSerialize(self, format="turtle"):
        printInfo("\n" + self.rdf_source(format))

    def printTriples(self):
        """ display triples """
        printInfo(Fore.RED + self.uri + Style.RESET_ALL)
        for x in self.triples:
            printInfo(Fore.BLACK + "=> " + unicode(x[1]))
            printInfo(Style.DIM + ".... " + unicode(x[2]) + Fore.RESET)
        printInfo("")

    def _build_qname(self, uri=None, namespaces=None):
        """ extracts a qualified name for a uri """
        if not uri:
            uri = self.uri
        if not namespaces:
            namespaces = self.namespaces
        return uri2niceString(uri, namespaces)

    def _buildGraph(self):
        """
        transforms the triples list into a proper rdflib graph
        (which can be used later for querying)
        """
        for n in self.namespaces:
            self.rdflib_graph.bind(n[0], rdflib.Namespace(n[1]))
        if self.triples:
            for terzetto in self.triples:
                self.rdflib_graph.add(terzetto)

    # methods added to RdfEntity even though they apply only to some subs

    def ancestors(self, cl=None, noduplicates=True):
        """ returns all ancestors in the taxonomy, depth first

        2026-10-12: iterative, so cycles and deep taxonomies don't raise a
        RecursionError (#142). `noduplicates` is kept for compatibility, but
        duplicates are always removed.
        """
        return _walk_hierarchy(cl or self, lambda x: x.parents())

    def descendants(self, cl=None, noduplicates=True):
        """ returns all descendants in the taxonomy, depth first (see ancestors) """
        return _walk_hierarchy(cl or self, lambda x: x.children())

    def parents(self):
        """wrapper around property"""
        return self._parents

    def children(self):
        """wrapper around property"""
        return self._children

    def instance_of(self):
        """wrapper around property"""
        return self._instance_of

    def getValuesForProperty(self, aPropURIRef):
        """
        generic way to extract some prop value eg
            In [11]: c.getValuesForProperty(rdflib.RDF.type)
            Out[11]:
            [rdflib.term.URIRef(u'http://www.w3.org/2002/07/owl#Class'),
             rdflib.term.URIRef(u'http://www.w3.org/2000/01/rdf-schema#Class')]
        """
        if not type(aPropURIRef) == rdflib.URIRef:
            aPropURIRef = rdflib.URIRef(aPropURIRef)
        return list(self.rdflib_graph.objects(None, aPropURIRef))

    @property
    def deprecated(self):
        """True if the entity is marked `owl:deprecated true` (backlog #61): as
        "true"^^xsd:boolean, or a plain "true" as some vocabularies write it"""
        return any(isinstance(v, rdflib.Literal) and str(v).strip().lower() == "true"
                   for v in self.getValuesForProperty(rdflib.OWL.deprecated))

    def seeAlso(self):
        """The rdfs:seeAlso values for this entity, sorted"""
        return sorted(self.getValuesForProperty(rdflib.RDFS.seeAlso))

    def bestLabel(self, prefLanguage="", qname_allowed=True, quotes=False):
        """
        facility for extrating the best available label for an entity

        ..This checks RFDS.label, SKOS.prefLabel and finally the qname local component:
        a label in prefLanguage, else one in a regional variant of it (en-US for en),
        else an untagged one, else one in any language, with RDFS.label before
        SKOS.prefLabel at each step (see `languageRank`). Ties are broken by sorting, so
        the result is the same on every run (#53)
        """

        if not prefLanguage:
            prefLanguage = self._pref_lang

        candidates = [
            self.getValuesForProperty(rdflib.RDFS.label),
            self.getValuesForProperty(rdflib.namespace.SKOS.prefLabel)
        ]
        out = ""

        def lang(x):
            return getattr(x, 'language', None) or ""

        for rank in (0, 1, 2):
            for test in candidates:
                group = [x for x in test if languageRank(lang(x), prefLanguage) == rank]
                if group and not out:
                    out = sorted(group, key=lambda x: (lang(x).lower(), str(x)))[0]
        if not out:
            for test in candidates:
                if test and not out:
                    out = firstStringInList(test, prefLanguage)
        if not out and qname_allowed:
            out = self.locale

        if quotes and out:
            return addQuotes(out)
        else:
            return out

    def bestDescription(self, prefLanguage="", quotes=False):
        """
        facility for extracting a human readable description for an entity
        """

        test_preds = [
            rdflib.RDFS.comment, rdflib.namespace.DCTERMS.description,
            rdflib.namespace.DC.description, rdflib.namespace.SKOS.definition
        ]

        if not prefLanguage:
            prefLanguage = self._pref_lang

        for pred in test_preds:
            test = self.getValuesForProperty(pred)
            # printInfo(str(test), "red")
            if test:
                if quotes:
                    return addQuotes(joinStringsInList(test, prefLanguage))
                else:
                    return joinStringsInList(test, prefLanguage)
        return ""

    @property
    def title(self):
        """Entity title - used for display purposes only.
        Can be set by user once ontospy is created. 
        Values allowed: 'qname' or 'label'
        
        Defaults to 'qname'.
        """

        if self._pref_title == "qname":
            out = self.qname
        elif self._pref_title == "label":
            out = self.bestLabel()
        else: 
            return self.qname

        return out



class Ontology(RdfEntity):
    """
    Pythonic representation of an OWL ontology
    """

    def __repr__(self):
        return "<Ontospy: Ontology object for uri *%s*>" % (self.uri)

    def __init__(self,
                 uri,
                 rdftype=None,
                 namespaces=None,
                 pref_prefix="",
                 ext_model=False,
                 pref_title="qname",
                 pref_lang="en",
                 ):
        """
        Init ontology object. Load the graph in memory, then setup all necessary attributes.
        """
        super().__init__(uri, rdftype, namespaces, ext_model, pref_title=pref_title, pref_lang=pref_lang)
        # self.uri = uri # rdflib.Uriref
        self.prefix = pref_prefix
        self.slug = "ontology-" + slugify(self.qname)
        self.all_classes = []
        self.all_properties = []
        self.all_skos_concepts = []

    def annotations(self, qname=True):
        """
        wrapper that returns all triples for an onto.
        By default resources URIs are transformed into qnames
        """
        if qname:
            return sorted([(uri2niceString(x, self.namespaces)
                            ), (uri2niceString(y, self.namespaces)), z]
                          for x, y, z in self.triples)
        else:
            return sorted(self.triples)

    def metadata(self):
        """ the ontology's own properties, for display (#23): a list of
        (property qname, [values]) sorted by qname, each property once. A blank-node
        value, eg an editor with a foaf:name, is a dict {"properties": [...]} in the same
        shape, so it can be shown nested rather than as a node id, plus a "label" taken from
        its name or label, if any.
        """
        return self._metadata_for(self.uri, set())

    def _bnode_label(self, node):
        for pred in [rdflib.RDFS.label, rdflib.FOAF.name, rdflib.SKOS.prefLabel,
                     rdflib.namespace.DCTERMS.title, rdflib.URIRef("https://schema.org/name"),
                     rdflib.URIRef("http://schema.org/name")]:
            values = list(self.rdflib_graph.objects(node, pred))
            if values:
                return str(firstStringInList(values, self._pref_lang))
        return ""

    def _metadata_for(self, subject, seen):
        seen = seen | {subject}
        props = {}
        for p, o in self.rdflib_graph.predicate_objects(subject):
            # an RDF list (eg Brick's creators) gives its items, not rdf:first / rdf:rest
            if isinstance(o, rdflib.BNode) and (o, rdflib.RDF.first, None) in self.rdflib_graph:
                items = list(rdflib.collection.Collection(self.rdflib_graph, o))
            else:
                items = [o]
            for o in items:
                if isinstance(o, rdflib.BNode):
                    o = {"properties": self._metadata_for(o, seen) if o not in seen else [],
                         "label": self._bnode_label(o)}
                props.setdefault(self._build_qname(p), []).append(o)
        # values sorted as text, nested ones last
        return sorted((prop, sorted(values, key=lambda v: (isinstance(v, dict), str(v))))
                      for prop, values in props.items())

    def describe(self):
        """ shotcut to pull out useful info for interactive use """
        # self.printGenericTree()
        # self.printTriples()
        printInfo(self.uri, "green")
        self.stats()

    def stats(self):
        """ shotcut to pull out useful info for interactive use """
        printInfo("Classes.....: %d" % len(self.all_classes))
        printInfo("Properties..: %d" % len(self.all_properties))


class OntoClass(RdfEntity):
    """
    Python representation of a generic class within an ontology.
    Includes methods for representing and querying RDFS/OWL classes


    domain_of_inferred: a list of dict
            [{<Class *http://xmlns.com/foaf/0.1/Person*>:
            [<Property *http://xmlns.com/foaf/0.1/currentProject*>,<Property *http://xmlns.com/foaf/0.1/familyName*>,
                etc....]},
        {<Class *http://www.w3.org/2003/01/geo/wgs84_pos#SpatialThing*>:
            [<Property *http://xmlns.com/foaf/0.1/based_near*>, etc...]},
            ]
    """

    def __init__(self, uri, rdftype=None, namespaces=None, 
                ext_model=False, pref_title="qname", pref_lang="en"):
        """
        ...
        """
        super().__init__(uri, rdftype, namespaces, ext_model, 
                pref_title=pref_title, pref_lang=pref_lang)
        self.slug = "class-" + slugify(self.qname)
        self.domain_of = []
        self.range_of = []
        self.domain_of_inferred = []
        self.range_of_inferred = []
        # properties whose domain/range is inherited from a superproperty (#126)
        self.domain_of_via_superproperties = []
        self.range_of_via_superproperties = []
        self.ontology = None
        self._instances = False  # calc on demand at runtime
        self.sparqlHelper = None  # the original graph the class derives from

    def __repr__(self):
        return "<Class *%s*>" % (self.uri)

    @property
    def instances(self):  # = all instances
        if not self._instances:
            return []
        return self._instances

    def count(self):
        return len(self.instances)

    def printStats(self):
        """ shortcut to pull out useful info for interactive use """
        printInfo("----------------")
        printInfo("Parents......: %d" % len(self.parents()))
        printInfo("Children.....: %d" % len(self.children()))
        printInfo("Ancestors....: %d" % len(self.ancestors()))
        printInfo("Descendants..: %d" % len(self.descendants()))
        printInfo("Domain of....: %d" % len(self.domain_of))
        printInfo("Range of.....: %d" % len(self.range_of))
        printInfo("Instances....: %d" % self.count())
        printInfo("----------------")

    def printGenericTree(self):
        printGenericTree(self)

    def describe(self):
        """ shotcut to pull out useful info for interactive use """
        # self.printTriples()
        printInfo(self.uri, "green")
        self.printStats()
        # self.printGenericTree()


class OntoProperty(RdfEntity):
    """
    Python representation of a generic RDF/OWL property.

    rdftype is one of:
    rdflib.term.URIRef(u'http://www.w3.org/2002/07/owl#ObjectProperty')
    rdflib.term.URIRef(u'http://www.w3.org/2002/07/owl#DatatypeProperty')
    rdflib.term.URIRef(u'http://www.w3.org/2002/07/owl#AnnotationProperty')
    rdflib.term.URIRef(u'http://www.w3.org/1999/02/22-rdf-syntax-ns#Property')

    """

    def __init__(self, uri, rdftype=None, namespaces=None, ext_model=False, 
            pref_title="qname", pref_lang="en"):
        """
        ...
        """
        super().__init__(uri, rdftype, namespaces, ext_model, pref_title=pref_title, pref_lang=pref_lang)

        self.slug = "prop-" + slugify(self.qname)
        self.rdftype = inferMainPropertyType(rdftype)
        self.rdftype_qname = self._build_qname(self.rdftype)  # the main type, not the raw one (#10)
        self.rdftypes_qnames = []  # all the rdf:types, set when the ontology is built (#53)

        self.domains = []
        self.ranges = []
        # inherited from superproperties, when there are no domains/ranges (#126)
        self.domains_inferred = []
        self.ranges_inferred = []
        self.ontology = None

    def __repr__(self):
        return "<Property *%s*>" % (self.uri)

    def printGenericTree(self):
        printGenericTree(self)

    def printStats(self):
        """ shotcut to pull out useful info for interactive use """
        printInfo("----------------")
        printInfo("Parents......: %d" % len(self.parents()))
        printInfo("Children.....: %d" % len(self.children()))
        printInfo("Ancestors....: %d" % len(self.ancestors()))
        printInfo("Descendants..: %d" % len(self.descendants()))
        printInfo("Has Domain...: %d" % len(self.domains))
        printInfo("Has Range....: %d" % len(self.ranges))
        printInfo("----------------")

    def describe(self):
        """ shotcut to pull out useful info for interactive use """
        # self.printTriples()
        printInfo(self.uri, "green")
        self.printStats()
        # self.printGenericTree()


class OntoSKOSConcept(RdfEntity):
    """
    Python representation of a generic SKOS concept within an ontology.
    @todo: complete methods..

    """

    def __init__(self, uri, rdftype=None, namespaces=None, ext_model=False, pref_title="qname", pref_lang="en"):
        """
        ...
        """
        super().__init__(uri, rdftype, namespaces,
                                              ext_model, pref_title=pref_title, pref_lang=pref_lang)
        self.slug = "concept-" + slugify(self.qname)
        self.ontology = None
        self.sparqlHelper = None  # the original graph the class derives from

    def __repr__(self):
        return "<SKOS Concept *%s*>" % (self.uri)

    def printStats(self):
        """ shotcut to pull out useful info for interactive use """
        printInfo("----------------")
        printInfo("Parents......: %d" % len(self.parents()))
        printInfo("Children.....: %d" % len(self.children()))
        printInfo("Ancestors....: %d" % len(self.ancestors()))
        printInfo("Descendants..: %d" % len(self.descendants()))
        printInfo("----------------")

    def printGenericTree(self):
        printGenericTree(self)

    def describe(self):
        """ shotcut to pull out useful info for interactive use """
        # self.printTriples()
        printInfo(self.uri, "green")
        self.printStats()
        self.printGenericTree()


class OntoShape(RdfEntity):
    """
    Python representation of a SHACL shape.

    """

    def __init__(self, uri, rdftype=None, namespaces=None, ext_model=False, pref_title="qname", pref_lang="en"):
        """
        ...
        """
        super().__init__(uri, rdftype, namespaces, ext_model, pref_title=pref_title, pref_lang=pref_lang)
        self.slug = "shape-" + slugify(self.qname)
        self.ontology = None
        self.targetClasses = []
        self.sparqlHelper = None  # the original graph the class derives from
        # set by shacl_helper.build_shacl_constraints, for the docs
        self.shacl_constraints = []  # the shape's own property constraints
        self.targets = []  # what the shape applies to: (kind, Term)
        self.node_constraints = []  # constraints on the focus node itself: (name, [values])
        self.used_by = []  # for a property shape, the shapes that use it

    def __repr__(self):
        return "<SHACL shape *%s*>" % (self.uri)

    def printStats(self):
        """ shotcut to pull out useful info for interactive use """
        printInfo("----------------")
        printInfo("Parents......: %d" % len(self.parents()))
        printInfo("Children.....: %d" % len(self.children()))
        printInfo("Ancestors....: %d" % len(self.ancestors()))
        printInfo("Descendants..: %d" % len(self.descendants()))
        printInfo("----------------")

    def describe(self):
        """ shotcut to pull out useful info for interactive use """
        # self.printTriples()
        self.printStats()
