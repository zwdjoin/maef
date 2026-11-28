-- MAEF v1.1 reference project-local runtime schema (SQLite, P0 prototype).
-- Use one DB per project, WAL; credentials and real approval attestations are NOT stored here.
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS aggregate_versions (
  project_id TEXT NOT NULL,
  aggregate_type TEXT NOT NULL,
  aggregate_id TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 0 CHECK(version>=0),
  state TEXT NOT NULL DEFAULT 'planned',
  lease_epoch INTEGER NOT NULL DEFAULT 0 CHECK(lease_epoch>=0),
  current_attempt_id TEXT,
  PRIMARY KEY(project_id,aggregate_type,aggregate_id)
);
CREATE TABLE IF NOT EXISTS command_dedup (
  project_id TEXT NOT NULL,
  command_type TEXT NOT NULL,
  idempotency_key TEXT NOT NULL,
  request_digest TEXT NOT NULL,
  result_json TEXT NOT NULL,
  PRIMARY KEY(project_id,command_type,idempotency_key)
);
CREATE TABLE IF NOT EXISTS events (
  event_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  aggregate_type TEXT NOT NULL,
  aggregate_id TEXT NOT NULL,
  sequence INTEGER NOT NULL CHECK(sequence>=1),
  event_type TEXT NOT NULL,
  command_id TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(project_id,aggregate_type,aggregate_id,sequence)
);
CREATE TABLE IF NOT EXISTS outbox (
  outbox_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  operation_type TEXT NOT NULL,
  operation_key TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','in_flight','observed','completed','needs_reconciliation','failed')),
  payload_json TEXT NOT NULL,
  external_ref TEXT,
  created_at TEXT NOT NULL,
  UNIQUE(project_id,operation_key)
);
CREATE TABLE IF NOT EXISTS agent_attempts (
  attempt_id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  execution_id TEXT NOT NULL,
  owner TEXT NOT NULL,
  lease_epoch INTEGER NOT NULL CHECK(lease_epoch>=1),
  lease_expires_at INTEGER NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('running','succeeded','failed','timed_out','cancelled','orphaned','needs_reconciliation')),
  UNIQUE(project_id,execution_id,lease_epoch)
);
CREATE INDEX IF NOT EXISTS ix_outbox_pending ON outbox(project_id,state,created_at);
