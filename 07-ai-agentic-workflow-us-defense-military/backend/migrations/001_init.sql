-- 001: initial schema for the Gate A workflow engine
CREATE TABLE suppliers (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  cage TEXT,
  status TEXT NOT NULL DEFAULT 'active',
  on_time_delivery_pct NUMERIC,
  notes TEXT,
  is_example BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE opportunities (
  id SERIAL PRIMARY KEY,
  ga_code TEXT UNIQUE,
  title TEXT NOT NULL,
  client TEXT,
  rfq_number TEXT,
  due_date DATE,
  est_revenue NUMERIC,
  status TEXT NOT NULL DEFAULT 'intake',
  draft JSONB,
  draft_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
  prospectus JSONB,
  last_error TEXT,
  is_example BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_opp_status ON opportunities(status);
CREATE TABLE opportunity_lines (
  id SERIAL PRIMARY KEY,
  opportunity_id INT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  nsn TEXT, part_number TEXT, quantity TEXT, description TEXT
);
CREATE TABLE documents (
  id SERIAL PRIMARY KEY,
  opportunity_id INT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  filename TEXT NOT NULL, content_type TEXT, size_bytes BIGINT NOT NULL,
  sha256 TEXT NOT NULL, storage_key TEXT NOT NULL, doc_type TEXT NOT NULL DEFAULT 'source',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE jobs (
  id SERIAL PRIMARY KEY,
  type TEXT NOT NULL CHECK (type IN ('extract','prospectus')),
  opportunity_id INT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','processing','done','failed')),
  idempotency_key TEXT NOT NULL UNIQUE,
  payload JSONB NOT NULL,
  result JSONB,
  attempts INT NOT NULL DEFAULT 0,
  max_attempts INT NOT NULL DEFAULT 3,
  locked_by TEXT,
  locked_until TIMESTAMPTZ,
  error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at TIMESTAMPTZ
);
CREATE INDEX ix_jobs_claim ON jobs(status, created_at);
CREATE TABLE decisions (
  id SERIAL PRIMARY KEY,
  opportunity_id INT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  decision TEXT NOT NULL CHECK (decision IN ('pass','partial','no_bid')),
  notes TEXT, decided_by TEXT NOT NULL,
  ai_band TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY,
  actor TEXT NOT NULL, action TEXT NOT NULL,
  entity TEXT NOT NULL, entity_id INT,
  detail JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_audit_entity ON audit_log(entity, entity_id);
