# Signal-Based List Building

The centre of my GTM work: catch hot go-to-market signals as they happen, enrich the account, score it on **fit + intent**, and route it to the right rep with a **speed-to-lead SLA** in **Salesforce / HubSpot**, so reps spend their time on conversations instead of working out who to call and why.

Clay is the enrichment and signal workbench, with waterfall enrichment, signal columns and **Claygent** research agents. Webhooks from Clay, **n8n** and **Zapier** feed a small FastAPI router that does the scoring, assignment and CRM writes. I built and iterated it with Claude Code and my AI agent team (see [05-ai-agents-and-skills](../05-ai-agents-and-skills/)).

> No data is included. This folder holds the code, configs and method only.

```mermaid
flowchart LR
  subgraph CAPTURE[Signal capture]
    CL[Clay tables<br/>signal columns + Claygents]
    N8[n8n webhooks]
    ZP[Zapier zaps]
    WEB[Website form / free AI visibility check]
    CRMA[CRM activity]
  end
  CL -- HTTP API column --> R
  N8 -- HMAC-signed POST --> R
  ZP -- HMAC-signed POST --> R
  WEB -- inbound --> R
  CRMA -- lapsed opp --> R
  subgraph R[Signal router · FastAPI]
    D[Dedupe<br/>idempotency key] --> S[Score<br/>fit + decayed intent]
    S --> T{Tier A/B/C?}
    T -- no --> K[Stay in Clay<br/>re-score on next signal]
    T -- yes --> RT[Route<br/>territory · segment · capacity]
  end
  RT --> SF[(Salesforce / HubSpot<br/>account · owner · task)]
  RT --> SLA[SLA clock]
  SF --> SEQ[Sequence after rep approval<br/>see 03-outbound-crm-automation]
  SEQ -- first touch --> SLA
  SLA -- breach --> AL[Alert to lead<br/>reassign]
```

## What it does
- **Captures six families of signals:** intent, job changes, hiring, funding and news, web engagement, and technographic changes, plus reputation gaps from Google Maps and lapsed opportunities re-engaging in the CRM. The catalog with weights, half-lives and plays is in `config/signals.yaml`.
- **Runs Claygents for account research.** Clay AI research agents check ownership (independent or chain), find the decision-maker, scan for hiring and news, spot digital-presence gaps, and draft one personalisation line for rep review. See [clay/claygents.md](clay/claygents.md).
- **Scores fit + intent.** Fit covers ICP vertical, headcount band, US geography, persona title (owner and C-suite through manager), technographic gaps and reputation gap. Intent is the sum of live signals, each decayed by its half-life. Every point carries a reason that reps see in the CRM.
- **Routes with speed-to-lead.** An existing owner keeps the account. Otherwise it goes to an SDR whose territory and segment fit, with the lowest load and spare capacity, falling back to a queue. SLA minutes come from the tier, with the shortest clock for inbound hand-raisers.
- **Writes to the CRM once, correctly.** Salesforce and HubSpot adapters upsert the account on domain, keep score fields current, set the owner and create a task due at the SLA deadline.
- **Enforces the SLA.** A monitor flags any routed account with no first touch by its due time and alerts a lead to reassign.

## How it works
| Piece | File | Notes |
|---|---|---|
| Webhook API | `src/signals/webhook.py` | `/webhooks/signal`, `/clay`, `/inbound`, `/touch`; HMAC-SHA256 on every request |
| Normalisation | `src/signals/normalize.py` | One `Signal` shape from any tool; domain is the account key |
| Clay in / out | `src/signals/clay.py` | Push rows to a Clay Webhook table; map finished rows and signal columns back |
| Scoring | `src/signals/scoring.py` | Fit weights from `icp.yaml`; intent decay `w × 0.5^(age/half_life)`; tiers |
| Routing | `src/signals/routing.py` | Territory by US state, segment by headcount, capacity per rep per day |
| Pipeline | `src/signals/pipeline.py` | Dedupe → score → route → CRM → SLA, idempotent on webhook retries |
| CRM | `src/signals/crm/` | `hubspot.py` (CRM v3 search, upsert, tasks), `salesforce.py` (external-id upsert on `Domain__c`, Task) |
| SLA | `src/signals/sla_monitor.py` | Breach check every few minutes from cron or n8n |
| n8n | `n8n/*.workflow.json` | Importable workflows: signal forwarder with HMAC, SLA schedule |
| Zapier | `zapier/README.md` | Catch → sign → POST recipes |

The Google Maps engine that feeds the Companies table is in the [02-google-maps-lead-engine](../02-google-maps-lead-engine/).

## Tech stack
Clay (tables, waterfall enrichment, signal columns, Claygents, HTTP API) · n8n · Zapier · Python 3.10+ · FastAPI · SQLite · httpx · Salesforce REST · HubSpot CRM v3 · Instantly · HeyReach

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && pip install -e .
cp .env.example .env               # set WEBHOOK_SECRET; leave CRM_PROVIDER blank for a dry run
uvicorn signals.webhook:app --port 8088
pytest -q
```
Import `n8n/signal-forwarder.workflow.json` into n8n and set `WEBHOOK_SECRET` and `SIGNAL_ROUTER_URL` as n8n environment variables. In Clay, add an HTTP API column that POSTs the row to `/webhooks/clay` with an `x-signature` header.

## Folder structure
```
01-signal-based-list-building/
├── clay/          # Clay table design and Claygents
│   ├── claygents.md
│   └── README.md
├── config/        # YAML and list configs, no data
│   ├── icp.yaml
│   ├── icp_titles.txt
│   ├── routing.yaml
│   └── signals.yaml
├── docs/          # method and policy docs
│   └── signal-playbook.md
├── n8n/           # importable n8n workflows
│   ├── signal-forwarder.workflow.json
│   └── sla-monitor.workflow.json
├── src/           # source code
│   └── signals/
│       ├── crm/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── hubspot.py
│       │   └── salesforce.py
│       ├── __init__.py
│       ├── clay.py
│       ├── config.py
│       ├── models.py
│       ├── normalize.py
│       ├── pipeline.py
│       ├── routing.py
│       ├── scoring.py
│       ├── sla_monitor.py
│       ├── store.py
│       └── webhook.py
├── tests/         # pytest suite
│   └── test_signals.py
├── zapier/        # Zapier recipes
│   └── README.md
├── .env.example
├── pyproject.toml
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

## Design decisions
- **Domain as the account key.** Every source agrees on it after normalisation, so Clay, n8n, Zapier and the CRM converge on one record.
- **Decay over thresholds.** Intent fades on a half-life, so stale activity stops crowding out fresh activity without anyone cleaning lists by hand.
- **Explainable scores.** Reps act on scores they can read. Each point is a sentence in the CRM task.
- **Existing owner wins.** Routing never moves an account a rep is already working.
- **Idempotent webhooks.** Senders retry, so each signal carries an idempotency key and duplicates are dropped before scoring.
- **Dry run by default.** With no CRM configured, the router scores and routes but writes nothing, which made it safe to test new signals.
- **Human review where it matters.** Claygent personalisation lines and every sequence start wait for a rep's approval. Nothing auto-sends.
- **Retire signals that do not predict meetings.** The catalog has a `retired:` list on purpose.
