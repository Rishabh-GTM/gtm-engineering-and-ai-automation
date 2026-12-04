# GTM Engineering and AI Automation

The GTM engineering systems I built to find, qualify and book meetings with US buyers. The headline is **signal-based list building**: I catch buying signals as they happen, enrich the account, score it on fit and intent, and route it to the right rep with a speed-to-lead SLA in **Salesforce / HubSpot**. Around it sit a self-hosted Google Maps lead engine, compliance-gated outbound, a free AI visibility check that brings in inbound leads, and a team of AI agents plus Claude Code that ran the whole pipeline with human approval gates. A sixth folder is a separate platform: an agentic supplier-matchmaking workflow for contractors and manufacturers. A seventh folder, `07`, is a full-stack AI agentic workflow for US defense and military procurement.

**Industries:** SaaS, hiring and staffing agencies, medical, pharmaceuticals, manufacturing, low-code / no-code, marketing agencies, US defense and military procurement, and especially cybersecurity.

> **No lead data.** This repository holds code, configs and method only. No prospect lists, scraped rows, enrichment output, form submissions or CRM exports are committed, and the root `.gitignore` blocks CSV, TSV, XLSX and JSONL files.

```mermaid
flowchart LR
  SIG[Buying signals<br/>intent · job changes · hiring<br/>funding · web · technographic] --> LB
  MAPS[02 Google Maps lead engine<br/>gosom in Docker + SOP filters] --> LB
  subgraph LB[01 Signal-based list building]
    EN[Enrichment<br/>Clay + provider waterfall] --> SC[Fit + intent scoring]
    SC --> RT[Routing<br/>territory · capacity · SLA]
  end
  AVC[04 AI visibility check<br/>free inbound lead magnet] -- inbound lead --> RT
  RT --> OB[03 Outbound<br/>Instantly · HeyReach · opt-in SMS<br/>compliance gates]
  RT --> CRM[(Salesforce / HubSpot<br/>one record per prospect)]
  OB -- replies + touches --> CRM
  CRM --> MTG[Booked meeting]
  OPS[05 AI agents + Claude Code<br/>operating layer · approval gates · credit caps] -.-> MAPS
  OPS -.-> LB
  OPS -.-> OB
  OPS -.-> AVC
```

## Projects
| Folder | What it does | Key tools |
|---|---|---|
| [01-signal-based-list-building](01-signal-based-list-building/) | Captures GTM signals, scores fit + decayed intent, routes accounts to reps with a speed-to-lead SLA | Clay, Claygents, n8n, Zapier, FastAPI, Salesforce, HubSpot |
| [02-google-maps-lead-engine](02-google-maps-lead-engine/) | Builds US local-business lists from a self-hosted Maps scraper, cleans them to a written SOP, enriches contacts under a credit cap | Docker, gosom, Census CBSA, shapely, Apollo, Amplemarket, Prospeo, Snov.io |
| [03-outbound-crm-automation](03-outbound-crm-automation/) | Gates every lead (CAN-SPAM, TCPA, suppression, approval), loads campaigns, routes replies, logs every touch to the CRM | Instantly, HeyReach, Twilio, Apps Script, Salesforce, HubSpot |
| [04-ai-visibility-check](04-ai-visibility-check/) | A free AI visibility check used as an inbound lead magnet; every submit lands in a Google Sheet, a Gmail alert and the inbound router | FastAPI, Gemini, Google Apps Script, Sheets, Gmail, Vercel |
| [05-ai-agents-and-skills](05-ai-agents-and-skills/) | The operating layer: agent roles, approval gates, credit caps, saved skills, routines and how I used Claude Code | AI agents, Claude Code, MCP, Python |
| [06-deployment-of-ai-agents-for-supplier-matchmaking](06-deployment-of-ai-agents-for-supplier-matchmaking/) | Agentic platform that matches manufacturers to contractors: six webhook desks, two sub-agents, human approval gates; includes the portfolio site | Node, Express, React, Vite, TypeScript, local DB / Supabase, webhooks |
| [07-ai-agentic-workflow-us-defense-military](07-ai-agentic-workflow-us-defense-military/) | AI Agentic Workflow (US Defense and Military): Gate A RFQ intake, 25-field AI extraction, MCP supplier-on-bench matching, 23-key Digital Prospectus scoring, and human-only approval (45–60 min → 10–15 min, $5K–$10K saved, 19,764 NSN pairs batched). | FastAPI, PostgreSQL 16 (SKIP LOCKED), React + Vite + Tailwind, Cursor AI Agents, MCP, Docker Compose, HMAC-SHA256 |

