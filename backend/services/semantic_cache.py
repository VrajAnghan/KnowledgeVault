# backend/services/semantic_cache.py
# ============================================================
# Feature 11 — Semantic Cache (Tiered Response Architecture)
# L1: In-process LRU dict  (0ms, max 100 entries)
# L2: Redis semantic cache (cosine similarity < threshold)
# L3: Full LLM call fallback
# ============================================================

from __future__ import annotations

import json
import os
import time
from collections import OrderedDict
from typing import Any, Optional, Tuple

import numpy as np
from loguru import logger

# ── Configuration ─────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
CACHE_SIMILARITY_THRESHOLD = float(os.getenv("CACHE_SIMILARITY_THRESHOLD", "0.05"))
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "3600"))
L1_MAX_SIZE = 100
REDIS_KEY_PREFIX = "kv:cache:"


# ── Cosine similarity ─────────────────────────────────────────

def cosine_distance(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
    norm_a, norm_b = np.linalg.norm(va), np.linalg.norm(vb)
    if norm_a == 0 or norm_b == 0:
        return 1.0
    return float(1.0 - np.dot(va, vb) / (norm_a * norm_b))


# ── L1 Cache (in-process LRU) ─────────────────────────────────

class _L1Cache:
    def __init__(self, max_size: int = L1_MAX_SIZE):
        self._store: OrderedDict[str, dict] = OrderedDict()
        self._max_size = max_size

    def get(self, embedding: list[float]) -> Optional[dict]:
        best_dist, best_entry = float("inf"), None
        for key, entry in self._store.items():
            dist = cosine_distance(embedding, entry["embedding"])
            if dist < best_dist:
                best_dist = dist
                best_entry = entry
        if best_dist < CACHE_SIMILARITY_THRESHOLD and best_entry:
            self._store.move_to_end(best_entry["key"])
            return best_entry
        return None

    def set(self, key: str, embedding: list[float], payload: dict) -> None:
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = {"key": key, "embedding": embedding, **payload}
        if len(self._store) > self._max_size:
            self._store.popitem(last=False)

    def invalidate_by_version(self, version_hash: str) -> int:
        to_delete = [k for k, v in self._store.items()
                     if v.get("version_hash") == version_hash]
        for k in to_delete:
            del self._store[k]
        return len(to_delete)


# ── L2 Cache (Redis) ──────────────────────────────────────────

class _L2Cache:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import redis
                self._client = redis.from_url(REDIS_URL, decode_responses=True)
                self._client.ping()
                logger.info("SemanticCache: Redis L2 connected ✓")
            except Exception as exc:
                logger.warning(f"SemanticCache: Redis unavailable, L2 disabled: {exc}")
                self._client = False  # sentinel — don't retry
        return self._client if self._client is not False else None

    def scan_similar(
        self, embedding: list[float]
    ) -> Optional[Tuple[dict, float]]:
        """Scan all cached entries for one within the similarity threshold."""
        client = self._get_client()
        if not client:
            return None
        try:
            keys = client.keys(f"{REDIS_KEY_PREFIX}*")
            best_dist, best_entry = float("inf"), None
            for key in keys:
                raw = client.hgetall(key)
                if not raw:
                    continue
                cached_emb = json.loads(raw.get("embedding", "[]"))
                dist = cosine_distance(embedding, cached_emb)
                if dist < best_dist:
                    best_dist = dist
                    best_entry = raw
            if best_dist < CACHE_SIMILARITY_THRESHOLD and best_entry:
                return best_entry, best_dist
        except Exception as exc:
            logger.debug(f"SemanticCache L2 scan error: {exc}")
        return None

    def set(
        self,
        key: str,
        embedding: list[float],
        payload: dict,
        version_hash: str = "",
    ) -> None:
        client = self._get_client()
        if not client:
            return
        try:
            full_key = f"{REDIS_KEY_PREFIX}{key}"
            client.hset(
                full_key,
                mapping={
                    "embedding": json.dumps(embedding),
                    "version_hash": version_hash,
                    **{k: json.dumps(v) if not isinstance(v, str) else v
                       for k, v in payload.items()},
                },
            )
            client.expire(full_key, CACHE_TTL_SECONDS)
        except Exception as exc:
            logger.debug(f"SemanticCache L2 set error: {exc}")

    def invalidate_by_version(self, version_hash: str) -> int:
        client = self._get_client()
        if not client:
            return 0
        count = 0
        try:
            for key in client.keys(f"{REDIS_KEY_PREFIX}*"):
                raw = client.hget(key, "version_hash")
                if raw == version_hash:
                    client.delete(key)
                    count += 1
        except Exception as exc:
            logger.debug(f"SemanticCache L2 invalidation error: {exc}")
        return count


# ── Main SemanticCache facade ─────────────────────────────────

class SemanticCache:
    """
    Three-tier semantic response cache.
    Usage:
        cache = SemanticCache()
        hit = cache.get(embedding)
        if hit:
            return hit["response"], True   # cache hit
        # ... run LLM ...
        cache.set(query_key, embedding, {"response": answer}, version_hash)
    """

    def __init__(self):
        self._l1 = _L1Cache()
        self._l2 = _L2Cache()

    def get(self, embedding: list[float]) -> Optional[dict]:
        """Check L1 then L2. Returns entry dict or None."""
        t0 = time.perf_counter()

        # L1 check
        entry = self._l1.get(embedding)
        if entry:
            ms = round((time.perf_counter() - t0) * 1000, 2)
            logger.debug(f"SemanticCache: L1 hit ({ms}ms)")
            return {**entry, "cache_tier": "L1", "latency_ms": ms}

        # L2 check
        result = self._l2.scan_similar(embedding)
        if result:
            entry, dist = result
            ms = round((time.perf_counter() - t0) * 1000, 2)
            logger.debug(f"SemanticCache: L2 hit dist={dist:.4f} ({ms}ms)")
            # Promote to L1
            parsed = {
                k: (json.loads(v) if self._is_json(v) else v)
                for k, v in entry.items()
                if k != "embedding"
            }
            return {**parsed, "cache_tier": "L2", "latency_ms": ms}

        return None

    def set(
        self,
        key: str,
        embedding: list[float],
        payload: dict,
        version_hash: str = "",
    ) -> None:
        """Store in both L1 and L2."""
        self._l1.set(key, embedding, {**payload, "version_hash": version_hash})
        self._l2.set(key, embedding, payload, version_hash)

    def invalidate(self, version_hash: str) -> None:
        """Invalidate all entries tied to a document version hash."""
        n1 = self._l1.invalidate_by_version(version_hash)
        n2 = self._l2.invalidate_by_version(version_hash)
        logger.info(
            f"SemanticCache: invalidated {n1} L1 + {n2} L2 entries "
            f"for version_hash={version_hash}"
        )

    @staticmethod
    def _is_json(s: str) -> bool:
        try:
            json.loads(s)
            return True
        except Exception:
            return False


# ── Module-level singleton ────────────────────────────────────
semantic_cache = SemanticCache()
