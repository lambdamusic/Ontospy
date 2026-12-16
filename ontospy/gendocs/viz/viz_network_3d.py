# !/usr/bin/env python
#  -*- coding: UTF-8 -*-

import os, sys
import json

from ..utils import *
from ..actions import *
from ..viz_factory import VizFactory
from ..network_data import build_network_data

# ===========
# NETWORK 3D (three.js): classes and instances together (backlog #28). A 2D version
# (sigma.js, --type 11) is parked on the network-viz branch.
# ===========


class Dataviz(VizFactory):
    """
    The classes (T-box) and their instances (A-box) in 3D, drawn with three.js. Nodes are
    points and edges line segments, each kind in a single draw call, so that it copes with
    hundreds of thousands of nodes. The data goes in a file of its own, network-data.js,
    next to the page.
    """

    page = "network/network_3d.html"
    lib = "libs/three"

    def __init__(self, *args, **kwargs):
        super(Dataviz, self).__init__(*args, **kwargs)
        self.static_files = ["libs/d3-v7", self.lib]
        self.template_name = self.page

    def _buildTemplates(self):
        """
        OVERRIDING THIS METHOD from Factory
        """
        data = build_network_data(self.ontospy_graph)
        # "</" escaped, since it goes in a <script>
        js = "var NETWORK_DATA = %s;\n" % json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
        self._save2File(js.encode("utf-8"), "network-data.js", self.output_path)

        self.basic_context_data["PANEL_DATA"] = json.dumps(
            build_D3panelData(self.ontospy_graph)).replace("</", "<\\/")

        extra_context = {
            "ontograph": self.ontospy_graph,
            "TOTAL_CLASSES": len(data["classes"]),
            "TOTAL_INSTANCES": data["instances_total"],
            "SHOWN_INSTANCES": len(data["instances"]),
        }
        contents = self._renderTemplate(self.template_name, extraContext=extra_context)
        return self._save2File(contents, "index.html", self.output_path)


# if called directly, for testing purposes pick a random ontology

if __name__ == '__main__':

    TEST_ONLINE = False
    try:

        g = get_onto_for_testing(TEST_ONLINE)

        v = Dataviz(g, title="")
        v.build()
        v.preview()

        sys.exit(0)

    except KeyboardInterrupt as e:  # Ctrl-C
        raise e
