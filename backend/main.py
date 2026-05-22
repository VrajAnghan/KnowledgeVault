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
from starlette.middleware.sessions import SessionMiddleware
from loguru import logger

# Ensure project root is importable
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.services.engine import engine_service
from backend.routes import chat, documents, graph, summarize, compare, analytics, search, sessions
from backend.auth import auth_settings, AuthASGIMiddleware, auth_router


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
        try:
            from backend.auth.jwt_handler import init_auth_db
            await init_auth_db()
        except Exception as auth_db_exc:
            logger.warning(f"⚠️  Failed to init auth DB table schemas: {auth_db_exc}")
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

# ── Authentication & Sessions ─────────────────────────────────

# SessionMiddleware is required by Authlib for tracking OAuth state
app.add_middleware(
    SessionMiddleware,
    secret_key=auth_settings.SESSION_SECRET_KEY,
    max_age=3600,
)

# Custom ASGI Auth middleware to authenticate protected routes
app.add_middleware(AuthASGIMiddleware)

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

app.include_router(auth_router)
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
