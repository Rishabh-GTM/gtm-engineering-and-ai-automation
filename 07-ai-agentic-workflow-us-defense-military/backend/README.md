# Gate A workflow engine (backend)

FastAPI + PostgreSQL 16 workflow engine for the AI agentic Gate A flow. It owns state, validation, the job queue and the
audit trail. It never calls an LLM: Cursor AI Agents (or `worker/agent_worker.py`) claim jobs and submit JSON.

| Path | What |
|---|---|
| `app/routes_api.py` | `/api` for the Operator Workbench (`X-API-Key` = operator key, `X-User` = actor) |
| `app/routes_ai.py` | `/ai` for AI agent workers (worker key): claim, heartbeat, result, fail, document download |
| `app/queue.py` | Postgres `FOR UPDATE SKIP LOCKED` queue: leases, idempotency keys, 3 attempts, reaper, HMAC wake-up webhook |
| `app/workflow.py` | status machine (HTTP 409 on illegal moves) + audit log |
| `app/schemas.py` | Pydantic contracts: 25-field Opportunity Draft, 23-key Digital Prospectus (HTTP 422) |
| `mock_mcp/server.py` | mock Client MCP: `get_opportunity_nsn_pairs`, `build_digital_prospectus`, `get_prospectus_job`, `save_prospectus_narrative` |
| `worker/agent_worker.py` | deterministic reference AI agent worker for offline demos and tests |
| `examples/` | EXAMPLE input package and the expected JSON outputs |
| `scripts/e2e_demo.sh` | 13-step end-to-end demo (`make demo`) |
| `docs/openapi.json` | generated OpenAPI spec (live at `/docs`) |

Quick start without Docker (PostgreSQL 16 reachable at `DATABASE_URL`):

```bash
cp .env.example .env && make venv
make dev      # :8000   (migrate + seed EXAMPLE suppliers and opportunities)
make mcp      # :8001
make worker
make demo
make test     # TEST_DATABASE_URL defaults to .../gatea_test; Postgres tests are skipped if it is unreachable
make lint
```

Main endpoints: `GET|POST /api/opportunities`, `GET /api/opportunities/{id}`, `POST …/documents`, `POST …/extract`,
`PUT …/draft`, `POST …/confirm`, `POST …/prospectus`, `POST …/decision`, `POST …/handoff`, `POST …/reopen`, `GET /api/queue`,
`GET /api/jobs/{id}`, `GET|POST /api/suppliers`, `GET /api/audit`, `GET /api/meta/statuses`; workers: `POST /ai/jobs/claim`,
`GET /ai/jobs/{id}`, `POST /ai/jobs/{id}/heartbeat`, `POST /ai/jobs/{id}/result`, `POST /ai/jobs/{id}/fail`,
`GET /ai/documents/{id}/download`.