## 06 — Supplier matchmaking platform
Enterprise-level **agentic supplier matchmaking** for contractors and manufacturers, with the **backend and frontend built from scratch**. **8 agents in the live pipeline (6 webhook desks + 2 sub-agents)**. Human approval gates between every stage, one webhook per desk, a local database out of the box (or your own Postgres / Supabase), and pluggable contact data. Clone the folder, run the demo, and click through the pipeline: see [06-deployment-of-ai-agents-for-supplier-matchmaking](06-deployment-of-ai-agents-for-supplier-matchmaking/).

## 07 — AI Agentic Workflow (US Defense and Military)
**AI agentic workflow for US defense and military procurement.** It pairs a lean **FastAPI + PostgreSQL 16** workflow engine (7 enforced stages, a `SKIP LOCKED` job queue, HTTP 422/409 guards and an audit trail) with **4 Cursor AI Agents** (Doc-Extraction, Digital Prospectus, Backend Orchestration and a 6-hour Workspace Retention agent) and a **React Operator Workbench**. Together they match US defense and military demand requests with the best onboarded suppliers on bench, cutting turnaround from 45–60 min to 10–15 min, saving $5K–$10K, and evaluating $9.7M–$58.2M+ in defense pipeline value (up to 19,764 NSN pairs in parallel batches). It ships with a 1-command `docker compose up` local prototype and a standalone demo UI: see [07-ai-agentic-workflow-us-defense-military](07-ai-agentic-workflow-us-defense-military/).

## How this repo is organised
- Folders are numbered in pipeline order. Start with `01`, the core of the work. The others feed it (02, 04), act on its output (03) or run it (05). `06` is a separate platform: supplier matchmaking for contractors and manufacturers. `07` is a separate AI agentic workflow for US defense and military procurement.
- Each folder is a self-contained project with its own README in the same order: summary, diagram, What it does, How it works, Tech stack, Run it, Folder structure, Design decisions.
- Each concept is explained in one place, and other folders link to it:

  | Concept | Lives in |
  |---|---|
  | Scoring and routing | 01 |
  | Enrichment waterfall | 02 |
  | Compliance gates | 03 |
  | Apps Script lead capture | 04 |
  | Agents and Claude Code | 05 |
  | Supplier matchmaking agents | 06 |
  | AI agentic workflow (US defense & military, Gate A + MCP) | 07 |
- Each of folders 01–05 keeps its own `requirements.txt`, `requirements-dev.txt` and `.env.example` (placeholders only). One MIT `LICENSE` at the root covers folders 01–05 and 07. Folder 06 is a Node project with its own `.env.example` and an All-rights-reserved notice in that folder. One root `.gitignore` covers the repo.

## Tech stack
| Area | Tools |
|---|---|
| Signals and enrichment | Clay (tables, waterfall, signal columns, Claygents), Apollo, Amplemarket, Prospeo, Snov.io |
| List building | gosom google-maps-scraper in Docker, Census CBSA and county shapes, pandas, shapely |
| Workflow and webhooks | n8n, Zapier, FastAPI, HMAC-signed webhooks, SQLite |
| CRM | Salesforce REST, HubSpot CRM v3 |
| Outbound | Instantly, HeyReach, Twilio (opt-in SMS), Gmail / Outlook, Google Apps Script |
| Inbound | FastAPI, Gemini, Google Apps Script, Google Sheets, Gmail, Vercel |
| AI operations | AI agents with approval gates, Claude Code, MCP servers |
| Supplier matchmaking platform | Node, Express, React, Vite, TypeScript, local JSON database or Supabase / Postgres, webhook desks |
| AI agentic workflow (US Defense & Military) | FastAPI, PostgreSQL 16, React, Vite, Tailwind, Cursor AI Agents, MCP, Docker Compose, HMAC-SHA256 |
| Languages and testing | Python 3.10+, JavaScript (Apps Script), pytest, Node test runner |

## Run the tests
```bash
python -m venv .venv && source .venv/bin/activate
make install        # installs every folder's requirements-dev.txt
make test           # or: scripts/test-all.sh
```
Each folder's README also shows how to run that project on its own.

## License
Folders 01–05 and 07 are MIT (folder 07 ships EXAMPLE data only, zero client data). See [LICENSE](LICENSE). Folder 06 ([Deployment of AI agents for supplier matchmaking](06-deployment-of-ai-agents-for-supplier-matchmaking/)) is All rights reserved, view only; see that folder's `LICENSE`.
