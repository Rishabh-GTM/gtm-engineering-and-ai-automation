#!/usr/bin/env bash
# Run every project's test suite from the repo root.
# Usage: scripts/test-all.sh            (uses the active Python environment)
#        make install && make test      (installs each folder's dev requirements first)
set -euo pipefail
cd "$(dirname "$0")/.."
status=0
for dir in 0*-*/; do
  name="${dir%/}"
  printf '\n== %s\n' "$name"
  if ! (cd "$name" && python -m pytest -q); then
    status=1
  fi
done
exit "$status"
