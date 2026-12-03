# Zapier recipes

Where a source tool had a native Zapier trigger but no clean webhook, I used Zapier as the capture layer and sent everything to the same router endpoint, so both n8n and Zapier signals were scored and routed in one place.

## Zap 1: Source event → signal router
1. **Trigger:** the source app's native trigger (new form entry, new CRM activity, new email click, new job post in a monitored feed).
2. **Formatter:** map fields to `type`, `domain`, `company_name`, `state`, `detail`.
3. **Code by Zapier (JavaScript):** build the JSON body and sign it.
   ```js
   const crypto = require('crypto');
   const body = JSON.stringify({
     id: `zapier:${inputData.type}:${inputData.domain}:${inputData.event_id}`,
     signal: inputData.type, domain: inputData.domain,
     company_name: inputData.company_name, state: inputData.state,
     detail: { source_app: inputData.source_app }
   });
   const sig = crypto.createHmac('sha256', inputData.secret).update(body).digest('hex');
   output = { body, sig };
   ```
4. **Webhooks by Zapier → Custom Request:** `POST {ROUTER_URL}/webhooks/signal` with headers `x-signature: {{sig}}`, `x-source: zapier`, `content-type: application/json`, and data `{{body}}`.

## Zap 2: First touch → stop the SLA clock
1. **Trigger:** sequencer "email sent" / "LinkedIn message sent" or CRM "call logged".
2. Same signing step, then `POST {ROUTER_URL}/webhooks/touch` with `{ "domain": ... }`.

The secret lives in Zapier's storage or environment, never in the Zap's visible fields.
