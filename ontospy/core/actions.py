# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
"""
ONTOSPY
Copyright (c)  __Michele Pasin__ <http://www.michelepasin.org>.
All rights reserved.

"""

from colorama import Fore, Style

import os, os.path
import re
import shutil
import requests
import platform
import subprocess
import datetime
import pickle as cPickle
import urllib.request
from urllib.request import urlopen
from urllib.parse import quote  # Python 3+
from configparser import ConfigParser

from . import *
from .ontospy import Ontospy
from .utils import *
from .manager import *

# ===========
# ACTIONS FIRED FROM THE SHELL OR COMMAND LINE
# note: all actions are loaded in ontospy.py and called from other modules as 'ontospy.action_bootstrap' etc...
# ===========


def action_analyze(sources,
                   endpoint=None,
                   print_opts=False,
                   verbose=False,
                   extra=False,
                   raw=False,
                   individuals=False,
                   format=""):
    """
    Load up a model into ontospy and analyze it
    """
    printDebug("Parsing ...", fg='white')
    for x in sources:
        printInfo("# %s" % str(x), fg='white')
    printInfo("")

    if extra:
        hide_base_schemas = False
        hide_implicit_types = False
        hide_implicit_preds = False
    else:
        hide_base_schemas = True
        hide_implicit_types = True
        hide_implicit_preds = True

    if individuals:
        hide_individuals = False
    else:
        hide_individuals = True

    if raw:
        o = Ontospy(
            uri_or_path=sources, 
            verbose=verbose, 
            rdf_format=format, 
            build_all=False)
        s = o.serialize()
        printInfo(s)
        return
    elif endpoint:
        g = Ontospy(
            rdf_format=format, 
            sparql_endpoint=sources[0],
            verbose=verbose,
            hide_base_schemas=hide_base_schemas,
            hide_implicit_types=hide_implicit_types,
            hide_implicit_preds=hide_implicit_preds,
            hide_individuals=hide_individuals)
        printDebug("Extracting classes info")
        g.build_classes()
        printDebug("..done")
        printDebug("Extracting properties info")
        g.build_properties()
        printDebug("..done")
        if not hide_individuals:
            printDebug("Extracting individuals info (WARNING - on Sparql endpoints this could lead to very long performance times")
            g.build_individuals()
            printDebug("..done")
    else:
        g = Ontospy(
            uri_or_path=sources,
            rdf_format=format, 
            verbose=verbose,
            hide_base_schemas=hide_base_schemas,
            hide_implicit_types=hide_implicit_types,
            hide_implicit_preds=hide_implicit_preds,
            hide_individuals=hide_individuals)

    if len(g.rdflib_graph):
        shellPrintOverview(g, print_opts)


def action_reveal_library():
    path = get_home_location()
    if platform.system() == "Windows":
        os.startfile(path)
    elif platform.system() == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def action_serialize(source, out_fmt="turtle", verbose=False):
    """
    Util: render RDF into a different serialization 
    valid options are: xml, n3, turtle, nt, pretty-xml, json-ld
    """

    o = Ontospy(uri_or_path=source, verbose=verbose, build_all=False)
    if not o.sources:
        return False  # the loader has said why (#31)
    s = o.serialize(out_fmt)
    printInfo(s)
    return True


def action_jsonld_playground(source_path, verbose=False):
    """
    Util: sends a json-ld file to the awesome https://json-ld.org/playground/
    """
    import webbrowser
    BASE_URL = "https://json-ld.org/playground/#startTab=tab-expanded&json-ld="
    my_file_handle = None

    printDebug("Preparing... : %s" % str(source_path), "comment")

    try:
        my_file_handle = open(source_path)
    except IOError:
        printDebug("------------------\nFile not found or path is incorrect",
                   "important")

    if my_file_handle:

        webbrowser.open(BASE_URL + quote(my_file_handle.read()))


