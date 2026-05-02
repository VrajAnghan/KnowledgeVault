# backend/main.py
# ============================================================
# FastAPI Application — Knowledge Vault Backend
# ============================================================

from __future__ import annotations

import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.services.engine import engine_service
from backend.routes import chat, documents, graph, summarize, compare, analytics, search, sessions


# ── Lifespan (startup / shutdown) ─────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the QueryEngine and DB pool on startup."""
    logger.info("🚀 Knowledge Vault API starting up…")
    engine_service.initialize()
    # Feature 5/11: warm up DB pool (non-fatal if Postgres not running)
    try:
        from backend.services.db import get_pool
        await get_pool()
        logger.info("✅ DB pool ready")
    except Exception as exc:
        logger.warning(f"⚠️  DB pool unavailable (non-fatal): {exc}")
    logger.info("✅ API ready")
    yield
    logger.info("🛑 Knowledge Vault API shutting down")
    try:
        from backend.services.db import close_pool
        await close_pool()
    except Exception:
        pass


# ── App ───────────────────────────────────────────────────────

app = FastAPI(
    title="Knowledge Vault API",
    description="Backend API for the Knowledge Vault RAG assistant — Phase 1",
    version="3.0.0",
    lifespan=lifespan,
)

# ── CORS (allow React dev server) ─────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routes ──────────────────────────────────────────

app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(graph.router)
app.include_router(summarize.router)
app.include_router(compare.router)
app.include_router(analytics.router)
app.include_router(search.router)          # Feature 2: Hybrid Search
app.include_router(sessions.router)        # Phase 2: Memory


@app.get("/")
async def root():
    return {"message": "Knowledge Vault API v2.0", "status": "running"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}
