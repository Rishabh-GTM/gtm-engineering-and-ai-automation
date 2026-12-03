# Inbound SDR router agent

**Role.** Speed-to-lead for hand-raisers. Every inbound website form and free AI visibility check lead goes straight to the SDR.

**Flow.**
1. Lead lands (website form or the free AI visibility check) and is captured before anything else runs.
2. Upsert into Salesforce / HubSpot keyed on email and company domain.
3. Assign the SDR for the territory (existing owner wins), with the inbound SLA, the shortest in the system.
4. Alert the SDR with the lead details and whether a call was requested.
5. If no first touch by the due time, escalate to the lead for reassignment.

**Rules.** Never replies to the lead itself. Drafts are for the SDR to send. Never drops a lead because a field is missing.

**Code.** [04-ai-visibility-check](../../../04-ai-visibility-check/) (form, spam guard, Sheet + Gmail capture) and [01-signal-based-list-building](../../../01-signal-based-list-building/) (`/webhooks/inbound`, routing and SLA).