def action_listlocal(all_details=True):
    " select a file from the local repo "

    options = get_localontologies()

    counter = 1
    # printDebug("------------------", 'comment')
    if not options:
        printDebug(
            "Your local library is empty. Use 'ontospy lib --bootstrap' to add some ontologies to it."
        )
        return
    else:
        if all_details:
            _print_table_ontologies()
        else:
            _print2cols_ontologies()

        while True:
            printDebug(
                "------------------\nSelect a model by typing its number: (enter=quit)",
                "important")
            var = input()
            if var == "" or var == "q":
                return None
            else:
                try:
                    _id = int(var)
                    ontouri = options[_id - 1]
                    # printDebug("\nYou selected:", "comment")
                    printDebug(
                        "---------\nYou selected: " + ontouri + "\n---------",
                        "green")
                    return ontouri
                except:
                    printDebug("Please enter a valid option.", "comment")
                    continue


def _print2cols_ontologies():
    ontologies = get_localontologies()

    if ontologies:
        printDebug("------------", "tip")
        counter = 0
        out = []
        for x in ontologies:
            counter += 1
            out += ["[%s] %s" % (str(counter), x)]
        pprint2columns(out, max_length=60)


def _print_table_ontologies():
    """
    list all local files
    2015-10-18: removed 'cached' from report
    2016-06-17: made a subroutine of action_listlocal()
    """
    ontologies = get_localontologies()
    ONTOSPY_LOCAL_MODELS = get_home_location()

    if ontologies:
        printDebug("")
        temp = []
        from collections import namedtuple
        Row = namedtuple('Row', ['N', 'Added', 'File'])
        # Row = namedtuple('Row',['N','Added','Cached', 'File'])
        counter = 0
        for file in ontologies:
            counter += 1
            _counter = str(counter)
            # name = Style.BRIGHT + file + Style.RESET_ALL
            name = click.style(file, fg='green')
            try:
                mtime = os.path.getmtime(ONTOSPY_LOCAL_MODELS + "/" + file)
            except OSError:
                mtime = 0
            last_modified_date = str(datetime.datetime.fromtimestamp(mtime))

            # cached = str(os.path.exists(ONTOSPY_LOCAL_CACHE + "/" + file + ".pickle"))
            temp += [Row(_counter, last_modified_date, name)]
        pprinttable(temp)
        printDebug("")
    return


def action_import(location, verbose=True):
    """
    Import files into the local repo
    """

    location = str(location)  # prevent errors from unicode being passed

    # 1) extract file from location and save locally
    get_or_create_home_repo()  # the library folder may not exist yet, eg from `utils -d`
    ONTOSPY_LOCAL_MODELS = get_home_location()
    fullpath = ""

    try:
        if location.startswith("www."):  #support for lazy people
            location = "http://%s" % str(location)
        if location.startswith("http"):
            headers = {'Accept': "application/rdf+xml"}
            try:
                # Py2
                req = urllib2.Request(location, headers=headers)
                res = urllib2.urlopen(req)
            except:
                # Py3
                req = urllib.request.Request(location, headers=headers)
                res = urlopen(req)
            final_location = res.geturl()  # after 303 redirects
            printDebug("Saving data from <%s>" % final_location, "green")
            # filename = final_location.split("/")[-1] or final_location.split("/")[-2]
            filename = re.sub(r"^https?://", "", location).replace("/", "_")
            if not filename.lower().endswith(
                ('.rdf', '.owl', '.rdfs', '.ttl', '.n3')):
                filename = filename + ".rdf"
            fullpath = ONTOSPY_LOCAL_MODELS + "/" + filename  # 2016-04-08
            # fullpath = ONTOSPY_LOCAL_MODELS + filename

            # print("==DEBUG", final_location, "**", filename,"**", fullpath)

            file_ = open(fullpath, 'wb')
            file_.write(res.read())
            file_.close()
        else:
            if os.path.isfile(location):
                filename = location.split("/")[-1] or location.split("/")[-2]
                fullpath = ONTOSPY_LOCAL_MODELS + "/" + filename
                shutil.copy(location, fullpath)
            else:
                raise ValueError('The location specified is not a file.')
    except:
        printDebug(
            "Error retrieving file. Please make sure <%s> is a valid location."
            % location, "important")
        if os.path.exists(fullpath):
            os.remove(fullpath)
        return None

    try:
        g = Ontospy(fullpath, verbose=verbose)
        # printDebug("----------")
    except:
        g = None
        if os.path.exists(fullpath):
            os.remove(fullpath)
        printDebug(
            "Error parsing file. Please make sure %s contains valid RDF." %
            location, "important")

    if g:
        printDebug("Caching...", "red")
        do_pickle_ontology(filename, g)
        printDebug("----------\n...completed!", "important")

    # finally...
    return g


