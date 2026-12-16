# !/usr/bin/env python
#  -*- coding: UTF-8 -*-
#
#
# VIZ MODULE : util to visualize an ontology as html or similar
#
#

import os
from ..core.utils import *
from .. import *

_dirname, _filename = os.path.split(os.path.abspath(__file__))
ONTODOCS_VIZ_TEMPLATES = _dirname + "/media/templates/"
ONTODOCS_VIZ_STATIC = _dirname + "/media/static/"


try:
    from .CONFIG import VISUALIZATIONS_LIST, BOOTSWATCH_THEMES, BOOTSWATCH_THEME_DEFAULT, \
        REMOVED_VISUALIZATIONS, REMOVED_IN, VISUALIZATIONS_DISPLAY
    VISUALIZATIONS_LIST = VISUALIZATIONS_LIST['Visualizations']
except:  # Mother of all exceptions
    printDebug("Visualizations configuration file not found.", fg="red")
    raise


def viz_number(index):
    """the --type number of the viz at this index of VISUALIZATIONS_LIST: its position
    from 1, unless the viz has a "Number" (see CONFIG.py)"""
    return VISUALIZATIONS_LIST[index].get('Number', index + 1)


def _display_list():
    """the vizs as --showtypes and the chooser list them (VISUALIZATIONS_DISPLAY): a list
    of (group, [index in VISUALIZATIONS_LIST, ...]); a viz missing from the display order
    goes at the end of the last group"""
    ids = [v['ID'] for v in VISUALIZATIONS_LIST]
    out, listed = [], set()
    for group, members in VISUALIZATIONS_DISPLAY:
        indexes = [ids.index(m) for m in members if m in ids]
        listed.update(indexes)
        out.append((group, indexes))
    rest = [i for i in range(len(ids)) if i not in listed]
    if rest:
        out[-1][1].extend(rest)
    return out


def _display_lines(letters=False):
    """the lines of the list, with a letter before each viz if `letters`; returns
    (lines, {letter: index})"""
    width = max(len(v['ID']) for v in VISUALIZATIONS_LIST) + 2
    lines, by_letter, k = [], {}, 0
    for group, indexes in _display_list():
        lines.append(group)
        for i in indexes:
            v = VISUALIZATIONS_LIST[i]
            mark = ""
            if letters:
                letter = "abcdefghijklmnopqrstuvwxyz"[k]
                by_letter[letter] = i
                mark = letter + ") "
                k += 1
            lines.append("  " + mark + v['ID'].ljust(width) + v.get('Description', v['Title']))
    return lines, by_letter


def show_types():
    """the vizs by ID, grouped (backlog #70); their --type numbers in a note"""
    lines, _ = _display_lines()
    for line in lines:
        printInfo(line, "comment" if not line.startswith(" ") else "green")
    first = VISUALIZATIONS_LIST[_display_list()[0][1][0]]['ID']
    printInfo("Use: ontospy gendocs <source> --type %s" % first, "comment")
    numbers = ", ".join("%s %d" % (VISUALIZATIONS_LIST[i]['ID'], viz_number(i))
                        for _, indexes in _display_list() for i in indexes)
    printInfo("A type's number works too, as in older versions: %s." % numbers, "comment")

def show_themes():
    for t in BOOTSWATCH_THEMES:
        printInfo(t, "green")


def random_theme():
    return random.choice(BOOTSWATCH_THEMES)


def stable_theme(name):
    """A theme picked from <name>, eg a file name: the same name always gets the same
    theme, also across runs (Python's hash() is salted per process, md5 isn't)"""
    import hashlib
    digest = hashlib.md5(name.encode("utf-8")).hexdigest()
    return BOOTSWATCH_THEMES[int(digest, 16) % len(BOOTSWATCH_THEMES)]


def validate_theme(theme_try, default=BOOTSWATCH_THEME_DEFAULT):
    # print theme_try
    if not theme_try:
        return default
    if theme_try in BOOTSWATCH_THEMES:
        return theme_try
    else:
        printDebug("Warning: theme not found", "red")
        return default


