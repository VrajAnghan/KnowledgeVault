# knowledge_vault/config.py
# ============================================================
# Central Configuration — The Knowledge Vault
# All tunable parameters live here. No magic numbers elsewhere.
# ============================================================

import os
from pathlib import Path

# ── Directory Layout ──────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent
CORE_LEDGER_DIR = BASE_DIR / "core_ledger"      # Raw uploaded documents
CHROMA_DIR      = BASE_DIR / "chroma_store"     # Persisted vector DB
MODELS_DIR      = BASE_DIR / "models"           # Local GGUF model weights
LOGS_DIR        = BASE_DIR / "logs"

# Auto-create all required directories on import
for _dir in [CORE_LEDGER_DIR, CHROMA_DIR, MODELS_DIR, LOGS_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)


# ── Embedding Model ───────────────────────────────────────────
# all-MiniLM-L6-v2: 22M params, ~80MB, 384-dim vectors
# Best-in-class efficiency for semantic search on CPU
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DEVICE     = "cpu"          # Force CPU for portability


# ── Chunking Strategy ─────────────────────────────────────────
# Tuned for a 4–8GB RAM target:
#   - Smaller chunks → more precise retrieval, lower memory per chunk
#   - Overlap preserves cross-boundary context
CHUNK_SIZE    = 512     # characters per chunk
CHUNK_OVERLAP = 64      # overlap between consecutive chunks


# ── ChromaDB ─────────────────────────────────────────────────
CHROMA_COLLECTION_NAME = "core_ledger"


# ── Retriever ─────────────────────────────────────────────────
RETRIEVER_TOP_K       = 4      # Number of chunks returned per query
RETRIEVER_SCORE_THRESHOLD = 0.35   # Minimum cosine similarity to include


# ── LLM (Local via Ollama — no compilation required) ──────────
# Ollama must be running: it starts automatically as a service on Windows.
# Pull a model first in a separate terminal: `ollama pull llama3.2:1b`
#
# Model options by RAM:
#   llama3.2:1b  → ~700MB  → best for 4GB machines
#   llama3.2:3b  → ~2GB    → better quality, needs 6GB+
#   llama3.1:8b  → ~5GB    → high quality, needs 8GB+
LLM_OLLAMA_MODEL = os.getenv("KV_LLM_MODEL", "llama3.2:1b")
LLM_OLLAMA_URL   = os.getenv("KV_OLLAMA_URL", "http://localhost:11434")

LLM_MAX_TOKENS   = 512     # max tokens to generate per answer
LLM_TEMPERATURE  = 0.1     # low temp → more factual, less creative


# ── Supported File Extensions ─────────────────────────────────
SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".docx", ".html"}


# ── Analytics & Tags ─────────────────────────────────────────
ANALYTICS_FILE = LOGS_DIR / "analytics.json"
TAGS_FILE      = LOGS_DIR / "tags.json"

# ── Summarization ─────────────────────────────────────────────
SUMMARIZE_MAX_TOKENS = 600   # token budget for summaries
SUMMARIZE_TOP_K      = 6    # chunks retrieved for summarization

# ── Comparison ────────────────────────────────────────────────
COMPARISON_TOP_K = 4   # chunks retrieved per document for comparison

# ── Knowledge Graph ───────────────────────────────────────────
GRAPH_MAX_ENTITIES  = 60   # max nodes to extract per document
GRAPH_EXTRACT_TOP_K = 12    # chunks used for entity extraction

# Neo4j Settings
NEO4J_URI      = os.getenv("KV_NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER     = os.getenv("KV_NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("KV_NEO4J_PASSWORD", "kv_password")

# Toggle for Phase 3 persistent graph enrichment
GRAPH_ENRICHMENT_ENABLED = True

# ── Streamlit UI ──────────────────────────────────────────────
APP_TITLE   = "🔒 The Knowledge Vault"
APP_TAGLINE = "Your private, local RAG assistant"