'use strict';
// ZoomInfo adapter stub. Not implemented: map the interface in README.md to the ZoomInfo API, using ZOOMINFO_API_KEY.
// CONTACT_PROVIDER=zoominfo
function create(env = process.env) {
  const connected = false; // set to !!env.ZOOMINFO_API_KEY once the calls below are implemented
  const todo = () => { throw new Error('The ZoomInfo adapter is a stub. Implement lib/providers/contact-data/zoominfo.js (see README.md).'); };
  return { kind: 'live', connected, balance: todo, company: todo, people: todo, email: todo };
}
module.exports = { create };
