# Apps Script backend: setup and operations

The lead backend is a Google Apps Script bound to the receiving Google Sheet, deployed as a web app. The scan API POSTs each free-check submit to it. It writes the row and sends the Gmail alert from the Google account that owns the deployment. No paid service is involved.

## 1. Create the sheet and the script
1. Create a Google Sheet for incoming leads. Leave the first tab empty. The script writes the header row on the first submit:
   `Website | Brand name | Email | Phone | Request a call | Industry | Competitors | City | Ranks for`
2. In the sheet, open **Extensions → Apps Script**. This creates a script bound to that sheet, so no sheet ID is needed.
3. Replace `Code.gs` with `apps-script/lead-webhook.gs`.
4. In **Project Settings**, tick "Show appsscript.json" and paste `apps-script/appsscript.json`. It pins the V8 runtime and the two scopes the script needs (Sheets, send mail).

## 2. Script Properties
In **Project Settings → Script Properties**, add:

| Property | Required | Value |
|---|---|---|
| `ALERT_EMAIL` | yes | Who gets the alert. Comma-separate several addresses |
| `LEAD_WEBHOOK_TOKEN` | recommended | A long random string. The scan API sends the same value in `LEAD_WEBHOOK_TOKEN` |
| `SHEET_ID` | no | Only if the script is standalone instead of bound to the sheet |
| `SHEET_NAME` | no | A tab name, if leads should not land on the first tab |

Addresses and IDs live in Script Properties, never in code, so the script can go in a public repo as is.

## 3. Deploy as a web app
1. **Deploy → New deployment → Web app**.
2. Execute as: **Me**. Who has access: **Anyone**. The scan API calls it server to server with no Google login.
3. Authorize once. Google asks for Sheets and "send email as you". That is the Gmail account the alerts come from.
4. Copy the `/exec` URL into the scan API's `LEAD_WEBHOOK_URL` (local `.env` or the host's env settings). Never commit it.
5. After editing the script, use **Manage deployments → Edit → New version**. The `/exec` URL stays the same.

## 4. Verify
- `GET <exec URL>` returns `{"ok":true}`.
- Submit the free-check form once with a test brand. You should see one new row in the sheet and one alert email whose subject is `AI visibility lead: <brand>`. Delete the test row afterwards.
- **Executions** in the Apps Script editor shows each run and any `append failed` / `alert failed` log line.

## Optional: Google Form instead of the web app
If a Google Form feeds the same sheet, Forms writes the row itself. Add an installable trigger (**Triggers → Add trigger → `onFormSubmit` → From spreadsheet → On form submit**) and the same alert goes out. Form question titles must match the column names.

## Limits to know
- MailApp has a daily recipient quota per Google account. The script checks the remaining quota. When it runs out, the row is still written and the failure is logged.
- Apps Script web apps cannot read request headers, so the shared token travels in the JSON body.
- The script lock serializes concurrent appends, so two submits at the same second never interleave.
