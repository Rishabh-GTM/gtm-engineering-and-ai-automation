---
name: GUI capture to API script
description: >-
  Use this when a recurring web-app task is burning tokens on repeated browser
  clicks — capture network once, then script the same APIs with saved auth.
---
# GUI capture to API script

Turn a repeated computer-use / browser chore into a cheap script. Prefer a real connector or official API when one exists; use this pattern when the work only lives in a signed-in web UI.

## When to use
- The same site flow will run again (metrics pull, status check, export, queue drain).
- One-off tasks: skip — just use the browser once.
- Sites with no usable authenticated API after a capture pass: stop and say so; do not invent endpoints.

## Steps
1. **One browser pass (read-only when possible).** Open the exact UI the human would use. Stay signed in as the right account. Prefer specialist bots that already own that login over duplicating sessions on the coordinator.
2. **Capture network.** Record Fetch/XHR (HAR or equivalent). Note method, URL, query/body keys, operation names / `doc_id`s, and auth cookie or header *names* only — never commit raw secrets into skills, memory, or git.
3. **Reverse-engineer.** Identify the minimal set of calls that return the needed fields. Ignore chrome, ads, and paywall art numbers that are not account data.
4. **Script.** Hit those endpoints directly with auth from the signed-in browser profile or an approved secret store. Print structured output (JSON/CSV). Fail loudly on login HTML or empty payloads — never invent metrics.
5. **Routine.** Once the script is stable, schedule the cheapest useful weekday cadence. Re-run GUI capture only when the script breaks (auth expiry, schema change, paywall).
6. **Blockers.** If a paywall, missing Premium, or expired session blocks capture or the script, record the blocker in memory, tell the user once, and do not re-ask after they skip — wait until they bring it back.

## Do not
- Re-click the full GUI on every run when a script would work.
- Store session cookies in shared skills or chat.
- Treat registrar or marketing UI as proof of live API or DNS behavior without verifying.
