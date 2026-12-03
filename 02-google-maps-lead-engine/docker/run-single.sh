#!/usr/bin/env bash
# One gosom worker with the web UI and REST API on 127.0.0.1:8080.
# This is the bring-up I used before moving to docker-compose with three workers.
set -euo pipefail
mkdir -p gmapsdata
docker pull gosom/google-maps-scraper
docker run --rm \
  -v gmaps-playwright-cache:/opt \
  -v "$PWD/gmapsdata:/gmapsdata" \
  -p 127.0.0.1:8080:8080 \
  gosom/google-maps-scraper \
  -data-folder /gmapsdata
