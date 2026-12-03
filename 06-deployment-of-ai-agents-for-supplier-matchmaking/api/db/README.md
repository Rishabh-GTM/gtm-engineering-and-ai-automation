# Storage
- `local` (default): JSON file on your machine, schema in `db/local/schema.json`. No setup.
- `supabase`: your own Supabase or any Postgres behind PostgREST. Run `db/supabase/migrations/001_init.sql`, then set `DB_PROVIDER=supabase`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`.
