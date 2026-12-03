# Outbound & CRM Automation

The sales-engagement layer of my GTM stack: approved lists go into **Instantly** (email) and **HeyReach** (LinkedIn) only after passing compliance gates. Replies come back through webhooks and **Apps Script**, get classified, and are logged against one record per prospect in **Salesforce / HubSpot**, with a drafted response waiting for human approval. SMS is opt-in only on **Twilio**.

> No data is included. This folder holds the code, configs and method only.

```mermaid
flowchart LR
  L[Approved list<br/>from signal router] --> G{Compliance gates<br/>US · suppression · verified<br/>human approval}
  G -- refused + reasons --> X[(refused.csv)]
  G -- email --> I[Instantly campaign<br/>recipient-local window<br/>per-mailbox caps]
  G -- linkedin --> H[HeyReach campaign<br/>paced invites]
  OPT[Opt-in form] --> SMS[Twilio SMS<br/>YES / STOP / HELP]
  I -- reply / unsubscribe webhook --> RR[Reply router]
  H -- message webhook --> RR
  GM[Gmail / Outlook<br/>Apps Script logger] --> RR
  RR -- opt-out --> SUP[(Suppression list<br/>all channels)]
  RR -- positive / other --> D[Drafted reply<br/>waits for approval]
  RR --> CRM[(Salesforce / HubSpot<br/>one record per prospect)]
  D --> CRM
  SMS --> CRM
```

## What it does
- **Gates every lead before it is enqueued.** US-only, suppression list, verified email and a named human approver per list. Refusals are written out with their reasons, so the gap is visible instead of silent.
- **Checks content before a sequence goes live.** Opt-out line, postal address, link count, link domain matching the sending domain, and no deceptive subject prefixes.
- **Sends inside the recipient's window.** Weekdays 9 to 5 in the prospect's own US time zone, spread across mailboxes under a daily cap.
- **Loads campaigns over the APIs.** Instantly `POST /api/v2/leads`, HeyReach `POST /campaign/AddLeadsToCampaignV2` in batches of 100.
- **Routes replies.** Opt-outs suppress across every channel at once. Out-of-office pauses. Positive and other replies become a CRM note or task with a drafted answer that a person approves.
- **Logs touches automatically.** An Apps Script logger pushes labelled Gmail replies to the CRM webhook every 10 minutes, HMAC-signed.
- **Runs SMS opt-in first.** A Twilio webhook handles YES/STOP/HELP, validates Twilio's signature and records consent.
- **Pre-flights deliverability.** SPF, DKIM, DMARC and MX checks, plus signature hygiene.

## How it works
| Piece | File |
|---|---|
| Guardrail config | `config/outbound.yaml` |
| Compliance gates, send window, mailbox caps, suppression | `src/outbound/compliance.py`, `timezones.py` |
| Campaign loaders | `src/outbound/instantly.py`, `heyreach.py`, `enqueue.py` |
| Reply router (FastAPI) | `src/outbound/replies.py` → `/hooks/instantly`, `/hooks/heyreach` |
| CRM touch logging | `src/outbound/crm_log.py` (HubSpot notes / Salesforce Tasks) |
| Opt-in SMS (FastAPI + Twilio) | `src/outbound/sms_optin.py` → `/sms/inbound` |
| Deliverability pre-flight | `src/outbound/deliverability.py` |
| Gmail reply logger | `apps-script/reply-logger.gs` |
| Policy | [docs/compliance.md](docs/compliance.md) |

## Tech stack
Instantly API v2 · HeyReach API · Twilio Messaging · Google Apps Script (Gmail) · Gmail / Outlook · Python 3.10+ · FastAPI · httpx · dnspython · Salesforce REST · HubSpot CRM v3 · Snov.io (verifier upstream) · USPS print-and-mail (proof gate)

## Run it
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && pip install -e .
cp .env.example .env

# Dry run: gate a list and see what would be refused, and why
python -m outbound.enqueue --list approved.csv --approved-by "<reviewer>" --dry-run

# Reply router and SMS webhook
uvicorn outbound.replies:app --port 8090
uvicorn outbound.sms_optin:app --port 8091

pytest -q
```
Apps Script: create a project on the sending mailbox, paste `apps-script/reply-logger.gs` and `appsscript.json`, set the two script properties, then run `install()` once.

## Folder structure
```
03-outbound-crm-automation/
├── apps-script/   # Google Apps Script code
│   ├── appsscript.json
│   └── reply-logger.gs
├── config/        # YAML and list configs, no data
│   └── outbound.yaml
├── docs/          # method and policy docs
│   └── compliance.md
├── src/           # source code
│   └── outbound/
│       ├── __init__.py
│       ├── compliance.py
│       ├── crm_log.py
│       ├── deliverability.py
│       ├── enqueue.py
│       ├── heyreach.py
│       ├── instantly.py
│       ├── replies.py
│       ├── sms_optin.py
│       └── timezones.py
├── tests/         # pytest suite
│   └── test_compliance.py
├── .env.example
├── pyproject.toml
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

## Design decisions
- **Gates in code, not in a checklist.** A refused lead cannot be sent by accident, and the reason is recorded.
- **Recipient-local send windows.** A national US list spans four main time zones. A sender-time window would email the West Coast at dawn.
- **Opt-out wins everywhere.** One STOP or unsubscribe suppresses email, LinkedIn and SMS together.
- **Humans approve lists and replies.** Agents and automations draft. A person decides what goes out.
- **One record per prospect.** Channel tools export into the CRM and never write into each other, so stage, owner, next step and last touch live in one place.
- **Pause on bad placement.** When a seed test landed in spam, I paused the campaign, diagnosed it (domain alignment, signature links and images) and fixed it before any prospect received an email.
