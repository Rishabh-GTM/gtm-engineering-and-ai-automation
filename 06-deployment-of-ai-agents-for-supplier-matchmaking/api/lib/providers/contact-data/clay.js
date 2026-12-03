'use strict';
// Clay adapter stub. Not implemented: map the interface in README.md to the Clay API, using CLAY_API_KEY.
// CONTACT_PROVIDER=clay
function create(env = process.env) {
  const connected = false; // set to !!env.CLAY_API_KEY once the calls below are implemented
  const todo = () => { throw new Error('The Clay adapter is a stub. Implement lib/providers/contact-data/clay.js (see README.md).'); };
  return { kind: 'live', connected, balance: todo, company: todo, people: todo, email: todo };
}
module.exports = { create };
