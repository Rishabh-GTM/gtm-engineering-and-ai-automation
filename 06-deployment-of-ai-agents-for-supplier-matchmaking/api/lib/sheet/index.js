'use strict';
// Where cases and results are stored. Default: the database (lib/db, local out of the box).
// The Google Sheet bridge is optional: set SHEET_MODE=appsscript or serviceaccount to use it instead.
function createSheet(env = process.env) {
  const mode = (env.SHEET_MODE || 'db').toLowerCase();
  if (mode === 'db') return require('../db').createDb(env);
  if (mode === 'mock') return require('./mock').create({ file: env.MOCK_SHEET_FILE });
  if (mode === 'appsscript') return require('./appsscript').create({ url: env.APPS_SCRIPT_URL, secret: env.APPS_SCRIPT_SECRET });
  if (mode === 'serviceaccount') return require('./serviceaccount').create({ sheetId: env.SHEET_ID, keyFile: env.GOOGLE_SERVICE_ACCOUNT_JSON || './secrets/service-account.json' });
  throw new Error("SHEET_MODE must be 'db', 'mock', 'appsscript' or 'serviceaccount'.");
}
module.exports = { createSheet };
