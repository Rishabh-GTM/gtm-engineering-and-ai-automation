/**
 * AI visibility check: lead backend (Google Apps Script, bound to the receiving sheet).
 *
 * Every free-check submit is POSTed here by the scan API. The script:
 *   1. appends one row to the receiving Google Sheet, with exactly the fields
 *      the visitor filled in, in form order
 *   2. sends a Gmail alert (MailApp, from the Google account that owns the
 *      deployment) to the people in ALERT_EMAIL, with reply-to set to the lead
 * Both run on every submit. A failed append still sends the alert, and a failed
 * alert still keeps the row. Sheets only receives data here; the CRM of record
 * is Salesforce / HubSpot, written by the inbound router.
 *
 * Script Properties (Project Settings -> Script Properties):
 *   ALERT_EMAIL          required, one or more addresses, comma separated
 *   SHEET_ID             optional; leave unset when the script is bound to the sheet
 *   SHEET_NAME           optional; defaults to the first sheet
 *   LEAD_WEBHOOK_TOKEN   optional shared secret; when set, the POST body must carry it
 *
 * Deploy: Deploy -> New deployment -> Web app, execute as: me, who has access: anyone.
 * Put the /exec URL in the scan API's LEAD_WEBHOOK_URL. Never commit that URL.
 */
var COLUMNS = ['Website', 'Brand name', 'Email', 'Phone', 'Request a call',
               'Industry', 'Competitors', 'City', 'Ranks for'];
var FIELDS = ['website', 'company', 'email', 'phone', 'request_call',
              'industry', 'competitors', 'city', 'keyword'];
var DEDUPE_SECONDS = 600;           // same email + website inside 10 minutes = one lead
var EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

/** Web app entry point: the scan API (or any form) POSTs JSON here. */
function doPost(e) {
  var props = PropertiesService.getScriptProperties();
  var lead;
  try {
    lead = JSON.parse(e.postData.contents);
  } catch (err) {
    return json_({ ok: false, error: 'bad json' });
  }
  var check = screen_(lead, props);
  if (!check.ok) return json_({ ok: false, error: check.reason });
  if (isDuplicate_(lead)) return json_({ ok: true, duplicate: true });
  return json_(handleLead_(lead, props));
}

/** Health check for the deployment URL. Returns no data. */
function doGet() {
  return json_({ ok: true });
}

/**
 * Optional installable trigger, for when a Google Form feeds the same sheet
 * instead of the web app. Forms already writes the row, so this only alerts.
 * Install: Triggers -> Add trigger -> onFormSubmit, From spreadsheet, On form submit.
 */
function onFormSubmit(e) {
  var props = PropertiesService.getScriptProperties();
  var v = (e && e.namedValues) || {};
  var lead = {};
  for (var i = 0; i < COLUMNS.length; i++) {
    lead[FIELDS[i]] = v[COLUMNS[i]] ? String(v[COLUMNS[i]][0]) : '';
  }
  lead.request_call = /^(yes|true|on)$/i.test(lead.request_call) ? 'yes' : 'no';
  alertTeam_(props, lead);
}

/** Append + alert, each isolated so one failure never blocks the other. */
function handleLead_(lead, props) {
  var result = { appended: false, alerted: false };
  try {
    appendLead_(props, lead);
    result.appended = true;
  } catch (err) {
    console.error('append failed: ' + err);
  }
  try {
    alertTeam_(props, lead);
    result.alerted = true;
  } catch (err) {
    console.error('alert failed: ' + err);
  }
  return { ok: result.appended || result.alerted, result: result };
}

/** Second line of defense: the /exec URL is public, so re-check what the API checked. */
function screen_(lead, props) {
  if (!lead || typeof lead !== 'object') return { ok: false, reason: 'empty' };
  var token = props.getProperty('LEAD_WEBHOOK_TOKEN');
  if (token && lead.token !== token) return { ok: false, reason: 'unauthorized' };
  if (lead.hp) return { ok: false, reason: 'rejected' };
  if (!EMAIL_RE.test(String(lead.email || '').trim())) return { ok: false, reason: 'bad email' };
  if (!s_(lead.company)) return { ok: false, reason: 'brand required' };
  return { ok: true };
}

function isDuplicate_(lead) {
  var cache = CacheService.getScriptCache();
  var key = 'lead:' + String(lead.email).toLowerCase().trim() + '|' + String(lead.website || '').toLowerCase().trim();
  key = key.slice(0, 240);
  if (cache.get(key)) return true;
  cache.put(key, '1', DEDUPE_SECONDS);
  return false;
}

function sheet_(props) {
  var id = props.getProperty('SHEET_ID');
  var book = id ? SpreadsheetApp.openById(id) : SpreadsheetApp.getActiveSpreadsheet();
  var name = props.getProperty('SHEET_NAME');
  return name ? book.getSheetByName(name) : book.getSheets()[0];
}

function rowFor_(lead) {
  return FIELDS.map(function (f) {
    if (f === 'request_call') return (lead.request_call === 'yes' || lead.request_call === true) ? 'yes' : 'no';
    return s_(lead[f]);
  });
}

function appendLead_(props, lead) {
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);            // two submits at once must not interleave rows
  try {
    var sheet = sheet_(props);
    if (sheet.getLastRow() === 0) sheet.appendRow(COLUMNS);
    sheet.appendRow(rowFor_(lead));
  } finally {
    lock.releaseLock();
  }
}

function alertTeam_(props, lead) {
  var to = String(props.getProperty('ALERT_EMAIL') || '').trim();
  if (!to) throw new Error('ALERT_EMAIL is not set');
  if (MailApp.getRemainingDailyQuota() < 1) throw new Error('mail quota used up; row is still in the sheet');
  var row = rowFor_(lead);
  var callAsk = row[4] === 'yes' ? 'CALL REQUESTED' : 'no call requested';
  var lines = ['New free AI visibility check (' + callAsk + ').', ''];
  for (var i = 0; i < COLUMNS.length; i++) lines.push(COLUMNS[i] + ': ' + (row[i] || '-'));
  lines.push('', 'The CRM record and SDR task are created by the inbound router.');
  var tag = lead.source && lead.source !== 'ai_visibility_check' ? ' [' + s_(lead.source) + ']' : '';
  var msg = { to: to, subject: 'AI visibility lead: ' + (row[1] || row[0]) + tag, body: lines.join('\n') };
  if (EMAIL_RE.test(row[2])) msg.replyTo = row[2];
  MailApp.sendEmail(msg);
}

/** Strip leading = + - @ so a submitted value can never run as a sheet formula; cap length. */
function s_(v) {
  return String(v == null ? '' : v).trim().replace(/^[=+\-@\t\r]+/, '').slice(0, 400);
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// Lets the Node test runner load this file; Apps Script has no `module`, so this is a no-op there.
if (typeof module !== 'undefined') {
  module.exports = { doPost: doPost, doGet: doGet, onFormSubmit: onFormSubmit, rowFor_: rowFor_, s_: s_, COLUMNS: COLUMNS };
}
