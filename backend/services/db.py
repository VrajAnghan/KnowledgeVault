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


async def get_pool() -> asyncpg.Pool:
    """Return the module-level connection pool, creating it on first call."""
    global _pool
    if _pool is None:
        _pool = await _create_pool()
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
