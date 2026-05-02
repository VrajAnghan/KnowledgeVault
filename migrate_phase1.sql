-- ============================================================
-- Knowledge Vault — Phase 1 DB Migration
-- Run this against the existing DB to add Feature 5 columns
-- (init.sql already creates the base tables)
-- ============================================================

-- Enable pgvector if not already enabled
CREATE EXTENSION IF NOT EXISTS vector;

-- ── Feature 5: Document Intelligence ─────────────────────────

ALTER TABLE documents ADD COLUMN IF NOT EXISTS tags TEXT[] DEFAULT '{}';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS doc_type TEXT;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS entities JSONB DEFAULT '{}'::jsonb;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS summary TEXT DEFAULT '';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS sentiment TEXT DEFAULT 'neutral';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS version_hash TEXT;

-- Indexes for faceted filtering
CREATE INDEX IF NOT EXISTS idx_documents_tags       ON documents USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_documents_entities   ON documents USING GIN(entities);
CREATE INDEX IF NOT EXISTS idx_documents_doc_type   ON documents(doc_type);
CREATE INDEX IF NOT EXISTS idx_documents_sentiment  ON documents(sentiment);

-- ── Feature 6 (Phase 2 prep): Search logs ────────────────────

CREATE TABLE IF NOT EXISTS search_logs (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query      TEXT NOT NULL,
    result_count INTEGER DEFAULT 0,
    mode       TEXT DEFAULT 'hybrid',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
