#!/usr/bin/env bash
# Sets up this folder to run ELEMER in Clawfield: fetches the Endolexis engine at the commit the minds were built on,
# lays the patched engine files over it (endolexis-patches/), and installs numpy if missing.
# Then:  LUNE=/path/to/lune ./grid.sh        (CLAWFIELD defaults to the IslandAdventures checkout, see grid.sh)
set -euo pipefail
cd "$(dirname "$0")"
COMMIT=1e880949dfa1d81af1de09aaebd18e50a4bf26ad
if [ ! -d endolexis/.git ]; then
  git clone -q https://github.com/csikiati/endolexis endolexis
fi
git -C endolexis fetch -q --depth 1 origin "$COMMIT" 2>/dev/null || true
git -C endolexis checkout -q "$COMMIT"
cp -r endolexis-patches/src/. endolexis/src/
PY=${PY:-python3}
"$PY" -c "import numpy" 2>/dev/null || "$PY" -m pip install --user numpy
echo "ready: endolexis at ${COMMIT:0:7} with patches; run ./grid.sh"
