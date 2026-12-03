#!/usr/bin/env bash
# Re-run the SOP filter every time a new raw CSV lands, and once more when the
# runner prints ALL_DONE. Keeps a live, clean master while a long batch runs.
set -euo pipefail
GEOFENCE="${1:?usage: watch_and_filter.sh <geofence.yaml> [run.log]}"
RUNLOG="${2:-data/run.log}"
last=""
while true; do
  cur=$(ls data/raw 2>/dev/null | wc -l)
  if [ "$cur" != "$last" ]; then
    python -m lead_engine.cli filter --geofence "$GEOFENCE" > data/filter_last.log 2>&1 || true
    last=$cur
  fi
  if grep -q ALL_DONE "$RUNLOG" 2>/dev/null; then
    python -m lead_engine.cli filter --geofence "$GEOFENCE" > data/filter_last.log 2>&1
    echo "final filter done"
    exit 0
  fi
  sleep 60
done
