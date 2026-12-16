// The 3D network viz's libraries, as one script exposing globals (no ES modules, so the
// pages work when opened from disk): three.js, its OrbitControls and d3-force-3d.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import * as d3force3d from "d3-force-3d";

window.THREE = Object.assign({}, THREE, { OrbitControls: OrbitControls });
window.d3force3d = d3force3d;