def ask_visualization():
    """
    ask user which viz output to use
    """
    printDebug(
        "Please choose an output format for the ontology visualization: (enter=quit)\n",
        "important")
    lines, by_letter = _display_lines(letters=True)
    while True:
        var = input("\n".join(lines) + "\n>").strip()
        if var == "":
            return ""
        # a letter of the menu, else an ID or a --type number
        n = by_letter.get(var.lower(), _viz_index(var))
        if n is not None:
            return n
        printDebug("Invalid selection. Please try again.", "red")


def _viz_index(choice):
    """the index in VISUALIZATIONS_LIST of a viz given by its number (as listed by
    show_types, see viz_number) or its ID; None if there is no such viz. Numbers below 1
    are rejected: they used to index the list from the end, so 0 picked the last viz (#25)"""
    choice = str(choice).strip()
    ids = [v['ID'] for v in VISUALIZATIONS_LIST]
    if choice in ids:
        return ids.index(choice)
    try:
        n = int(choice)
    except ValueError:
        return None
    for index in range(len(VISUALIZATIONS_LIST)):
        if viz_number(index) == n:
            return index
    return None


def select_visualization(n):
    """
    get viz choice based on its number or ID; exits if there is no such viz
    """
    index = _viz_index(n)
    if index is not None:
        return index
    for number, (viz_id, title) in REMOVED_VISUALIZATIONS.items():
        if str(n).strip() in (str(number), viz_id):
            printDebug(
                "The '%s' visualization was removed in Ontospy %s. The ones left are:"
                % (title, REMOVED_IN), "red")
            show_types()
            raise SystemExit(1)
    printDebug("Invalid viz-type option. Valid options are:", "red")
    show_types()
    raise SystemExit(1)


# ===========
# VIZ SELECTION FUNCTION
# ===========


def build_visualization(g, viz_index, path=None, title="", theme="", empty_folder=False,
                        non_redundant=False):
    """
    2017-01-20: new verion, less clever but also simpler

    non_redundant: non-redundant trees (PR #87), only used by html-complex
    """

    this_viz = VISUALIZATIONS_LIST[viz_index]

    if this_viz['ID'] == "html-simple":
        from .viz.viz_html_single import HTMLVisualizer
        v = HTMLVisualizer(g, title)

    elif this_viz['ID'] == "html-complex":
        from .viz.viz_html_multi import KompleteViz
        v = KompleteViz(g, title, theme, non_redundant=non_redundant)

    elif this_viz['ID'] == "markdown":
        from .viz.viz_markdown import MarkdownViz
        v = MarkdownViz(g, title)

    elif this_viz['ID'] == "d3-dendogram":
        from .viz.viz_d3dendogram import Dataviz
        v = Dataviz(g, title)

    elif this_viz['ID'] == "d3-bubble-chart":
        from .viz.viz_d3bubble_chart import Dataviz
        v = Dataviz(g, title)

    elif this_viz['ID'] == "d3-pack-hierarchy":
        from .viz.viz_d3pack_hierarchy import Dataviz
        v = Dataviz(g, title)

    elif this_viz['ID'] == "network-3d":
        from .viz.viz_network_3d import Dataviz
        v = Dataviz(g, title)

    else:
        return False

    url = v.build(path, empty_folder=empty_folder)

    return url


# ?LEGACY


def saveVizGithub(contents, ontouri):
    """
    DEPRECATED on 2016-11-16
    Was working but had a dependecies on package 'uritemplate.py' which caused problems at installation time
    """
    title = "Ontospy: ontology export"
    readme = """This ontology documentation was automatically generated with Ontospy (https://github.com/lambdamusic/Ontospy).
	The graph URI is: %s""" % str(ontouri)
    files = {
        'index.html': {
            'content': contents
        },
        'README.txt': {
            'content': readme
        },
        'LICENSE.txt': {
            'content':
            """The MIT License (MIT)

Copyright (c) 2016 Ontospy project [http://lambdamusic.github.io/Ontospy/]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""
        }
    }
    urls = save_anonymous_gist(title, files)
    return urls
