-- Schema for the Supabase / Postgres adapter (lib/db/supabase.js).
-- Run in the Supabase SQL editor, or: psql "$DATABASE_URL" -f 001_init.sql
create table if not exists public.requests (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  request_id text not null,
  case_id text not null default '',
  agent_code text not null default '',
  submitted_at text not null default '',
  submitted_by text not null default '',
  inputs_json text not null default '',
  parent_request_id text not null default '',
  status text not null default 'queued'
);
create index if not exists requests_request_id_idx on public.requests (request_id);
create index if not exists requests_case_id_idx on public.requests (case_id);

create table if not exists public.results (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  request_id text not null,
  agent_code text not null default '',
  status text not null default '',
  outcome text not null default '',
  summary text not null default '',
  next_step text not null default '',
  needs_approval text not null default 'no',
  approval_state text not null default '',
  output_link text not null default '',
  error_message text not null default '',
  updated_at text not null default '',
  sub_agent_steps text not null default ''
);
create index if not exists results_request_id_idx on public.results (request_id);

-- Row level security is ON with no public policy: only a service-role key (server side only) can read and write.
-- If you must use the anon key, add your own policies. Anon policies are open to anyone holding the key.
alter table public.requests enable row level security;
alter table public.results enable row level security;
