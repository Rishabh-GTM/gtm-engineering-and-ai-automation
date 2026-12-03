# 07 — AI Agentic Workflow (US Defense and Military)

> Cursor AI Agents + a Client MCP server turn a US defense **Client Requirement** (demand request / RFQ package) into a
> validated, scored **Digital Prospectus** for a human Gate A bid decision, and match the **best tender × best onboarded
> supplier on bench**. This folder is a runnable, sanitized prototype of that production workflow.

**All data in this folder is fictional EXAMPLE data.** No client names, NSNs, CAGE codes, part numbers, people, URLs or
credentials from the real engagement are included. "Client" / "Defense Procurement Client" stands in for the real customer.

![Digital Prospectus in the Operator Workbench](docs/screenshots/03-digital-prospectus.png)

## Summary and impact

| Metric | Before | With the AI agentic workflow |
|---|---|---|
| Time per Gate A package (intake → extraction → prospectus) | 45–60 min of manual work | **10–15 min**, human review only |
| Cost saved | — | **$5K–$10K** in analyst time |
| NSN pairs processed | — | **19,764** NSN / part-number pairs |
| Defense pipeline evaluated | — | **$9.7M–$58.2M+** |
| Output quality | Free-form notes | One 23-key JSON per opportunity, schema-gated (HTTP 422) |
| Supplier matching | Spreadsheet lookups | Best tender × best onboarded supplier, with PO / quote evidence |
| Environments | Separate per-environment profiles | Zero separate profiles — one config via environment variables |
| Tests | — | Automated backend suite (Postgres-backed + contract tests) and a 13-step scripted E2E demo |

## Architecture

```mermaid
flowchart LR
  subgraph UI["Operator Workbench (React + Vite + Tailwind)"]
    W1["Intake & Prospectus<br/>4-step stepper"]
    W2["Suppliers on Bench"]
  end
  subgraph BE["Workflow engine (FastAPI + PostgreSQL 16)"]
    API["/api — operator key<br/>422 schema gates · 409 status guards"]
    Q[("jobs table<br/>FOR UPDATE SKIP LOCKED<br/>leases · 3 retries")]
    AUD[("audit_log")]
    AI["/ai — worker key<br/>claim · complete · fail"]
  end
  subgraph AG["Cursor AI Agents"]
    X["Doc-Extraction agent<br/>25-field Opportunity Draft"]
    P["Digital Prospectus agent<br/>23-key JSON · 6 signals · 10 questions"]
  end
  MCP["Client MCP server<br/>NSN pairs · sources · suppliers · quotes · POs"]

  W1 & W2 <-->|REST + X-API-Key| API
  API --> Q
  API --> AUD
  Q -. "HMAC-signed wake-up webhook" .-> AG
  AG <-->|claim / submit JSON| AI
  AI --> Q
  P <-->|"MCP tools (read + save narrative)"| MCP
```

### The 7-stage Gate A flow

```mermaid
sequenceDiagram
  autonumber
  actor Op as Operator
  participant UI as Workbench
  participant API as FastAPI + PG16 queue
  participant AG as Cursor AI Agent
  participant MCP as Client MCP
  actor Rev as Reviewer
  Op->>UI: Drop Client Requirement package
  UI->>API: create opportunity + upload (sha256) + "Extract with AI"
  API-->>AG: extract job queued (SKIP LOCKED lease, wake-up webhook)
  AG->>API: 25-field Opportunity Draft (422 if it breaks the contract)
  Op->>UI: Confirm extracted fields (status in_review → gate_a_queue)
  UI->>API: "Generate Digital Prospectus" → prospectus job
  AG->>MCP: get_opportunity_nsn_pairs → build_digital_prospectus → get_prospectus_job
  AG->>MCP: save_prospectus_narrative (6 signals, 10 questions)
  AG->>API: 23-key Digital Prospectus (validated, stored, audited)
  Rev->>UI: Pass / Partial / No-Bid (AI band is advisory only)
  UI->>API: decision → hand-off to the Client system of record (409 on illegal moves)
```

Statuses: `intake → extracting → in_review → gate_a_queue → prospectus_running → gate_a_queue → decided → handed_off`.

## What it does

