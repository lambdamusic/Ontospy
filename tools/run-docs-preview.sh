#!/bin/bash

# preview the docs site locally, rebuilding on every save: http://localhost:8111/Ontospy/
# (port 8111, not Zensical's default 8000); see zensical.toml

# prerequisites: chmod u+x run-docs-preview.sh
# requires: pip install zensical (same version as in .github/workflows/docs.yml)

# zensical.toml is at the repo root: run from there, wherever this is called from
cd "$(dirname "$0")/.." || exit 1

zensical serve -a localhost:8111 "$@"
