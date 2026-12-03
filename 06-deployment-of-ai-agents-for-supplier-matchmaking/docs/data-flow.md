# Data flow

1. **Submit**: form is validated server-side; a case id and request id are created.
2. **Log**: a row is appended to the Requests table (local DB, Supabase, or the optional sheet) (`request_id, case_id, agent_code, submitted_at, submitted_by, inputs_json, parent_request_id, status`).
3. **Send**: the API posts the request to that agent's webhook (https, allow-listed host, key from env, 8 s timeout, one retry path in the UI).
4. **Run**: the agent works and writes one row to the Results table (`request_id, agent_code, status, outcome, summary, next_step, needs_approval, approval_state, output_link, error_message, updated_at, sub_agent_steps`).
5. **Poll**: the API reads results every few seconds and updates the timeline; sub-agent steps appear under #2.
6. **Approve**: a human approves in the app; the next step unlocks. Approvals and every event are written to the audit log.
7. **Files**: agent file names are turned into `/files/<name>` links; only allow-listed extensions are served.

Statuses: `queued → running → done | needs approval | error`.