def action_import_folder(location):
    """Try to import all files from a local folder"""

    if os.path.isdir(location):
        onlyfiles = [
            f for f in os.listdir(location)
            if os.path.isfile(os.path.join(location, f))
        ]
        for file in onlyfiles:
            if not file.startswith("."):
                filepath = os.path.join(location, file)
                printDebug(
                    "\n---------\n" + filepath + "\n---------", fg='red')
                return action_import(filepath)
    else:
        printDebug("Not a valid directory", "important")
        return None


def action_webimport(hrlinetop=False):
    """ find an ontology in an online directory and import it
    2026-12-14: prefix.cc dropped (backlog #54): its https certificate expired in
    Dec 2025, and most of its entries are namespaces that don't load as ontologies.
    OBO Foundry added (backlog #58)
    """
    DIRECTORIES = [
        ("Linked Open Vocabularies (LOV), web vocabularies: https://lov.linkeddata.es", _import_LOV),
        ("OBO Foundry, life-science ontologies: https://obofoundry.org", _import_OBO),
    ]
    while True:
        if hrlinetop:
            printDebug("----------")
        text = "Please select which online directory to search: (enter=quit)\n"
        for n, (name, _) in enumerate(DIRECTORIES, 1):
            text += "%d) %s\n" % (n, name)
        var = input(text + "> ").strip()
        if var in ("", "q"):
            return None
        try:
            import_fn = DIRECTORIES[int(var) - 1][1]
            break
        except (ValueError, IndexError):
            printDebug("Invalid selection. Please try again.", "important")

    printDebug("----------")
    text = "Search for a specific keyword? (enter=show all)\n"
    keyword = input(text + "> ").strip().lower()

    try:
        import_fn(keyword=keyword)
    except Exception as e:
        printDebug("Sorry, the online repository seems to be unreachable (%s)." % e)

    return True


# Above this size, `utils -d` shows an estimate and asks before loading an ontology.
# Measured 2026-12-14 on OBO ontologies: Ontospy needs roughly 1 second and 40 MB of
# memory per MB of RDF/XML (MRO, 64 MB: 62 s and 2.7 GB).
LARGE_FILE_MB = 30


def _remote_size(url):
    """The size in bytes of the file at url, or None if the server doesn't say.
    Asks for the uncompressed size: with gzip, eg GitHub reports the compressed one."""
    try:
        r = requests.head(url, allow_redirects=True, timeout=30,
                          headers={"Accept-Encoding": "identity"})
        n = r.headers.get("Content-Length")
        return int(n) if r.status_code < 400 and n and n.isdigit() else None
    except Exception:
        return None


def _confirm_size(url, hint=""):
    """Show the size of the file at url; if it's large, estimate the time and memory
    Ontospy will need and ask before going on (default No). True to go on."""
    size = _remote_size(url)
    if size is None:
        return True
    mb = size / (1024 * 1024)
    printDebug("Size: %s" % ("%.1f MB" % mb if mb >= 1 else "%d KB" % max(1, round(size / 1024))))
    if mb <= LARGE_FILE_MB:
        return True
    minutes = max(1, round(mb / 60))
    printDebug(
        "This is a large file: loading it may take about %d minute%s and %.0f GB of memory."
        % (minutes, "" if minutes == 1 else "s", max(1, mb * 40 / 1024)), "important")
    if hint:
        printDebug(hint)
    return click.confirm("Load it anyway?", default=False)


