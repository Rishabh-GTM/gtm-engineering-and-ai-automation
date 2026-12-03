'use strict';
// Template adapter for a generic prospecting REST API. Copy this file, point it at your tool and map the fields.
// CONTACT_PROVIDER=example, EXAMPLE_API_BASE (https://...), EXAMPLE_API_KEY.
function create(env = process.env) {
  const base = String(env.EXAMPLE_API_BASE || '').replace(/\/$/, ''), key = String(env.EXAMPLE_API_KEY || '').trim();
  const connected = !!(base && key);
  async function get(path, query = {}) {
    if (!connected) throw new Error('Contact research is not connected on this computer.');
    const u = new URL(base + path); Object.entries(query).forEach(([k, v]) => v != null && u.searchParams.set(k, v));
    const r = await fetch(u, { headers: { Authorization: 'Bearer ' + key }, redirect: 'error' });
    if (!r.ok) throw new Error('Contact research service answered ' + r.status + '.');
    return r.json();
  }
  return {
    kind: 'live', connected,
    async balance() { const j = await get('/credits'); return Number(j.balance); },
    async company(domain) { const j = await get('/companies', { domain }); return { name: j.name || '', city: j.city || '', founded: j.founded || '', website: j.website || '', industry: j.industry || '', size: j.size || '', related_domains: j.related_domains || [], people_listed: Number(j.people_count) || 0 }; },
    async people(domain, { page = 1, positions = [] } = {}) { const j = await get('/people', { domain, page, positions: positions.join(',') }); const items = (j.items || []).map((p) => ({ first_name: p.first_name || '', last_name: p.last_name || '', position: p.title || '', profile_url: p.profile_url || '', ref: p.id || '' })); return { items, total: Number(j.total) || items.length }; },
    async email(person) { if (!person.ref) return { email: '', status: 'not found' }; const j = await get('/people/' + encodeURIComponent(person.ref) + '/email'); return { email: j.email || '', status: j.status || (j.email ? 'unknown' : 'not found') }; }
  };
}
module.exports = { create };
