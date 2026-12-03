// Runs the real lead-webhook.gs against in-memory fakes of the Apps Script services.
// node --test apps-script/test
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SRC = fs.readFileSync(path.join(__dirname, '..', 'lead-webhook.gs'), 'utf8');

function load({ props = {}, quota = 100, failSheet = false, failMail = false } = {}) {
  const rows = [];
  const mails = [];
  const cache = new Map();
  const sheet = {
    getLastRow: () => rows.length,
    appendRow: (r) => { if (failSheet) throw new Error('sheet down'); rows.push(r); },
  };
  const ctx = {
    module: { exports: {} },
    console: { error: () => {} },
    PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => (k in props ? props[k] : null) }) },
    SpreadsheetApp: {
      getActiveSpreadsheet: () => ({ getSheets: () => [sheet], getSheetByName: () => sheet }),
      openById: () => ({ getSheets: () => [sheet], getSheetByName: () => sheet }),
    },
    MailApp: {
      getRemainingDailyQuota: () => quota,
      sendEmail: (m) => { if (failMail) throw new Error('mail down'); mails.push(m); },
    },
    CacheService: { getScriptCache: () => ({ get: (k) => cache.get(k) || null, put: (k, v) => cache.set(k, v) }) },
    LockService: { getScriptLock: () => ({ waitLock: () => {}, releaseLock: () => {} }) },
    ContentService: {
      MimeType: { JSON: 'json' },
      createTextOutput: (t) => ({ setMimeType: () => JSON.parse(t) }),
    },
  };
  vm.createContext(ctx);
  vm.runInContext(SRC, ctx);
  return { api: ctx.module.exports, rows, mails };
}

const post = (obj) => ({ postData: { contents: JSON.stringify(obj) } });
const LEAD = {
  website: 'https://brand.invalid', company: 'Brand', email: 'owner@brand.invalid', phone: '',
  request_call: 'yes', industry: 'Dental', competitors: '', city: 'Austin', keyword: 'dentist',
};

test('appends a header, then one row in form order, and sends one alert', () => {
  const { api, rows, mails } = load({ props: { ALERT_EMAIL: 'alerts@example.invalid' } });
  const out = api.doPost(post(LEAD));
  assert.deepStrictEqual({ ...out.result }, { appended: true, alerted: true });
  assert.deepStrictEqual([...rows[0]], [...api.COLUMNS]);
  assert.deepStrictEqual([...rows[1]], ['https://brand.invalid', 'Brand', 'owner@brand.invalid', '', 'yes', 'Dental', '', 'Austin', 'dentist']);
  assert.strictEqual(mails.length, 1);
  assert.match(mails[0].subject, /^AI visibility lead: Brand$/);
  assert.strictEqual(mails[0].replyTo, 'owner@brand.invalid');
  assert.match(mails[0].body, /CALL REQUESTED/);
});

test('sheet failure still alerts, mail failure still keeps the row', () => {
  let s = load({ props: { ALERT_EMAIL: 'a@example.invalid' }, failSheet: true });
  assert.deepStrictEqual({ ...s.api.doPost(post(LEAD)).result }, { appended: false, alerted: true });
  s = load({ props: { ALERT_EMAIL: 'a@example.invalid' }, failMail: true });
  assert.deepStrictEqual({ ...s.api.doPost(post(LEAD)).result }, { appended: true, alerted: false });
  assert.strictEqual(s.rows.length, 2);
});

test('rejects bots, bad emails, wrong token; dedupes repeats', () => {
  const { api, rows } = load({ props: { ALERT_EMAIL: 'a@example.invalid', LEAD_WEBHOOK_TOKEN: 't' } });
  assert.strictEqual(api.doPost(post({ ...LEAD })).error, 'unauthorized');
  assert.strictEqual(api.doPost(post({ ...LEAD, token: 't', hp: 'x' })).error, 'rejected');
  assert.strictEqual(api.doPost(post({ ...LEAD, token: 't', email: 'nope' })).error, 'bad email');
  assert.strictEqual(api.doPost(post({ ...LEAD, token: 't' })).ok, true);
  assert.strictEqual(api.doPost(post({ ...LEAD, token: 't' })).duplicate, true);
  assert.strictEqual(rows.length, 2);
  assert.strictEqual(api.doPost({ postData: { contents: '{bad' } }).error, 'bad json');
});

test('formula injection is neutralised', () => {
  const { api } = load();
  assert.strictEqual(api.s_('=IMPORTXML("x")'), 'IMPORTXML("x")');
  assert.strictEqual(api.s_('+SUM(A1)'), 'SUM(A1)');
});

test('form trigger alerts without writing a second row', () => {
  const { api, rows, mails } = load({ props: { ALERT_EMAIL: 'a@example.invalid' } });
  const namedValues = {};
  api.COLUMNS.forEach((c, i) => { namedValues[c] = [Object.values(LEAD)[i]]; });
  api.onFormSubmit({ namedValues });
  assert.strictEqual(rows.length, 0);
  assert.strictEqual(mails.length, 1);
});