def _pick_and_import(options, label, resolve):
    """Print the options as a numbered list (label(x) gives each line), ask which one
    to load, load it (resolve(x) gives its URL) and offer to save it to the library."""
    printDebug("----------\n%d results found.\n----------" % len(options))
    if not options:
        return
    for counter, x in enumerate(options, 1):
        printDebug(click.style("[%d] " % counter, fg='blue') + label(x), err=True)

    while True:
        var = input(Style.BRIGHT + "=====\nSelect ID to import: (q=quit)\n" + Style.RESET_ALL)
        if var.strip() == "q":
            return
        try:
            choice = options[int(var) - 1]
        except (ValueError, IndexError):
            printDebug("Invalid selection. Please try again.", "important")
            continue
        try:
            url, hint = resolve(choice)
            printDebug(Fore.RED + "\n---------\n" + url + "\n---------" + Style.RESET_ALL)
            if not _confirm_size(url, hint):
                continue
            action_analyze([url])
            if click.confirm('=====\nDo you want to save to your local library?'):
                action_import(url)
            return
        except Exception:
            printDebug("Error retrieving file. Import failed.")
            continue


LOV_API = "https://lov.linkeddata.es/dataset/api/v2/vocabulary/"


def _lov_latest_file(prefix):
    """
    The URL of LOV's own copy of the latest version of a vocabulary, or None.
    LOV keeps a copy of each version it has seen, so the vocabulary can be loaded
    even when its own URI no longer resolves (eg VoID's rdfs.org/ns/void).
    """
    try:
        info = requests.get(LOV_API + "info", params={"vocab": prefix}, timeout=30).json()
        versions = [v for v in info.get("versions", []) if v.get("fileURL")]
    except Exception:
        return None
    if not versions:
        return None
    return max(versions, key=lambda v: v.get("issued", ""))["fileURL"]


def _import_LOV(baseuri=LOV_API + "list", keyword=""):
    """
    Import schemas URI from json list at https://lov.linkeddata.es
    2022-05-26: updated URL https://github.com/lambdamusic/Ontospy/issues/110
    2026-12-14: the API moved from /dataset/lov/api/v2/ to /dataset/api/v2/; a selected
    vocabulary is loaded from LOV's copy of its latest version, else from its URI
    """
    printDebug("----------\nReading source... <%s>" % baseuri)
    query = requests.get(baseuri, params={}, timeout=60)
    query.raise_for_status()
    options = [
        x for x in query.json()
        if not keyword or keyword in x['uri'].lower()
        or keyword in x['titles'][0]['value'].lower() or keyword in x['nsp'].lower()
    ]
    _pick_and_import(
        options,
        label=lambda x: click.style(x['uri'] + " ==> ", fg='black') + click.style(x['titles'][0]['value'], fg='red'),
        resolve=lambda x: (_lov_latest_file(x.get('prefix')) or x['uri'], ""),
    )


OBO_REGISTRY = "https://obofoundry.org/registry/ontologies.jsonld"
OBO_PURL = "http://purl.obolibrary.org/obo/"


def _obo_hint(x):
    """For a large OBO ontology: its slim editions, if it publishes any (eg NCBITaxon's taxslim)."""
    slims = [p["id"] for p in x.get("products", [])
             if p.get("id", "").endswith("slim.owl")]
    if not slims:
        return ""
    return "A smaller edition is available: " + ", ".join("<%s%s>" % (OBO_PURL, s) for s in slims)


