# How you could deploy it

This repo runs locally out of the box and is not deployed anywhere. `api/railway.json` and `web/console/vercel.json` are optional references if you want to host it yourself. Railway, Vercel and Supabase are examples; any Node host, static host and Postgres work.

## 1. Run locally (default)
```
cd api && npm install && npm start
```
Mock agents, local database (`api/data/local-db.json`), mock contact data. Nothing else to install or sign up for.

## 2. Use your own database: Supabase or any Postgres
1. Create a project (Supabase, or any Postgres exposed through PostgREST).
2. Run `api/db/supabase/migrations/001_init.sql` in its SQL editor (or `psql -f`).
3. In `api/.env` set `DB_PROVIDER=supabase`, `SUPABASE_URL=...` and a key: `SUPABASE_SERVICE_KEY` (server only, recommended) or `SUPABASE_ANON_KEY` plus your own row-level-security policies.
4. Restart. The startup line shows `storage: supabase`.

The local file schema is `api/db/local/schema.json`; both use the same two tables, `requests` and `results`.

## 3. Connect your own agents
1. Create one webhook trigger per agent and put its URL and key in `.env` (`SUPPLIER_QUALIFICATION_URL` / `_KEY`, and so on).
2. Set `WEBHOOK_ALLOWED_HOST` to the host those URLs use. Keys are only ever sent there, over https.
3. Set `WEBHOOK_MODE=live` and set a real `APP_PASSWORD`.

## 4. Pick a prospecting tool
Set `CONTACT_PROVIDER` to `mock` (default), `snovio` (working, needs its credentials), or implement `apollo`, `zoominfo`, `clay` or your own, see `api/lib/providers/contact-data/README.md`.

## 5. Optional: host it
| Part | Example host | Config |
|---|---|---|
| `api/` | Railway or any Node host | `railway.json`, env vars from `.env.example`, `HOST=0.0.0.0` |
| `web/console` | Vercel or any static host | `vercel.json`, `VITE_API_MODE=live`, `VITE_API_BASE_URL=<your API URL>` |
| `web/operator-ui` | served by the API | none |
| Sheet bridge (optional) | Apps Script web app | shared secret in `APPS_SCRIPT_SECRET`, `SHEET_MODE=appsscript` |

Keep secrets in the host's environment settings, never in the repo.
