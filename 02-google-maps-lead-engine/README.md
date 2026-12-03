# Google Maps Lead Engine

A self-hosted list-building engine I built to cover owner-operated local businesses across the US. It runs the open-source [gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper) in Docker, fans a city × vertical × keyword grid out over several workers, cleans every row against a written SOP, and hands a deduplicated master to a waterfall of contact providers (Apollo → Amplemarket → Prospeo → Snov.io) under a hard credit cap.

> No data is included. This folder holds the code, configs and method only. Lead files, scraped CSVs and enrichment output were never committed.

```mermaid
flowchart LR
  subgraph PLAN[Plan coverage]
    C[Census CBSA files] --> MP[metro_planner.py<br/>top metros per state<br/>+ county FIPS]
    V[verticals.yaml<br/>keyword grid] --> G[job_grid.py<br/>city x vertical jobs]
    MP --> G
  end
  subgraph SCRAPE[Scrape in Docker]
    G --> R[runner.py<br/>queue + status file]
    R --> W1[gosom :8080]
    R --> W2[gosom :8081]
    R --> W3[gosom :8082]
  end
  subgraph CLEAN[SOP filters]
    W1 & W2 & W3 --> RAW[(raw CSVs<br/>git-ignored)]
    RAW --> F[sop_filter.py<br/>geofence · rating · chains<br/>dedupe · priority]
  end
  subgraph ENRICH[Waterfall enrichment]
    F --> T[ICP titles<br/>C-suite to Manager]
    T --> A[Apollo] --> AM[Amplemarket] --> P[Prospeo] --> S[Snov.io finder]
    S --> SV[Snov.io verifier]
  end
  SV --> CRM[Clay / Salesforce / HubSpot]
  B{{Credit cap<br/>approved per batch}} -.-> A & AM & P & S & SV
```

## What it does
- **Plans US coverage from public Census data.** `metro_planner.py` reads the CBSA delineation and population files and picks the top metros in every state, each with its county FIPS list. That file drove both the job grid and a drill-down coverage map (US → state → county/ZIP) I used to plan territory by territory.
- **Builds a query grid.** Every place is crossed with ten local-business verticals (restaurants, retail, home services, personal care, dental, local medical, auto, professional services, fitness and education, pet), and each vertical carries its own Google Maps keyword list.
- **Scrapes at scale, unattended.** Three gosom containers run side by side. The runner hands out jobs, polls status, downloads CSVs, retries empty results once and records every state change, so a restart resumes instead of starting over.
- **Cleans to the SOP.** Geofence (ZIP or county polygon), reputation buckets, chain and franchise denylist, multi-key dedupe and Hot/Warm/Visibility priority. See [docs/sop.md](docs/sop.md).
- **Finds the right contact.** Only ICP titles from owner and C-suite down to manager go in. The waterfall stops at the first verified email and never spends past the batch cap.

## How it works

### 1. Scraper in Docker
`docker/run-single.sh` is the one-container bring-up: the gosom image with a Playwright cache volume, a data folder for its job database, and the web UI and REST API on `127.0.0.1:8080`. For full-state runs I moved to `docker/docker-compose.yml`, which runs three workers on ports 8080–8082 with separate data folders. Everything stays on localhost. When an early public tunnel died mid-run, I switched to local ports and never needed one again.

### 2. Jobs over the REST API
`gosom_client.py` wraps `POST /api/v1/jobs`, `GET /api/v1/jobs/{id}` and `GET /api/v1/jobs/{id}/download`. Each job carries its keywords, centre point, radius, depth, zoom, `email: true` (gosom visits each website for a public contact address) and a max run time. Job names follow `<PREFIX>_<City>_<Vertical>`, so status tracking and reruns are deterministic.

### 3. Resumable runner
`runner.py` starts one thread per worker port, all pulling from a shared queue. Status goes to a JSON file after every change (`running`, `downloaded`, `retry`, `failed_permanent`, `error`). A CSV under 1 KB counts as empty and is retried once. A job past its time ceiling is abandoned so it cannot block the queue. `scripts/watch_and_filter.sh` re-runs the filter whenever a new CSV lands, so a clean master exists the whole time a long batch runs.

### 4. SOP filters
`sop_filter.py` maps gosom's columns to one schema and applies the SOP in a fixed order:

| Stage | Rule |
|---|---|
| Geofence | `ZipFence` (allow-list plus reject list of look-alike towns) or `CountyFence` (Census county polygons via shapely STRtree, kept only if inside a target metro) |
| Reputation | ≤ 4.4 target · ≥ 4.5 dropped or tagged · no rating or < 3 reviews → Visibility list |
| Chains | Denylist with word-boundary matching for short tokens, so "arco" never hits a business whose name only contains those letters; 5,000+ reviews → manual review |
| Dedupe | `place_id`, then name + phone digits; keep the most complete row; cross-dedupe main vs Visibility; drop names at 3+ addresses |
| Email hygiene | Strip image file names, placeholder and website-builder addresses that scrapers pick up |
| Priority | Hot = target rating + 20 reviews + website; else Warm |

