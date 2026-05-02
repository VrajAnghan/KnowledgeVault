-- ============================================================
-- Knowledge Vault — Phase 2: Memory Engine Migration
-- Adds persistence and semantic search for chat history.
-- ============================================================

-- Enable pgvector (should be already there, but safe)
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Chat Sessions (Groups of messages)
CREATE TABLE IF NOT EXISTS chat_sessions (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title      TEXT NOT NULL DEFAULT 'New Conversation',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Chat Messages (The actual conversation)
CREATE TABLE IF NOT EXISTS chat_messages (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role       TEXT NOT NULL, -- 'user' or 'assistant'
    content    TEXT NOT NULL,
    tokens     INTEGER DEFAULT 0,
    embedding  VECTOR(384), -- Using 384 for our local MiniLM model
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for semantic search over past messages
CREATE INDEX IF NOT EXISTS idx_chat_messages_embedding 
ON chat_messages USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- 3. Enhancing Search Logs for Phase 2
ALTER TABLE search_logs ADD COLUMN IF NOT EXISTS session_id UUID REFERENCES chat_sessions(id) ON DELETE SET NULL;
ALTER TABLE search_logs ADD COLUMN IF NOT EXISTS embedding VECTOR(384);

-- Trigger for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_chat_sessions_updated_at
    BEFORE UPDATE ON chat_sessions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