def _import_OBO(baseuri=OBO_REGISTRY, keyword=""):
    """
    Import an ontology from the OBO Foundry registry (backlog #58): its active ontologies,
    each loaded from its PURL. Some are very large (NCBITaxon is 2 GB), so the size is
    checked before loading, see _confirm_size().
    """
    printDebug("----------\nReading source... <%s>" % baseuri)
    query = requests.get(baseuri, timeout=60)
    query.raise_for_status()
    options = [
        x for x in query.json().get("ontologies", [])
        if x.get("activity_status") == "active" and x.get("ontology_purl")
        and (not keyword or keyword in x.get("id", "").lower() or keyword in x.get("title", "").lower())
    ]
    _pick_and_import(
        options,
        label=lambda x: click.style(x['id'] + " ==> ", fg='black') + click.style(x.get('title', ''), fg='red'),
        resolve=lambda x: (x['ontology_purl'], _obo_hint(x)),
    )


def action_bootstrap(verbose=False):
    """Bootstrap the local REPO with a few cool ontologies"""
    printDebug("The following ontologies will be imported:")
    printDebug("--------------")
    count = 0
    for s in BOOTSTRAP_ONTOLOGIES:
        count += 1
        printInfo(count, "<%s>" % s)

    printDebug("--------------")
    printDebug("Note: this operation may take several minutes.")
    printDebug("Proceed? [Y/N]")
    var = input()
    if var == "y" or var == "Y":
        for uri in BOOTSTRAP_ONTOLOGIES:
            try:
                printDebug("--------------")
                action_import(uri, verbose)
            except:
                printDebug(
                    "OPS... An Unknown Error Occurred - Aborting Installation")
        printDebug("\n==========\n" + "Bootstrap command completed.",
                   "important")
        return True
    else:
        printDebug("--------------")
        printDebug("Goodbye")
        return False


def action_update_library_location(_location):
    """
    Sets the folder that contains models for the local library
    @todo: add options to move things over etc..
    note: this is called from 'manager'
    """

    # if not(os.path.exists(_location)):
    # 	os.mkdir(_location)
    # 	printDebug("Creating new folder..", "comment")

    printDebug("Old location: '%s'" % get_home_location(), "comment")

    if os.path.isdir(_location):

        config = ConfigParser()
        config_filename = ONTOSPY_LOCAL + '/config.ini'
        config.read(config_filename)
        if not config.has_section('models'):
            config.add_section('models')

        config.set('models', 'dir', _location)
        with open(config_filename, 'w') as f:
            config.write(
                f)  # note: this does not remove previously saved settings

        return _location
    else:
        return None


def action_cache_reset():
    """
    Delete all contents from cache folder
    Then re-generate cached version of all models in the local repo

    """
    printDebug("""The existing cache will be erased and recreated.""")
    printDebug(
        """This operation may take several minutes, depending on how many files exist in your local library."""
    )
    ONTOSPY_LOCAL_MODELS = get_home_location()
    # https://stackoverflow.com/questions/185936/how-to-delete-the-contents-of-a-folder-in-python
    # NOTE This will not only delete the contents but the folder itself as well.
    shutil.rmtree(ONTOSPY_LOCAL_CACHE_TOP)

    var = input(Style.BRIGHT + "=====\nProceed? (y/n) " + Style.RESET_ALL)
    if var == "y":
        repo_contents = get_localontologies()
        printInfo(Style.BRIGHT +
              "\n=====\n%d ontologies available in the local library\n=====" %
              len(repo_contents) + Style.RESET_ALL)
        for onto in repo_contents:
            fullpath = ONTOSPY_LOCAL_MODELS + "/" + onto
            try:
                printInfo(Fore.RED + "\n=====\n" + onto + Style.RESET_ALL)
                printInfo("Loading graph...")
                g = Ontospy(fullpath)
                printInfo("Loaded ", fullpath)
            except:
                g = None
                printDebug(
                    "Error parsing file. Please make sure %s contains valid RDF."
                    % fullpath)

            if g:
                printInfo("Caching...")
                do_pickle_ontology(onto, g)

        printDebug(Style.BRIGHT + "===Completed===" + Style.RESET_ALL)

    else:
        printDebug("Goodbye")


