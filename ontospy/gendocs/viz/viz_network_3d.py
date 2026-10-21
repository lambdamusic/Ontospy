# !/usr/bin/env python
#  -*- coding: UTF-8 -*-

import sys

from ..utils import *
from .viz_network_graph import Dataviz as NetworkGraph

# ===========
# NETWORK 3D (three.js): classes and instances together (backlog #28)
# ===========


class Dataviz(NetworkGraph):
    """
    The classes (T-box) and their instances (A-box) in 3D, drawn with three.js. Nodes are
    points and edges line segments, each kind in a single draw call, so that it copes with
    hundreds of thousands of nodes. Same data as the 2D network (network-data.js).
    """

    page = "network/network_3d.html"
    lib = "libs/three"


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
