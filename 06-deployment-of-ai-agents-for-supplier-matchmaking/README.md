# Supplier Matchmaking Agent: Contractors & Manufacturers

Agentic AI workflow + platform that matches manufacturers to contractors. **Agents prepare, humans approve.** Backend and frontend built from scratch. **8 agents in the live pipeline (6 webhook desks + 2 sub-agents).**

`Node · Express · React · Vite · TypeScript · Local DB / Supabase · Webhooks · Optional Apps Script / Google Sheets`

## System
```mermaid
flowchart LR
  SQ[Supplier Qualification] --> PB[Product Book] --> OF[#1 Opportunity Finder] --> AG[#2 Advisory GTM] --> ID[#3 Intro Desk] --> DD[#4 Deal Desk]
  AG --- EM[Execution Matching]
  AG --- RM[Relationship Manager]
```
![pipeline](docs/pipeline.svg)

Web app → API → one webhook per agent → results store (local DB by default) → approval gate → next agent.

## Highlights
- 6 desks + 2 sub-agents, each with written instructions and reusable skills
- Human approval gate between every stage, enforced by the API
- Webhook per agent, host allow-list, secrets only in env
- Pluggable storage: local database out of the box, or your own Supabase / Postgres
- Pluggable contact data: I used Snov.io; plug in any prospecting tool such as Apollo, ZoomInfo or Clay
- Live status timeline, audit log, file links

## Run the demo on your computer

You need Node 20 or newer (`node -v`). No cloud account, API key or database server is required. The default setup is a **local database**, a **mock contact provider**, **mock webhook desks**, and **no Google Sheet**.

```bash
git clone https://github.com/Rishabh-GTM/gtm-engineering-and-ai-automation.git
cd gtm-engineering-and-ai-automation/06-deployment-of-ai-agents-for-supplier-matchmaking/api
cp .env.example .env
npm install
npm start
```

In a second terminal, still inside `api/`:

```bash
npm run seed
```

Then open [http://localhost:3000](http://localhost:3000). Sign in as `Approver A` or `Approver B` with the password `demo-password` (set `APP_PASSWORD` in `.env` to change it). You should already see sample cases. Click a case and walk the pipeline: Supplier Qualification → Product Book → Opportunity Finder → Advisory GTM (the two sub-agents run behind it) → Introduction Desk → Deal Desk. Every later step waits for a human approval. Try the words `HOLD` or `DROP` in a new supplier name to see those outcomes, or submit your own supplier.

Data is stored in `api/data/local-db.json`. Sample files from the mock desks land in `api/files/`. Neither folder is committed.

**Optional: React console.** The operator screens above are the full pipeline UI. The React client in `web/console/` also runs on its own, against an in-browser mock API:

```bash
cd web/console
cp .env.example .env
npm install
npm run dev
```

**Use your own database.** Supabase or any Postgres: run `api/db/supabase/migrations/001_init.sql`, then set `DB_PROVIDER=supabase`, `SUPABASE_URL` and a key in `.env`. Steps in `docs/deployment.md`.

**Use your own prospecting tool.** I used Snov.io; plug in any prospecting tool such as Apollo, ZoomInfo or Clay (`CONTACT_PROVIDER`, `api/lib/providers/contact-data/`).

**Connect live agent webhooks** when you are ready: put each desk URL and key in `.env`, set `WEBHOOK_MODE=live` and a real `APP_PASSWORD`. See `docs/deployment.md`.

## Folder map
| Path | What |
|---|---|
| `api/` | Express backend: routes, webhooks, storage layer, optional sheet bridge, approvals, tests. `npm run seed` loads sample data |
| `web/console/` | React client app (in-browser mock by default; optional Vercel config) |
| `web/operator-ui/` | Operator screens served by the API at http://localhost:3000 |
| `agents/` | One JSON per agent: role, inputs, outputs, gate, skills |
| `skills/` | Reusable agent skills |
| `docs/` | Architecture, data flow, how to run it and optional hosting |
| `portfolio/` | Single-file portfolio site (`index.html`). Open it in a browser |

© 2026 Rishabh Dhaila. All rights reserved. View only, see `LICENSE`.
