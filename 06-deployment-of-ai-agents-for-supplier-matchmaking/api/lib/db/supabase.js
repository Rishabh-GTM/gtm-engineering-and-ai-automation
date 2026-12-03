'use strict';
// DB_PROVIDER=supabase: store cases and results in your own Supabase project (or any Postgres behind PostgREST).
// Needs SUPABASE_URL and SUPABASE_ANON_KEY. Create the tables first with db/supabase/migrations/001_init.sql.
// Same interface as the local store: ping, readTab, appendRow, updateRow.
const TABLES = { Requests: 'requests', Results: 'results' };
const COLS = {
  Requests: ['request_id', 'case_id', 'agent_code', 'submitted_at', 'submitted_by', 'inputs_json', 'parent_request_id', 'status'],
  Results: ['request_id', 'agent_code', 'status', 'outcome', 'summary', 'next_step', 'needs_approval', 'approval_state', 'output_link', 'error_message', 'updated_at', 'sub_agent_steps']
};
function create(opts = {}) {
  const base = String(opts.url || '').trim().replace(/\/$/, ''), key = String(opts.key || '').trim();
  if (!base || !key) throw new Error('DB_PROVIDER=supabase needs SUPABASE_URL and SUPABASE_ANON_KEY in .env.');
  if (!/^https:\/\//.test(base) && !/^http:\/\/(localhost|127\.0\.0\.1)/.test(base)) throw new Error('SUPABASE_URL must start with https://');
  const f = opts.fetch || fetch;
  const table = (tab) => { if (!TABLES[tab]) throw new Error('Unknown table ' + tab); return TABLES[tab]; };
  async function rest(method, pathq, body, prefer) {
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), 15000);
    try {
      const headers = { apikey: key, Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' }; if (prefer) headers.Prefer = prefer;
      const r = await f(base + '/rest/v1/' + pathq, { method, headers, body: body == null ? undefined : JSON.stringify(body), signal: ac.signal, redirect: 'error' });
      if (!r.ok) throw new Error('Database answered ' + r.status + '. Check the tables exist and the access policies allow this key.');
      const txt = await r.text(); return txt ? JSON.parse(txt) : [];
    } catch (e) { throw new Error(e.name === 'AbortError' ? 'Database timed out' : e.message); } finally { clearTimeout(t); }
  }
  const pick = (tab, o) => Object.fromEntries(COLS[tab].filter((c) => o[c] !== undefined).map((c) => [c, o[c] == null ? '' : String(o[c])]));
  const eq = (match) => Object.entries(match).map(([k, v]) => encodeURIComponent(k) + '=eq.' + encodeURIComponent(String(v))).join('&');
  return {
    mode: 'supabase',
    async ping() { await rest('GET', 'requests?select=request_id&limit=1'); return true; },
    async readTab(tab) { return rest('GET', table(tab) + '?select=*&order=created_at.asc'); },
    async appendRow(tab, row) { await rest('POST', table(tab), pick(tab, row), 'return=minimal'); },
    async updateRow(tab, match, patch) {
      const out = await rest('PATCH', table(tab) + '?' + eq(match), pick(tab, patch), 'return=representation');
      return Array.isArray(out) && out.length > 0;
    }
  };
}
module.exports = { create, COLS };
