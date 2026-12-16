#!/usr/bin/python
# -*- coding: utf-8 -*-

VISUALIZATIONS_LIST = {
    "Visualizations": [{
        "ID": "html-simple",
        "Title": "Html: single page",
        "Description": "Html, a single page",
    },
                       {
                           "ID": "html-complex",
                           "Title": "Html: multi page",
                           "Description": "Html, a page per entity",
                       },
                       {
                           "ID": "markdown",
                           "Title": "Markdown: multi page",
                           "Description": "Markdown, a file per entity",
                       },
                       {
                           "ID": "d3-dendogram",
                           "Title": "D3 Dendrogram",
                           "Description": "D3 dendrogram: collapsible trees",
                       },
                       {
                           "ID": "d3-bubble-chart",
                           "Title": "D3 Bubble chart",
                           "Description": "D3 bubble chart",
                       },
                       {
                           "ID": "d3-pack-hierarchy",
                           "Title": "D3 Pack hierarchy",
                           "Description": "D3 pack hierarchy: nested circles",
                       },
                       {
                           "ID": "network-3d",
                           "Title": "Network 3D (classes and instances), experimental",
                           "Description": "Network 3D: classes and instances (experimental)",
                           "Number": 12,
                       }]
}

# How --showtypes and the interactive chooser list them (backlog #70): by group, in this
# order, by ID and Description. The list above keeps its order, since a viz's --type number
# and its index in build_visualization() come from its position.
VISUALIZATIONS_DISPLAY = [
    ("Documentation", ["html-complex", "html-simple", "markdown"]),
    ("Interactive views", ["d3-dendogram", "d3-bubble-chart", "d3-pack-hierarchy", "network-3d"]),
]

# A viz's --type number is its position in the list above, from 1, unless it has a
# "Number": new vizs take numbers above 10, so that the removed ones below aren't reused.
# 11 is kept for network-graph, a 2D version of network-3d, parked on the network-viz branch.

# Removed in 2.6 (backlog #25), by their former --type number: (ID, title). Their numbers
# aren't reused for a release or two, so that a script asking for one fails clearly
# rather than getting another visualization.
REMOVED_VISUALIZATIONS = {
    7: ("d3-bar-hierarchy", "D3 Bar hierarchy"),
    8: ("d3-partition-table", "D3 Partition table"),
    9: ("d3-rotating-cluster", "D3 Rotating cluster"),
    10: ("sigma-force-directed", "Sigma.js Force directed graph"),
}
REMOVED_IN = "2.6"

BOOTSWATCH_THEMES = [
    'cerulean', 'flatly', 'lumen', 'sandstone', 'spacelab', 'yeti', 'cosmo',
    'darkly', 'paper', 'simplex', 'superhero', 'readable', 'slate', 'united'
]

BOOTSWATCH_THEME_DEFAULT = "simplex"
# 'cyborg' , 'journal'
