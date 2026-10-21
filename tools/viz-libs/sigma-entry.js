// The 2D network viz's libraries, as one script exposing globals (no ES modules, so the
// pages work when opened from disk): graphology, sigma and ForceAtlas2 in a web worker.
import Graph from "graphology";
import Sigma from "sigma";
import forceAtlas2 from "graphology-layout-forceatlas2";
import FA2Layout from "graphology-layout-forceatlas2/worker";

window.graphology = { Graph: Graph };
window.Sigma = Sigma;
window.forceAtlas2 = forceAtlas2;
window.FA2Layout = FA2Layout;
