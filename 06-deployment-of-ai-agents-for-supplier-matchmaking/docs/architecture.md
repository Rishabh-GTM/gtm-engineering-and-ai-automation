# Architecture

```mermaid
flowchart LR
  U[Approver in browser] --> W[Web app]
  W -->|REST + SSE| A[API: Node / Express]
  A -->|cases + results| S[(Storage: local DB or Supabase)]
  A -->|webhook POST per agent| G[Agent runtime]
  G -->|result row| S
  S -->|poll| A
  A -.->|optional| B[Apps Script bridge to a Google Sheet]
  G -.->|approval needed| U
```

| Layer | Tech | Job |
|---|---|---|
| Web | React + Vite + TypeScript, plain-JS operator screens | Request forms, status timeline, approvals, file links |
| API | Node 20, Express | Auth, validation, one webhook per agent, polling, audit log |
| Bridge (optional) | Apps Script web app behind a shared secret | Use a Google Sheet as the store instead of the database |
| Data | Local database (default) or Supabase / Postgres, chosen with `DB_PROVIDER` | Cases, results, audit trail |
| Contact data | Pluggable adapter (`CONTACT_PROVIDER`): Snov.io used originally; Apollo, ZoomInfo, Clay stubs | Company, people and email lookup |
| Agents | Webhook-triggered agents with written instructions and skills | Research and preparation only |

## Pipeline
```mermaid
flowchart LR
  SQ[Supplier Qualification] --> PB[Product Book Creator] --> OF[#1 Opportunity Finder] --> AG[#2 Advisory GTM] --> ID[#3 Introduction Desk] --> DD[#4 Deal Desk]
  AG --- EM[Execution Matching]
  AG --- RM[Relationship Manager]
```
Every arrow is a human approval. A step cannot start until the earlier step is approved (enforced by the API).
