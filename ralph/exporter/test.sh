#!/bin/bash
# The exporter loop's test command: Ontospy's offline suite, in its own env.
# Extra arguments narrow the run, e.g. `ralph/exporter/test.sh ontospy/tests/test_index.py -x`.
cd "$(dirname "$0")/../.." || exit 1
if [ $# -eq 0 ]; then set -- ontospy/tests; fi
exec /Users/michele.pasin/envs/ontospy2b/bin/python -m pytest -m "not remote" -q -p no:cacheprovider "$@"