### 5. Waterfall enrichment
`enrich/waterfall.py` runs providers in order and stops at the first verified email. Every lookup draws from one `CreditBudget`. When the cap is hit the run stops and reports what it spent. Providers in `enrich/providers.py`:

| Provider | Call |
|---|---|
| Apollo | `POST /api/v1/people/match` (name + domain) |
| Amplemarket | `GET /people/find` (name + company domain, or LinkedIn URL) |
| Prospeo | `POST /enrich-person` with `only_verified_email` |
| Snov.io | `POST /v2/emails-by-domain-by-name/start` → poll result; `POST /v2/email-verification/start` → poll result |

Company domains for name-only rows came from a separate domain-finder skill (cross-source voting plus a homepage check), kept in the [05-ai-agents-and-skills](../05-ai-agents-and-skills/).

## Tech stack
Docker · gosom google-maps-scraper (Go + Playwright) · Python 3.10+ · httpx · pandas · pyshp + shapely · PyYAML · Census CBSA and county shapefiles · Apollo · Amplemarket · Prospeo · Snov.io · Clay · Salesforce / HubSpot

## Run it
```bash
# 1. Scraper workers
cd docker && docker compose up -d && cd ..

# 2. Python env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && pip install -e .
cp .env.example .env            # add only the provider keys you use

# 3. Plan metros (public Census files saved under ./geo)
python -m lead_engine.metro_planner --delineation geo/list1_2023.xlsx --population geo/cbsa-est2023-alldata.csv

# 4. Scrape, filter, enrich
cp config/places.example.yaml config/places.yaml       # your search centres
cp config/geofence.example.yaml config/geofence.yaml   # ZIP or metro mode
python -m lead_engine.cli scrape --places config/places.yaml --prefix US --ports 8080 8081 8082
python -m lead_engine.cli filter --geofence config/geofence.yaml
python -m lead_engine.cli enrich --contacts data/contacts.csv --cap 200 --out data/enriched.csv

pytest -q
```
Everything under `data/` is git-ignored.

## Folder structure
```
02-google-maps-lead-engine/
├── config/        # YAML and list configs, no data
│   ├── chain_denylist.txt
│   ├── geofence.example.yaml
│   ├── icp_titles.txt
│   ├── job_defaults.yaml
│   ├── places.example.yaml
│   └── verticals.yaml
├── docker/        # gosom scraper workers
│   ├── docker-compose.yml
│   └── run-single.sh
├── docs/          # method and policy docs
│   └── sop.md
├── scripts/       # helper shell scripts
│   └── watch_and_filter.sh
├── src/           # source code
│   └── lead_engine/
│       ├── enrich/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── providers.py
│       │   └── waterfall.py
│       ├── __init__.py
│       ├── cli.py
│       ├── config.py
│       ├── geo.py
│       ├── gosom_client.py
│       ├── job_grid.py
│       ├── metro_planner.py
│       ├── runner.py
│       ├── schema.py
│       └── sop_filter.py
├── tests/         # pytest suite
│   └── test_sop_filter.py
├── .env.example
├── pyproject.toml
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

## Design decisions
- **Self-hosted over a paid Maps API.** gosom returns the fields that matter for local-business prospecting (category, rating, review count, website, phone, public email, place_id). Running it in Docker on localhost kept it repeatable. Scraping Maps sits outside Google's terms of service, so I kept volume moderate and stayed on public business-listing fields. The Google Places API is the sanctioned route if you need one.
- **Filter after scraping, never trust the search circle.** Maps results bleed into neighbouring towns, so every row is re-checked against ZIPs or county polygons.
- **Rating ≤ 4.4 as the fit signal.** A business with room to grow its reviews and visibility is a better fit for what I was selling than a 4.9 with thousands of reviews. Businesses without a rating were not thrown away; they went to their own Visibility list for a different play.
- **Denylist learns from QA.** Each franchise a QA pass caught went into the config, so the next state's run filtered it automatically.
- **Resumable by default.** Long multi-state runs fail in boring ways (a container restarts, a job hangs). A status file and stable job names make every failure a resume, not a restart.
- **Cheapest-first waterfall with a hard cap.** Credits are approved per batch before the run, and code enforces the cap instead of trusting an operator to watch it.
- **No data in git.** The root `.gitignore` blocks CSV, TSV, XLSX and JSONL files and the `data/` folder.
