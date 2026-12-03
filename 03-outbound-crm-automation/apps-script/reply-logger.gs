/**
 * Reply logger (Google Apps Script, bound to the sending Gmail / Workspace mailbox).
 *
 * Every 10 minutes: find threads labelled "prospect-reply" that have not been
 * logged, post each reply to the CRM webhook (n8n or the reply router), then
 * label the thread "crm-logged". Replies land on the CRM record within minutes,
 * and nobody copies and pastes.
 *
 * Script properties (Project Settings -> Script properties):
 *   CRM_WEBHOOK_URL   https://<your-host>/hooks/gmail
 *   WEBHOOK_SECRET    shared HMAC secret
 */
const SOURCE_LABEL = 'prospect-reply';
const DONE_LABEL = 'crm-logged';

function logReplies() {
  const props = PropertiesService.getScriptProperties();
  const url = props.getProperty('CRM_WEBHOOK_URL');
  const secret = props.getProperty('WEBHOOK_SECRET');
  if (!url || !secret) throw new Error('Set CRM_WEBHOOK_URL and WEBHOOK_SECRET in script properties');

  const done = GmailApp.getUserLabelByName(DONE_LABEL) || GmailApp.createLabel(DONE_LABEL);
  const threads = GmailApp.search('label:' + SOURCE_LABEL + ' -label:' + DONE_LABEL, 0, 50);

  threads.forEach(function (thread) {
    const msg = thread.getMessages().pop();             // latest message in the thread
    const payload = JSON.stringify({
      channel: 'email',
      from: extractEmail_(msg.getFrom()),
      subject: msg.getSubject(),
      text: msg.getPlainBody().slice(0, 4000),
      received_at: msg.getDate().toISOString(),
      thread_id: thread.getId()
    });
    const res = UrlFetchApp.fetch(url, {
      method: 'post',
      contentType: 'application/json',
      payload: payload,
      headers: { 'x-signature': sign_(payload, secret) },
      muteHttpExceptions: true
    });
    if (res.getResponseCode() < 300) {
      thread.addLabel(done);                              // only mark logged on success
    } else {
      console.warn('CRM webhook ' + res.getResponseCode() + ' for thread ' + thread.getId());
    }
  });
}

function sign_(body, secret) {
  const raw = Utilities.computeHmacSha256Signature(body, secret);
  return raw.map(function (b) { return ('0' + (b & 0xff).toString(16)).slice(-2); }).join('');
}

function extractEmail_(from) {
  const m = from.match(/<([^>]+)>/);
  return (m ? m[1] : from).trim().toLowerCase();
}

/** Run once to install the 10-minute trigger. */
function install() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('logReplies').timeBased().everyMinutes(10).create();
}
