# AI Agents and Skills

How I ran GTM with a team of AI agents: one coordinator, one owner per job, hard approval gates, credit caps, and saved skills and routines that make the system improve every week. Claude Code handled local coding and SEO edits.

> No data is included. This folder holds the structure, rules, skills and guardrail code only.

```mermaid
flowchart TD
    R[Me<br/>briefs, ICP, caps, approvals] --> COS[Chief of Staff<br/>routes each ask to one owner]
    COS --> LE[Lead engine<br/>Prospecting · GTM & Data · Site Research]
    COS --> OB[Outbound<br/>Email · LinkedIn · SMS · Direct mail]
    COS --> RO[Revenue ops<br/>CRM · Inbound SDR router · Dashboard]
    COS --> SEO[SEO / web<br/>SEO · Content · Web Dev · AI Visibility]
    COS --> RS[Research<br/>competitor + market-signal watchers]
    LE -- clean CSV exports --> OB
    LE -- scored accounts --> RO
    OB -- every touch --> RO
    OB -.-> G{{Approval gate<br/>explicit yes in owner's chat}}
    SEO -.-> G
    G --> X[External action<br/>send · post · load · buy · merge]
    X --> V[Verify live<br/>URL / API read-back]
    COS --> L[Self-improvement loop<br/>weekdays 5pm]
    L -- skills, rules, routines --> COS
    CC[Claude Code on Mac<br/>repo edits + local MCP] --> SEO
```

## What it does

- **Splits GTM into owned jobs.** Each agent owns one job (capture, enrichment, email, LinkedIn, CRM, inbound routing, dashboard). Hand-offs happen through files and exports. See [agents/roster.md](agents/roster.md).
- **Makes risky actions safe by default.** Sends, posts, list loads, CRM bulk writes and purchases need an explicit yes from me in the owning agent's chat. Enrichment runs stop at an agreed credit cap.
- **Refuses to make things up.** Missing values stay blank. Numbers in reports must trace back to a source. Research answers need an evidence URL or the literal `unknown`.
- **Gets better on its own.** A weekday self-improvement routine reviews corrections and misses, then saves rules, skills and routine changes.
- **Uses saved skills** for recurring work: finding a company's domain, turning browser clicks into API scripts, weekly SEO / AI-search briefs.

## How it works

| Piece | Where | What it does |
|---|---|---|
| Roster and rules | `agents/` | Who owns what, and the 10 rules every agent runs under |
| Agent profiles | `agents/profiles/` | Prospecting, GTM & Data, outbound, CRM, inbound SDR router |
| Guardrail code | `src/agent_guardrails/` | `ApprovalGate`, `CreditLedger`, evidence checks |
| Routines | `routines/` | 15-minute scrape-batch monitor, weekday self-improvement loop |
| Skills | `skills/` | Reusable step-by-step playbooks agents load on demand |
| Claude Code | `claude-code/` | How I set up and used Claude Code, `CLAUDE.md` template, MCP config |

**Approval gate.** An approval is accepted only if it comes from the owner, in the owning channel, and is an explicit yes. A relayed "they said yes" is rejected. One approval covers one action and expires after a day.

**Credit ledger.** Each run has a cap. Spend is written to disk on every call, so a crash or restart cannot reset the counter and overspend.

**Evidence checks.** `check_numbers_grounded` lists any number in a report that no source contains. `validate_research_json` enforces the output contract I used for Claygent-style research prompts: fixed JSON keys plus an `evidence_url`, or `unknown`.

## Tech stack

Grok Bot agents, Claude Code (Mac) with the BrandWell Visibility plugin and the CodoSEO MCP, Cursor, Clay, Python 3.10+, pytest, cron-style routines.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

```python
from agent_guardrails import ApprovalGate, CreditLedger

gate = ApprovalGate(owner="me", owning_channel="email-agent")
gate.record("campaign-42", "me", "email-agent", "yes, send it")
gate.require("load_list_to_campaign", "campaign-42")   # raises ApprovalRequired without the yes

ledger = CreditLedger("ledger.json", run_id="enrich-batch-7", cap=200)
ledger.spend(1, "person match")                          # raises CapReached at the cap
```

## Folder structure
```
05-ai-agents-and-skills/
├── agents/        # roster, rules and agent job descriptions
│   ├── profiles/
│   │   ├── crm.md
│   │   ├── gtm-data.md
│   │   ├── inbound-sdr-router.md
│   │   ├── outbound.md
│   │   └── prospecting.md
│   ├── guardrails.md
│   └── roster.md
├── claude-code/   # how I used Claude Code, CLAUDE.md template, MCP config
│   ├── .mcp.json.example
│   ├── CLAUDE.md
│   └── README.md
├── routines/      # scheduled agent routines
│   ├── lead-scrape-batch-monitor.yaml
│   └── self-improvement-loop.yaml
├── skills/        # saved playbooks agents load on demand
│   ├── company-domain-finder/
│   │   └── SKILL.md
│   ├── gui-capture-to-api-script/
│   │   └── SKILL.md
│   ├── recursive-self-improvement/
│   │   └── SKILL.md
│   └── weekly-seo-update-brief/
│       └── SKILL.md
├── src/           # source code
│   └── agent_guardrails/
│       ├── __init__.py
│       ├── approval.py
│       ├── budget.py
│       └── evidence.py
├── tests/         # pytest suite
│   └── test_guardrails.py
├── .env.example
├── pyproject.toml
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

## Design decisions

- **One owner per job.** Two agents that could both send email will eventually double-send. The roster removes the overlap.
- **Approval in the owner's channel, not relayed.** Relayed approvals were the easiest way for a wrong action to slip through. Making the gate strict cost a few seconds per action.
- **Exports over cross-writes.** Only the CRM agent writes to the CRM. Everyone else hands over files, which keeps one source of truth and makes every change traceable.
- **Caps before spend.** Credits on data tools burn quickly. Agreeing the cap before the run, and persisting the ledger, made spend predictable.
- **Blank beats invented.** A blank cell costs a lookup. A made-up email or stat costs trust and deliverability.
- **Routines stay quiet.** Monitors report state changes only and delete themselves when the job is done.
- **Claude Code edits, people deploy.** Local agent edits went through review and a separate deploy step.
