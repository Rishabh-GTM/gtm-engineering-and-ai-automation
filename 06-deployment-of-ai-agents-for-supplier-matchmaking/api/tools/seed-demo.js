#!/usr/bin/env node
'use strict';
// Seed sample pipeline data into a running local API (mock desks, local DB).
// Usage: API_URL=http://localhost:3000 npm run seed
// Sign-in: Approver A / demo-password (or APP_PASSWORD from the API .env)

const API = (process.env.API_URL || 'http://localhost:3000').replace(/\/$/, '');
const USER = process.env.DEMO_USER || 'Approver A';
const PASS = process.env.DEMO_PASSWORD || process.env.APP_PASSWORD || 'demo-password';
const HDR = { 'Content-Type': 'application/json', 'X-Requested-With': 'mf' };

const DEMO_SUPPLIER = 'Northwind Components';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  let cookie = '';
  const req = async (method, path, body) => {
    const r = await fetch(API + path, {
      method,
      headers: { ...HDR, ...(cookie ? { Cookie: cookie } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body)
    });
    const set = r.headers.get('set-cookie');
    if (set && set.includes('mf_session=') && !set.includes('Max-Age=0')) cookie = set.split(';')[0];
    let j = null;
    try { j = await r.json(); } catch (_) {}
    return { s: r.status, j };
  };

  const health = await fetch(API + '/api/health').then((r) => r.json()).catch(() => null);
  if (!health || !health.ok) {
    console.error('API is not reachable at ' + API + '. Start it first: cd api && npm start');
    process.exit(1);
  }

  const login = await req('POST', '/api/login', { user: USER, password: PASS });
  if (login.s !== 200) {
    console.error('Sign-in failed (' + login.s + '): ' + ((login.j && login.j.error) || 'check DEMO_USER / DEMO_PASSWORD'));
    process.exit(1);
  }

  const cases = await req('GET', '/api/cases');
  const items = (cases.j && cases.j.requests) || [];
  const already = items.some((r) => {
    const inputs = typeof r.inputs === 'object' ? r.inputs : safeJson(r.inputs_json);
    return inputs && String(inputs.supplier_name || '') === DEMO_SUPPLIER;
  });
  if (already) {
    console.log('Demo data is already present (found "' + DEMO_SUPPLIER + '"). Open ' + API + ' and click through the pipeline.');
    return;
  }

  const wait = async (id, label) => {
    const t0 = Date.now();
    while (Date.now() - t0 < 20000) {
      const v = (await req('GET', '/api/status/' + id)).j;
      if (v && (v.status === 'done' || v.status === 'needs approval' || v.status === 'error')) return v;
      await sleep(200);
    }
    throw new Error('Timed out waiting for ' + (label || id));
  };
  const submit = async (body, label) => {
    const r = await req('POST', '/api/submit', body);
    if (r.s !== 200) throw new Error((label || body.agent_code) + ' submit failed (' + r.s + '): ' + JSON.stringify(r.j));
    return r.j;
  };
  const approve = async (id, label) => {
    const r = await req('POST', '/api/approve', { request_id: id, decision: 'approve' });
    if (r.s !== 200) throw new Error((label || id) + ' approve failed (' + r.s + '): ' + JSON.stringify(r.j));
    return r.j;
  };

  // 1) Happy-path supplier: auto-onboarded, product book approved
  const sq = await submit({
    agent_code: 'supplier_qualification',
    inputs: {
      supplier_name: DEMO_SUPPLIER,
      category: 'Lifts and components',
      brochure_url: 'https://example.com/northwind-brochure.pdf',
      countries_served: 'India, UAE'
    }
  }, 'Supplier Qualification');
  await wait(sq.request_id, 'qualification');
  const pb = await submit({
    agent_code: 'product_book',
    parent_request_id: sq.request_id,
    case_id: sq.case_id,
    inputs: { supplier_name: DEMO_SUPPLIER, products: 'Passenger lifts, freight lifts', brochure_url: 'https://example.com/northwind-brochure.pdf' }
  }, 'Product Book');
  await wait(pb.request_id, 'product book');
  await approve(pb.request_id, 'product book');

  // 2) Hold and Drop examples so those chips are visible
  const hold = await submit({
    agent_code: 'supplier_qualification',
    inputs: { supplier_name: 'HOLD Sample Components', category: 'Lifts', brochure_url: 'https://example.com/b.pdf', countries_served: 'India' }
  }, 'Hold example');
  await wait(hold.request_id, 'hold');
  const drop = await submit({
    agent_code: 'supplier_qualification',
    inputs: { supplier_name: 'DROP Sample Components', category: 'Lifts', brochure_url: 'https://example.com/b.pdf', countries_served: 'India' }
  }, 'Drop example');
  await wait(drop.request_id, 'drop');

  // 3) Walk #1 to #4 so the later desks have data to click through
  const of = await submit({
    agent_code: 'opportunity_finder',
    case_id: sq.case_id,
    inputs: { region: 'West India', number_of_accounts: '3', focus: DEMO_SUPPLIER }
  }, 'Opportunity Finder');
  const ofv = await wait(of.request_id, 'opportunity finder');
  if (ofv.status === 'needs approval' || ofv.can && ofv.can.approve) await approve(of.request_id, 'target list');

  const ag = await submit({
    agent_code: 'advisory_gtm',
    parent_request_id: of.request_id,
    case_id: sq.case_id,
    inputs: { note: 'Demo run: mock desks, placeholder accounts.' }
  }, 'Advisory GTM');
  const agv = await wait(ag.request_id, 'advisory gtm');
  if (agv.status === 'needs approval' || agv.can && agv.can.approve) await approve(ag.request_id, 'advisory gtm');

  const intro = await submit({
    agent_code: 'intro_desk',
    parent_request_id: ag.request_id,
    case_id: sq.case_id,
    inputs: { account: 'Acme Retail\nCentral Infra', note: 'Demo intro packs. Nothing is sent.' }
  }, 'Introduction Desk');
  const iv = await wait(intro.request_id, 'intro desk');
  if (iv.status === 'needs approval' || iv.can && iv.can.approve) await approve(intro.request_id, 'intro pack');

  const deal = await submit({
    agent_code: 'deal_desk',
    parent_request_id: intro.request_id,
    case_id: sq.case_id,
    inputs: {
      account: 'Acme Retail',
      product: 'Passenger lifts',
      soft_yes_note: 'Demo note: soft yes recorded on a call.',
      soft_yes_confirmed: true
    }
  }, 'Deal Desk');
  await wait(deal.request_id, 'deal desk');
  // Leave the deal outline pending so you can click "Mark closed by a human" in the UI.

  console.log('Seeded demo data.');
  console.log('  Case ' + sq.case_id + ': ' + DEMO_SUPPLIER + ' walked from qualification through a pending Deal Desk outline.');
  console.log('  Also seeded a Hold example and a Drop example.');
  console.log('Open ' + API + '  —  sign in as "' + USER + '" with password "' + PASS + '" and click through the pipeline.');
}

function safeJson(s) { try { return JSON.parse(s || '{}'); } catch (_) { return {}; } }

main().catch((e) => { console.error(e.message || e); process.exit(1); });