def actions_delete():
    """
    DEPRECATED (v 1.9.4)
    delete an ontology from the local repo
    """

    filename = action_listlocal()

    ONTOSPY_LOCAL_MODELS = get_home_location()

    if filename:
        fullpath = ONTOSPY_LOCAL_MODELS + filename

        if os.path.exists(fullpath):
            var = input("Are you sure you want to delete this file? (y/n)")
            if var == "y":
                os.remove(fullpath)
                printDebug("Deleted %s" % fullpath, "important")
                cachepath = ONTOSPY_LOCAL_CACHE + filename + ".pickle"
                # @todo: do this operation in /cache...
                if os.path.exists(cachepath):
                    os.remove(cachepath)
                    printDebug("---------")
                    printDebug("File deleted [%s]" % cachepath, "important")

                return True
            else:
                printDebug("Goodbye")

    return False


def action_erase():
    """
    DEPRECATED (v 1.9.4)
    just a wrapper.. possibly to be extended in the future
    """
    get_or_create_home_repo(reset=True)
    return True


def action_visualize(args,
                     fromshell=False,
                     path=None,
                     title="",
                     viztype="",
                     theme="",
                     preflabel="",
                     preflang="",
                     extra= False,
                     individuals= False,
                     verbose=False,
                     empty_folder=False,
                     non_redundant=False):
    """
    export model into another format eg html, d3 etc...
    <fromshell> : the local name is being passed from ontospy shell
    """

    from ..gendocs.actions import ask_visualization, select_visualization, VISUALIZATIONS_LIST, build_visualization

    if fromshell:
        ontouri = args
        islocal = True
    else:
        ontouri = args[0]
        islocal = False

    if extra:
        hide_base_schemas = False
        hide_implicit_types = False
        hide_implicit_preds = False
    else:
        hide_base_schemas = True
        hide_implicit_types = True
        hide_implicit_preds = True

    if individuals:
        hide_individuals = False
    else:
        hide_individuals = True

    # a visualization given as an option is checked before loading anything
    if viztype:
        viztype = select_visualization(viztype)
    else:
        viztype = None

    # 2017-01-23: bypass pickled stuff as it has wrong counts etc..
    # get ontospy graph
    printDebug("Loading graph...", dim=True)

    g = Ontospy(
        ontouri, 
        verbose=verbose, 
        pref_title=preflabel, 
        pref_lang=preflang,
        hide_base_schemas=hide_base_schemas,
        hide_implicit_types=hide_implicit_types,
        hide_implicit_preds=hide_implicit_preds,
        hide_individuals=hide_individuals)

    # stop if the source didn't load, rather than document an empty graph (#31)
    if not g.sources:
        printDebug("Nothing to document: no visualization built.", fg="red")
        return None

    # otherwise ask for one, once the graph has loaded (#31)
    if viztype is None:
        viztype = ask_visualization()
        if viztype == "":
            return None
        # raise SystemExit, 1

    # put viz in home folder by default: <ontouri>/<viztype>/files..
    if not path:
        from os.path import expanduser
        home = expanduser("~")
        onto_path = slugify(unicode(ontouri))
        viz_path = slugify(unicode(VISUALIZATIONS_LIST[viztype]['Title']))
        path = os.path.join(home, "ontospy-viz/" + onto_path + "/" + viz_path)
        if not os.path.exists(path):
            os.makedirs(path)

    # url  = build_viz(ontouri, g, viztype, path)
    printDebug("Building visualization...", dim=True)
    url = build_visualization(g, viztype, path, title, theme, empty_folder=empty_folder,
                              non_redundant=non_redundant)

    return url
