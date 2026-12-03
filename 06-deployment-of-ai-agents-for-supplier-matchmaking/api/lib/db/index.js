'use strict';
// Pluggable storage. DB_PROVIDER=local (default) | supabase. Both expose the same tab/row interface.
function createDb(env = process.env) {
  const p = (env.DB_PROVIDER || 'local').toLowerCase();
  if (p === 'local') return require('./local').create({ file: env.LOCAL_DB_FILE });
  if (p === 'supabase') return require('./supabase').create({ url: env.SUPABASE_URL, key: env.SUPABASE_SERVICE_KEY || env.SUPABASE_ANON_KEY });
  throw new Error("DB_PROVIDER must be 'local' or 'supabase'.");
}
module.exports = { createDb };
