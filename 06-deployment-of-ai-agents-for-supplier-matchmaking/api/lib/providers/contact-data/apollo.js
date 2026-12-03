'use strict';
// Apollo adapter stub. Not implemented: map the interface in README.md to the Apollo API, using APOLLO_API_KEY.
// CONTACT_PROVIDER=apollo
function create(env = process.env) {
  const connected = false; // set to !!env.APOLLO_API_KEY once the calls below are implemented
  const todo = () => { throw new Error('The Apollo adapter is a stub. Implement lib/providers/contact-data/apollo.js (see README.md).'); };
  return { kind: 'live', connected, balance: todo, company: todo, people: todo, email: todo };
}
module.exports = { create };
