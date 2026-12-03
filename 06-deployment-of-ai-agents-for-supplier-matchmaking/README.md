# Supplier Matchmaking Agent: Contractors & Manufacturers

Agentic AI workflow + platform that matches manufacturers to contractors. **Agents prepare, humans approve.**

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

## Folder map
| Path | What |
|---|---|
| `api/` | Express backend: routes, webhooks, storage layer, optional sheet bridge, approvals, tests |
| `web/console/` | React client app (optional Vercel reference config) |
| `web/operator-ui/` | Operator screens served by the API |
| `agents/` | One JSON per agent: role, inputs, outputs, gate, skills |
| `skills/` | Reusable agent skills |
| `docs/` | Architecture, data flow, how you could deploy it |
| `portfolio/` | Single-file portfolio site (`index.html`). Open locally; not deployed |

## Run locally (works out of the box)
```
cd api
npm install
npm start          # http://localhost:3000, mock agents, local database
```
Sign in with any name and the password `demo-password` (set `APP_PASSWORD` in `.env` to change it). No accounts, keys or database server needed: data lives in `api/data/local-db.json`.

**Use your own database.** Supabase or any Postgres: run `api/db/supabase/migrations/001_init.sql`, then set `DB_PROVIDER=supabase`, `SUPABASE_URL` and a key in `.env`. Steps in `docs/deployment.md`.

**Use your own prospecting tool.** I used Snov.io; plug in any prospecting tool such as Apollo, ZoomInfo or Clay (`CONTACT_PROVIDER`, `api/lib/providers/contact-data/`).

**Not deployed: this repo is a reference build. Demo on request.**

© 2026 Rishabh Dhaila. All rights reserved. View only, see `LICENSE`.
