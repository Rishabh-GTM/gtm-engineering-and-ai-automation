'use strict';
// Contact data provider registry. Select with CONTACT_PROVIDER (default: mock).
const REGISTRY = { mock: './mock', example: './example', snovio: './snovio', apollo: './apollo', zoominfo: './zoominfo', clay: './clay' };
// Used by lib/research.js to scrub vendor names and their links out of anything users can see.
const NAME_RE = /snov(?:\s*[.\-_]?\s*io)?|apollo(?:\.io)?|zoominfo|\bclay\b/gi;
const LINK_RE = /https?:\/\/[^\s"']*(?:snov|apollo|zoominfo|clay)[^\s"']*/gi;
function createContactProvider(env = process.env) {
  const name = String(env.CONTACT_PROVIDER || 'mock').toLowerCase();
  if (!REGISTRY[name]) throw new Error('CONTACT_PROVIDER must be one of: ' + Object.keys(REGISTRY).join(', ') + '.');
  return require(REGISTRY[name]).create(env);
}
module.exports = { createContactProvider, NAME_RE, LINK_RE, REGISTRY };
