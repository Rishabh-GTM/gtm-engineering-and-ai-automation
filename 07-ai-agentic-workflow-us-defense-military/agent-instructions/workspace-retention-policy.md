# Workspace Retention Agent — 6-hour cleanup policy

**Purpose:** keep CUI / ITAR-adjacent working files from piling up on the AI agents' shared workspace.
Prospectus outputs are delivered to the Client (issue attachment / system of record) and then removed locally.

| Item | Rule |
|---|---|
| Trigger | Scheduled routine, **every hour** |
| Scope | Agent workspace outputs only: `digital-prospectus-*.json`, `prospectus-*.json`, per-run folders `prospectus-{id}/` (batches, manifests, timing logs) and their archives |
| Age limit | Delete when **older than 6 hours** |
| Clock | Age is measured from the **first time the routine saw the file** (recorded in a small first-seen ledger), not from the file's modified time, because workspace restores can reset mtimes |
| Verification | After each delete, re-check the path; report **only verified deletions** |
| Out of scope | Library / app copies managed by humans, source code, configuration, anything outside the output patterns |
| Never | Print file contents, upload files elsewhere, or delete a run folder whose `manifest.json` shows a huge-mode run still in progress |
| Report | One line per run: files deleted (names only), files kept and why (too young / in-progress run) |

## Routine prompt (sanitized)

```text
Every hour, list the agent workspace outputs that match the prospectus output patterns
(digital-prospectus-*.json, prospectus-*.json, prospectus-{id}/ run folders and their timestamped archives).
For each one, look up when you first saw it in the first-seen ledger; add it with the current time if it is new.
Delete every output first seen more than 6 hours ago, except a run folder whose manifest.json shows an unfinished
huge-dataset run. After deleting, confirm each path no longer exists. Do not touch Library copies, code, config or
any other file. Never open or print file contents. Report one line: verified deletions (names only) and what was
kept and why. If nothing qualified, report nothing.
```

## Why it matters
* **Data minimisation:** outputs live for hours, not weeks.
* **Auditability:** the Client keeps the system-of-record copy; the agent keeps a deletion log, not the data.
* **Cost:** a 19,764-pair huge-mode run produces ~200 MB of batch files; hourly cleanup keeps the workspace small.
