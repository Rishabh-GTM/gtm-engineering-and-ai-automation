'use strict';
// Storage adapters (local + supabase via a fake PostgREST) and the contact provider registry.
const fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert');
const { createDb } = require('../lib/db'); const { createSheet } = require('../lib/sheet'); const { createContactProvider, REGISTRY } = require('../lib/providers/contact-data');
let fails = 0; const ok = (n, c, d) => { console.log((c ? 'PASS ' : 'FAIL ') + n + (c ? '' : ' -> ' + (d || ''))); if (!c) fails++; };
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'db-'));
  // default storage is the local database, no setup
  const def = createSheet({ LOCAL_DB_FILE: path.join(tmp, 'a.json') }); ok('default storage is local', def.mode === 'local');
  const L = createDb({ DB_PROVIDER: 'local', LOCAL_DB_FILE: path.join(tmp, 'b.json') });
  await L.appendRow('Requests', { request_id: 'R1', status: 'queued' }); await L.appendRow('Results', { request_id: 'R1', status: 'running' });
  ok('local update finds row', (await L.updateRow('Results', { request_id: 'R1' }, { status: 'done' })) === true && (await L.readTab('Results'))[0].status === 'done');
  ok('local update misses unknown row', (await L.updateRow('Results', { request_id: 'nope' }, { status: 'x' })) === false);
  ok('sheet bridge stays optional', createSheet({ SHEET_MODE: 'mock', MOCK_SHEET_FILE: path.join(tmp, 'c.json') }).mode === 'mock');
  // supabase adapter against a fake REST
  const store = { requests: [], results: [] }; const calls = [];
  const fakeFetch = async (url, o) => {
    calls.push([o.method, url, o.headers.apikey]); const u = new URL(url); const t = u.pathname.split('/').pop(); const rows = store[t];
    const match = (r) => [...u.searchParams].filter(([k, v]) => v.startsWith('eq.')).every(([k, v]) => String(r[k]) === v.slice(3));
    const res = (b, s = 200) => ({ ok: s < 300, status: s, text: async () => (b == null ? '' : JSON.stringify(b)) });
    if (o.method === 'GET') return res(rows.filter(match));
    if (o.method === 'POST') { rows.push(JSON.parse(o.body)); return res(null, 201); }
    if (o.method === 'PATCH') { const hit = rows.filter(match); hit.forEach((r) => Object.assign(r, JSON.parse(o.body))); return res(hit); }
  };
  const S = require('../lib/db/supabase').create({ url: 'https://example.supabase.test', key: 'PLACEHOLDER', fetch: fakeFetch });
  ok('supabase ping', (await S.ping()) === true);
  await S.appendRow('Requests', { request_id: 'R9', case_id: 'C1', bogus: 'dropped', status: 'queued' });
  ok('supabase append keeps known columns only', store.requests[0].request_id === 'R9' && store.requests[0].bogus === undefined);
  ok('supabase update true/false', (await S.updateRow('Requests', { request_id: 'R9' }, { status: 'done' })) === true && (await S.updateRow('Requests', { request_id: 'zzz' }, { status: 'x' })) === false && store.requests[0].status === 'done');
  ok('supabase sends key as header', calls.every((c) => c[2] === 'PLACEHOLDER'));
  ok('supabase refuses missing config', (() => { try { createDb({ DB_PROVIDER: 'supabase' }); return false; } catch (e) { return /SUPABASE_URL/.test(e.message); } })());
  ok('supabase refuses non-https url', (() => { try { require('../lib/db/supabase').create({ url: 'http://evil.test', key: 'k' }); return false; } catch (e) { return true; } })());
  ok('bad DB_PROVIDER refused', (() => { try { createDb({ DB_PROVIDER: 'x' }); return false; } catch (e) { return true; } })());
  const cols = fs.readFileSync(path.join(__dirname, '..', 'db', 'supabase', 'migrations', '001_init.sql'), 'utf8');
  ok('migration has every column', require('../lib/db/supabase').COLS.Requests.concat(require('../lib/db/supabase').COLS.Results).every((c) => cols.includes(c + ' ')));
  // contact providers
  const m = createContactProvider({}); ok('contact default is mock', m.kind === 'mock' && m.connected === true);
  ok('every registered adapter loads', Object.keys(REGISTRY).every((k) => typeof createContactProvider({ CONTACT_PROVIDER: k }).company === 'function'));
  ok('stub adapters report not connected', ['apollo', 'zoominfo', 'clay'].every((k) => createContactProvider({ CONTACT_PROVIDER: k }).connected === false));
  ok('snovio needs credentials', createContactProvider({ CONTACT_PROVIDER: 'snovio' }).connected === false && createContactProvider({ CONTACT_PROVIDER: 'snovio', SNOVIO_CLIENT_ID: 'a', SNOVIO_CLIENT_SECRET: 'b' }).connected === true);
  ok('bad CONTACT_PROVIDER refused', (() => { try { createContactProvider({ CONTACT_PROVIDER: 'x' }); return false; } catch (e) { return true; } })());
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('TEST CRASH', e); process.exit(1); });