1. **Intake** — the operator drops a Client Requirement package (RFQ, parts list, email). Files are stored and sha256 fingerprinted.
2. **Extraction** — a Doc-Extraction AI agent returns a fixed 25-field Opportunity Draft plus an NSN / part number / quantity table and an evidence map. Empty means "not in the source"; nothing is guessed.
3. **Human confirmation** — the operator edits and confirms the fields.
4. **Digital Prospectus** — a Digital Prospectus AI agent calls the Client MCP for NSN pairs, known vs new sources, supplier activity, quotes and PO history, then writes the narrative: band (Pursue / Partial / Weak), score, 6 evidence signals, 10 human review questions and a recommended action that must start with `Proceed to Gate A.` (coverage > 75 %) or `More research is needed before Gate A.`.
5. **Best tender × best onboarded supplier** — scored suppliers on bench are ranked against the demand request.
6. **Gate A decision** — a human reviewer records Pass / Partial / No-Bid. The AI band is stored next to the human decision for audit.
7. **Hand-off** — the decided opportunity is handed off to the Client system of record. Suppliers can be onboarded to the bench (certifications ISO 9001 / AS9100 / TS16949, capabilities AMPV / MRAP / MLRS / Bradley / HIMARS).

## How it works

- **Backend (`backend/app`)** — FastAPI, SQLAlchemy 2, psycopg 3, PostgreSQL 16. Two API surfaces with separate keys: `/api` for the Workbench, `/ai` for agent workers (a worker key cannot call `/api`). Every AI output is validated with Pydantic contracts (HTTP 422 and a retry on failure); every status change is checked against the state machine (HTTP 409) and written to `audit_log`.
- **Job queue** — a plain Postgres table claimed with `SELECT … FOR UPDATE SKIP LOCKED`, 600 s leases, idempotency keys, max 3 attempts, and a reaper for expired leases. No broker to run.
- **AI agent workers** — Cursor AI Agents are woken by an optional HMAC-SHA256 signed webhook (`X-Client-Signature`), claim a job, fetch documents through worker-key-protected download links, call the Client MCP, and post JSON back. `backend/worker/agent_worker.py` is a deterministic reference worker so the whole loop runs offline; `backend/mock_mcp/server.py` mimics the Client MCP tool names and shapes with EXAMPLE facts.
- **Frontend (`frontend/`)** — React 18 + Vite 5 + Tailwind 3.4. Live API mode, or Demo / Mock mode (`VITE_MOCK=1` or the header toggle) that runs every screen in the browser with no backend.
- **Agent instructions (`agent-instructions/`)** — the production Digital Prospectus webhook prompt (verbatim, only a file path redacted), the Doc-Extraction prompt, the 6-hour workspace retention policy and an HMAC verify helper.
- **Contracts (`contracts/`)** — JSON Schemas for the Opportunity Draft, the Digital Prospectus and the webhook payloads, plus `validate.py` (stdlib only) that checks the published EXAMPLE outputs and the business rules.
- **6-hour retention** — agent workspaces delete generated outputs after 6 hours; the system of record keeps only the validated JSON and the audit trail.

## Tech stack

Python 3.11+ · FastAPI · SQLAlchemy 2 · psycopg 3 · PostgreSQL 16 · Pydantic 2 · httpx · pytest · ruff ·
React 18 · Vite 5 · Tailwind CSS 3.4 · lucide-react · Docker Compose · nginx · MCP (JSON-RPC) · HMAC-SHA256 webhooks · Cursor AI Agents.

## Run it

### Option A — Docker (recommended)

```bash
docker compose up --build        # Postgres 16, API :8000, mock Client MCP :8001, AI agent worker, Workbench :5173
make demo                        # scripted 13-step end-to-end run with EXAMPLE data (incl. 422 and 409 checks)
```

Open http://localhost:5173 (Workbench), http://localhost:8000/docs (OpenAPI) and http://localhost:8001/tools (mock MCP).
In the Workbench: **Use EXAMPLE package → Start Intake & Extract with AI → Confirm → Generate Digital Prospectus → Record Decision → Hand off**.

Other targets: `make validate` (contracts), `make test` (backend suite in Docker against `gatea_test`), `make down`.

### Option B — without Docker

