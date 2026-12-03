# Clay setup

Clay was the enrichment and signal workbench. The Python service in `src/signals` is the router behind it: Clay finds and enriches, the service scores, routes and writes to the CRM.

## Tables

| Table | Fed by | Purpose |
|---|---|---|
| **Companies** | Clean Google Maps master (slim CSV import) or the Webhook source (`push_to_clay`) | One row per account, keyed on domain |
| **People** | Find People on the Companies table | ICP contacts only: owner and C-suite through manager. Business leads, never job-seeker profiles |
| **Signals** (webhook source) | n8n / Zapier / scripts posting events | Raw signal events before they are joined to an account |

## Companies columns
| Group | Columns |
|---|---|
| Identity | `company_name`, `domain`, `state`, `vertical`, `google_rating`, `review_count` (from Maps) |
| Waterfall enrichment | headcount, LinkedIn company page, tech stack, verified work email for the ICP contact (provider waterfall, cheapest first; the coded version lives in [02-google-maps-lead-engine](../../02-google-maps-lead-engine/)) |
| Signal columns | `intent_topic_surge`, `job_change_detected`, `open_roles`, `recent_funding`, `recent_news`, `tech_stack_change` |
| Claygent research | see `claygents.md` |
| Fit inputs | `technographic_flags`, `contact_titles` |
| Out | **HTTP API** column: `POST /webhooks/clay` with the row as JSON and an `x-signature` header |

## Guardrails I ran Clay under
- **Credit cap per run**, agreed before the run, with a stop-and-ask if an estimate would pass it.
- **Plan row limits respected.** When a plan capped table imports, I kept the clean CSV on disk as the source of truth and imported a priority slice. I never left a half-imported table behind.
- **Local only.** People results living outside the target geography were tightened out before export.
- **No outreach from Clay.** Clay never sends; sequences start only after routing and approval.
