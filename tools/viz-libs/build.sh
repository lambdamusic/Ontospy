#!/bin/sh
# Builds the JavaScript bundles of the network visualizations into
# ontospy/gendocs/media/static/libs/. Needs node and npm. Installs in a temporary folder,
# so no node_modules is left in the repo (which lives in Dropbox on the maintainer's machine).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIBS="$HERE/../../ontospy/gendocs/media/static/libs"
WORK=$(mktemp -d)
cp "$HERE"/package.json "$HERE"/*-entry.js "$WORK"/
cd "$WORK"
npm install --silent --no-audit --no-fund
mkdir -p "$LIBS/sigma-v3" "$LIBS/three"
npx esbuild sigma-entry.js --bundle --minify --format=iife --legal-comments=none \
    --outfile="$LIBS/sigma-v3/sigma-bundle.min.js"
npx esbuild three-entry.js --bundle --minify --format=iife --legal-comments=none \
    --outfile="$LIBS/three/three-bundle.min.js"
cp node_modules/sigma/LICENSE.txt "$LIBS/sigma-v3/LICENSE-sigma.txt"
cp node_modules/graphology/LICENSE.txt "$LIBS/sigma-v3/LICENSE-graphology.txt"
cp node_modules/graphology-layout-forceatlas2/LICENSE.txt "$LIBS/sigma-v3/LICENSE-forceatlas2.txt"
cp node_modules/three/LICENSE "$LIBS/three/LICENSE-three.txt"
cp node_modules/d3-force-3d/LICENSE "$LIBS/three/LICENSE-d3-force-3d.txt"
rm -rf "$WORK"
ls -la "$LIBS/sigma-v3" "$LIBS/three"
