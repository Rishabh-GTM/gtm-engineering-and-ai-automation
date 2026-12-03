# Notes
- `web/console` runs against an in-browser mock API by default (`VITE_API_MODE=mock`); set `live` to use the API.
- `web/operator-ui` is the working operator screens served by the API.
- All client, supplier and people names are removed; sample data uses placeholders.
- Storage defaults to a local JSON-file database; Supabase is an optional adapter and the Google Sheet bridge is optional.
- Contact data defaults to a mock adapter; Snov.io is the one working vendor adapter, the others are stubs.
- Run the local demo from the folder README (`npm start`, `npm run seed`, open http://localhost:3000).
