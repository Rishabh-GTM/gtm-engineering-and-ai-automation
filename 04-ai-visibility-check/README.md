# AI Visibility Check

A **free AI visibility check** I deployed as a public lead magnet. A visitor enters a brand and website and gets a report on how likely ChatGPT, Perplexity, Gemini and Claude are to mention that brand. Every submit becomes an inbound lead **before** the scan runs. A Google Apps Script web app appends the details to a Google Sheet and sends a Gmail alert. The same lead goes to the inbound router, which creates the record in **Salesforce / HubSpot** and assigns the SDR on a speed-to-lead SLA.

I wrote the brief, the lead-capture requirements and the sheet layout. I built the scanner with an AI coding agent (Cursor cloud agent) and reviewed each iteration before it shipped. It went live as a page on a website (`/ai-visibility-check`), with the scan API served from the same origin at `/api/scan`.

> No data is included. No submissions, sheet IDs, deployment URLs or addresses are in this folder. Those live in env settings and Script Properties.

```mermaid
flowchart LR
  V[Visitor] --> F[Free AI visibility check form<br/>website · brand · email · phone<br/>call request · local-SEO fields]
  F -- POST /api/scan --> G{Spam guard<br/>honeypot · fill time · email<br/>links · rate limits}
  G -- bot / abuse --> X[400 / 429<br/>no row, no email, no scan]
  G -- ok --> API[Scan API<br/>FastAPI]
  API -- background, first --> L[leads.py]
  L -- JSON POST --> AS[Apps Script web app<br/>doPost]
  AS --> SH[(Google Sheet row<br/>receiving only)]
  AS --> GM[Gmail alert<br/>subject: AI visibility lead: brand]
  L -- HMAC POST --> IR[Inbound router<br/>/webhooks/inbound]
  IR --> CRM[(Salesforce / HubSpot<br/>contact · owner · task)]
  GM --> SDR[SDR follows up<br/>call if requested]
  CRM --> SDR
  API --> R[Public-web research<br/>+ bounded Gemini score]
  R --> REP[Report back to visitor]
```

## What it does
- **Gives away a real audit.** It scores AI visibility from public evidence: brand-collision checks, review directories (G2, Capterra, Product Hunt, Trustpilot), Reddit, roundups, comparisons, news and LinkedIn mentions. It also reads the brand's own site (title, meta, H1, JSON-LD, FAQ, sitemap) and matches the brand to Wikipedia / Wikidata entities. Google Places local rank and mobile PageSpeed are optional add-ons.
- **Captures every hand-raiser.** Website, brand name, email, phone, "request a call", industry, competitors, city and the keyword they want to rank for.
- **Lands each lead in two places at once.** A **Google Sheet row** and a **Gmail alert** to the team. I asked for both on every submit, with neither treated as the backup, so a missed email still leaves a row and a sheet error still sends the email.
- **Routes to the SDR.** Every lead is also sent, HMAC-signed, to the inbound router, which owns CRM upsert, SDR assignment and the speed-to-lead SLA (see [01-signal-based-list-building](../01-signal-based-list-building/)). A visitor who ticked "request a call" is flagged in the alert subject line and body.
- **Keeps bots out** before they cost a sheet row, an email or a model call.

## How it works
| Piece | File |
|---|---|
| Free-check page and form (single file, no build step) | `app/static/index.html` |
| Scan API, research, scoring, Gemini call | `app/main.py` |
| Spam and abuse guard | `app/spam_guard.py` |
| Lead capture to the sheet webhook and the inbound router | `app/leads.py` |
| Google Sheet row + Gmail alert backend | `apps-script/lead-webhook.gs`, `apps-script/appsscript.json` |
| Same-origin serverless entry for `/api/scan` | `api/index.py`, `vercel.json` |
| Apps Script setup and operations | `docs/apps-script-setup.md` |
| Inbound routing, SDR assignment, SLA | [01-signal-based-list-building](../01-signal-based-list-building/), `/webhooks/inbound` |

**1. Form submit.** The page validates the required fields (website, brand, email) and POSTs JSON to `/api/scan` on its own origin. It also sends a hidden honeypot field and the time since page load.

**2. Spam guard.** Cheapest checks first: honeypot, minimum fill time, email shape, link stuffing in free-text fields, then sliding-window rate limits per client IP (first `X-Forwarded-For` hop) and per email. Bots get a generic 400. Real people who hit a limit get a 429 with a retry message.

**3. Lead first.** `leads.py` runs in a background thread before the scan starts:
- It POSTs the nine fields plus the shared token to the **Apps Script web app** (`LEAD_WEBHOOK_URL`).
- It POSTs an HMAC-signed event to the **inbound router** (`INBOUND_ROUTER_URL/webhooks/inbound`).
- Each call is isolated. Neither one can fail the other or the scan.

**4. Apps Script backend (`doPost`).**
- Parses the JSON and re-runs the cheap checks (token, honeypot, email, brand), because the `/exec` URL is public.
- Suppresses repeats of the same email and website within 10 minutes using `CacheService`.
- Takes a script lock and appends one row: header on first use, then the fields in form order. `Request a call` is `yes` / `no`, and empty optional fields stay blank.
- Sends a `MailApp` alert to `ALERT_EMAIL`. It goes from the Gmail account that owns the deployment, with reply-to set to the lead so the SDR can answer in one click.
- An optional `onFormSubmit` trigger sends the same alert when a Google Form feeds the sheet instead.

