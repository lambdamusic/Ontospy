#!/bin/sh
# Builds the JavaScript bundle of the 3D network visualization into
# ontospy/gendocs/media/static/libs/. Needs node and npm. Installs in a temporary folder,
# so no node_modules is left in the repo (which lives in Dropbox on the maintainer's machine).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIBS="$HERE/../../ontospy/gendocs/media/static/libs"
WORK=$(mktemp -d)
cp "$HERE"/package.json "$HERE"/*-entry.js "$WORK"/
cd "$WORK"
npm install --silent --no-audit --no-fund
mkdir -p "$LIBS/three"
npx esbuild three-entry.js --bundle --minify --format=iife --legal-comments=none \
    --outfile="$LIBS/three/three-bundle.min.js"
cp node_modules/three/LICENSE "$LIBS/three/LICENSE-three.txt"
cp node_modules/d3-force-3d/LICENSE "$LIBS/three/LICENSE-d3-force-3d.txt"
rm -rf "$WORK"
ls -la "$LIBS/three"
