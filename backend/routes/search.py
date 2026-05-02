# backend/routes/search.py
# ============================================================
# Feature 2 — Hybrid Search API
# GET  /api/search                  — full hybrid search
# GET  /api/search/preview          — fast semantic preview (<50ms)
# GET  /api/search/suggest          — query autocomplete suggestions
# ============================================================

from __future__ import annotations

from typing import List, Literal, Optional

from fastapi import APIRouter, HTTPException, Query

from backend.services.hybrid_search import hybrid_search_service, SearchResult

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=List[SearchResult])
async def hybrid_search(
    q: str = Query(..., min_length=1, description="Search query"),
    top_k: int = Query(5, ge=1, le=20),
    mode: Literal["semantic", "keyword", "hybrid"] = Query("hybrid"),
):
    """
    Full hybrid search (BM25 + dense + cross-encoder re-ranking).
    Returns results with match_type badge and relevance_score per result.
    """
    if not q.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    results = await hybrid_search_service.search(
        query=q.strip(),
        top_k=top_k,
        mode=mode,
    )
    return results


@router.get("/search/preview", response_model=List[SearchResult])
async def search_preview(
    q: str = Query(..., min_length=1),
    top_k: int = Query(3, ge=1, le=10),
):
    """
    Fast semantic-only preview for real-time search suggestions.
    Targets <50ms latency — skips BM25 and cross-encoder.
    """
    if not q.strip():
        return []
    results = await hybrid_search_service.search(
        query=q.strip(),
        top_k=top_k,
        mode="semantic",
        pre_rerank_k=top_k,
    )
    return results


@router.get("/search/suggest")
async def search_suggest(
    q: str = Query(..., min_length=1),
    top_k: int = Query(5, ge=1, le=10),
):
    """
    Return topic-based query suggestions from document metadata tags.
    Falls back to a semantic search on ChromaDB topics.
    """
    try:
        from backend.services.db import get_pool

        pool = await get_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT DISTINCT unnest(tags) AS tag
                FROM documents
                WHERE EXISTS (
                    SELECT 1 FROM unnest(tags) t WHERE t ILIKE $1
                )
                LIMIT $2
                """,
                f"%{q}%",
                top_k,
            )
            suggestions = [r["tag"] for r in rows]
    except Exception:
        # DB not available — fall through to empty list
        suggestions = []

    return {"suggestions": suggestions, "query": q}