**5. Scan.** Keyless HTML search across DuckDuckGo with a Bing fallback, plus homepage and sitemap reads. Python computes a base score from features, Gemini may adjust it only within a fixed band and writes the narrative, and citations are matched to real domains from the evidence.

### Spam and abuse guardrails
| Layer | Guard | Why |
|---|---|---|
| Form | Hidden honeypot field (off-screen, `tabindex=-1`, `aria-hidden`) | Form-filling bots fill every input, people never see it |
| Form | Time from page load to submit | Scripts submit in milliseconds, a person needs seconds |
| API | Email shape check, length caps on every field (Pydantic) | Junk never reaches the sheet or inbox |
| API | Link-stuffing check on free-text fields | Catches SEO spam posted into "competitors" or "industry" |
| API | Sliding-window limits per IP and per email | Caps the model calls and alerts one source can trigger |
| API | Private and loopback hosts refused for website fetches | The scanner can't be used to probe internal networks |
| Apps Script | Shared token in the body, honeypot and email re-checked | The `/exec` URL is public, so it re-checks independently |
| Apps Script | 10-minute duplicate suppression (CacheService) | A double-click or a retry makes one lead, not three |
| Apps Script | Script lock around the append | Concurrent submits never interleave rows |
| Apps Script | Leading `= + - @` stripped, values capped at 400 chars | Submitted text can never run as a sheet formula |
| Apps Script | MailApp quota check | When quota runs out, the row is still kept and the failure is logged |
| Everywhere | Keys, the `/exec` URL and addresses in env settings / Script Properties | Nothing secret ships to the browser or into git |

## Tech stack
Python 3.9+ · FastAPI · Pydantic · httpx · google-genai (Gemini) · vanilla HTML/JS · Google Apps Script (V8) · Google Sheets · Gmail (MailApp) · CacheService / LockService · Salesforce / HubSpot via the inbound router · Vercel Python runtime or Docker · pytest · Node test runner

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example app/.env        # GEMINI_API_KEY is required; lead capture keys are optional
cd app && uvicorn main:app --reload
# open http://localhost:8000
```

**Backend (Google Sheet + Gmail).** The full steps are in [docs/apps-script-setup.md](docs/apps-script-setup.md). In short:
1. Create the receiving sheet, then open **Extensions → Apps Script** and paste `apps-script/lead-webhook.gs` and `appsscript.json`.
2. In **Script Properties**, set `ALERT_EMAIL` (comma-separated for several people) and `LEAD_WEBHOOK_TOKEN`.
3. **Deploy → New deployment → Web app**, execute as **me**, access **anyone**, then authorize Sheets and send-mail.
4. Put the `/exec` URL in `LEAD_WEBHOOK_URL` and the same token in `LEAD_WEBHOOK_TOKEN` on the API side.

**Hosting.**
- **Same origin as the site (how I shipped it):** deploy this folder as a Vercel project, or add `api/` to the site's project. `vercel.json` routes `/api/*` to the FastAPI app. Set `GEMINI_API_KEY`, `LEAD_WEBHOOK_URL`, `LEAD_WEBHOOK_TOKEN`, `INBOUND_ROUTER_URL` and `WEBHOOK_SECRET` in the project's environment variables.
- **Container:** `docker build -t ai-visibility-check . && docker run -p 8000:8000 --env-file app/.env ai-visibility-check`

**Tests.** `pytest -q` runs the Python tests and, when Node is installed, the Apps Script tests. Those load the real `lead-webhook.gs` against in-memory fakes of SpreadsheetApp, MailApp, CacheService and LockService. Or run `node --test apps-script/test/lead-webhook.test.js`.

## Folder structure
```
04-ai-visibility-check/
├── api/           # serverless entry for /api/scan
│   └── index.py
├── app/           # FastAPI scan API and the free-check page
│   ├── static/
│   │   └── index.html
│   ├── leads.py
│   ├── main.py
│   └── spam_guard.py
├── apps-script/   # Google Apps Script code
│   ├── test/
│   │   └── lead-webhook.test.js
│   ├── appsscript.json
│   └── lead-webhook.gs
├── docs/          # method and policy docs
│   └── apps-script-setup.md
├── tests/         # pytest suite
│   ├── test_leads.py
│   └── test_spam_guard.py
├── .env.example
├── Dockerfile
├── pyproject.toml
├── README.md
├── requirements-dev.txt
├── requirements.txt
└── vercel.json
```

## Design decisions
- **Lead first, scan second.** The lead is worth more than the report. Capture starts before research, so a slow or failed scan never loses a hand-raiser.
- **Apps Script + Gmail instead of a paid form tool.** The requirement was no new paid service. A script bound to the sheet gave a free webhook, a row and an email in about a hundred lines, under an account we already had.
- **Sheet and email both, neither the backup.** I first framed the email as the trigger and the sheet as the fallback, then settled on both being equal. Each runs in its own try block, so either one can fail on its own.
- **Columns match the form exactly.** The sheet holds what the visitor typed, in form order, and nothing else. Anyone can read it without a legend.
- **Sheets only receives data.** The CRM of record was Salesforce / HubSpot, written by the inbound router. The sheet is a landing zone and an audit trail.
- **Same-origin API.** The page posts to `/api/scan` on its own domain, so there's no CORS setup, no exposed backend host, and keys stay server-side.
- **Deterministic score, bounded model.** Features decide the score. The model explains it and can nudge it, but it can't invent a high score from nothing.
- **Reusable backend.** The webhook only needs JSON with the same field names, so other site forms (a demo request, for example) can post to it with a `source` tag instead of building another backend.