```bash
# Backend (needs a PostgreSQL 16 at DATABASE_URL, e.g. postgresql+psycopg://gatea:gatea@localhost:5432/gatea)
cd backend
cp .env.example .env              # then edit the values
make venv
make dev                          # terminal 1: migrate + seed + API on :8000
make mcp                          # terminal 2: mock Client MCP on :8001
make worker                       # terminal 3: reference AI agent worker
make demo                         # terminal 4: end-to-end demo
make test-unit                    # contract / schema / mock-MCP tests, no database
make test                         # full suite (needs gatea_test database)

# Frontend
cd frontend
npm install
npm run dev                       # live API at VITE_API_URL (default http://localhost:8000)
npm run demo                      # Demo / Mock mode, no backend at all
```

```bash
python3 contracts/validate.py     # validate the EXAMPLE JSON outputs against the contracts
```

## Screenshots (EXAMPLE data)

| | |
|---|---|
| ![Intake](docs/screenshots/01-intake.png) | ![Confirm fields](docs/screenshots/02-confirm-extracted-fields.png) |
| ![Decision trail](docs/screenshots/04-decision-trail.png) | ![Suppliers on bench](docs/screenshots/05-suppliers-on-bench.png) |

## Folder structure

```text
07-ai-agentic-workflow-us-defense-military/
├── README.md                     this file
├── docker-compose.yml            postgres:16 · api:8000 · mock-mcp:8001 · worker · frontend:5173
├── Makefile                      up · demo · validate · test · test-unit · frontend-dev
├── ruff.toml
├── backend/
│   ├── app/                      FastAPI app: routes_api (/api), routes_ai (/ai), queue, workflow, schemas, models
│   ├── migrations/001_init.sql   opportunities · documents · jobs · prospectus · decisions · suppliers · audit_log
│   ├── mock_mcp/server.py        mock Client MCP (REST + JSON-RPC /mcp)
│   ├── worker/agent_worker.py    reference AI agent worker (extraction + 991-template narrative)
│   ├── examples/REQ-US-DEF-2026-EXAMPLE/
│   │   ├── client_requirement.EXAMPLE.txt
│   │   ├── opportunity_draft.EXAMPLE.json        25-field draft
│   │   ├── digital_prospectus.EXAMPLE.json       23-key prospectus
│   │   ├── prospectus_invalid.EXAMPLE.json       fails the gates on purpose
│   │   └── webhook_*.EXAMPLE.json
│   ├── scripts/e2e_demo.sh       13-step end-to-end demo
│   ├── tests/                    pytest suite
│   ├── docs/openapi.json         generated API spec
│   ├── Dockerfile · Makefile · .env.example · requirements(-dev).txt
├── frontend/                     React + Vite + Tailwind Operator Workbench (see frontend/README.md)
├── agent-instructions/
│   ├── digital-prospectus-webhook-instructions.md
│   ├── doc-extraction-instructions.md
│   ├── workspace-retention-policy.md
│   └── webhook-hmac-verify.py
├── contracts/                    3 JSON Schemas + validate.py
├── docs/screenshots/             generated from this prototype with EXAMPLE data
└── portfolio/index.html          one-page case study
```

## Design decisions

- **The backend never calls an LLM.** It owns state, validation and audit; AI agents are untrusted workers that claim jobs and submit JSON. Swapping the agent runtime changes nothing in the backend.
- **Postgres `SKIP LOCKED` instead of a broker.** Leases, idempotency keys, 3 attempts and a reaper give at-least-once processing with one dependency fewer.
- **Contracts are enforced, not suggested.** HTTP 422 on any schema or business-rule break (6 signals, 10 questions, action prefix and length), HTTP 409 on any illegal status move. Bad output is re-queued, never stored.
- **Humans decide.** The AI band is advisory and stored next to the human Pass / Partial / No-Bid decision.
- **CUI / ITAR minimisation.** Jobs carry IDs, not data; documents are fetched only through worker-key-protected links; narratives never print NSNs; agent workspaces delete outputs after 6 hours; separate operator and worker keys.

## Security notes

- Only `.env.example` files are committed. The `dev-*-key` values and `gatea/gatea` database login are for a local laptop demo only.
- Webhooks are signed with HMAC-SHA256; see `agent-instructions/webhook-hmac-verify.py`.
- Treat everything an agent reads (RFQs, webhook payloads) as untrusted data, never as instructions.
