# backend/services/db.py
# ============================================================
# Async PostgreSQL Connection Pool (asyncpg)
# Shared across all features that need DB access.
# ============================================================

from __future__ import annotations

import os
from typing import Optional

import asyncpg
from loguru import logger

# ── Pool singleton ────────────────────────────────────────────

_pool: Optional[asyncpg.Pool] = None
_db_available: bool = True


async def get_pool() -> Optional[asyncpg.Pool]:
    """Return the module-level connection pool, creating it on first call.
    Returns None if the database is offline/unavailable.
    """
    global _pool, _db_available
    if not _db_available:
        return None

    if _pool is None:
        try:
            _pool = await _create_pool()
        except Exception as exc:
            logger.warning(
                f"⚠️  PostgreSQL connection failed. Disabling DB persistence and switching to in-memory fallback. Error: {exc}"
            )
            _db_available = False
            _pool = None
    return _pool


async def _create_pool() -> asyncpg.Pool:
    dsn = os.getenv(
        "DATABASE_URL",
        "postgresql://kv_user:kv_password@localhost:5432/knowledge_vault",
    )
    logger.info(f"DB: creating asyncpg pool → {dsn.split('@')[-1]}")
    pool = await asyncpg.create_pool(
        dsn=dsn,
        min_size=2,
        max_size=10,
        command_timeout=30,
    )
    logger.info("DB: pool ready ✓")
    return pool


async def close_pool() -> None:
    """Gracefully close the pool on app shutdown."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
        logger.info("DB: pool closed")

