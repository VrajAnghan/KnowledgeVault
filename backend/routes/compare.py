# backend/routes/compare.py
# ============================================================
# Comparison Route — /api/compare
# ============================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.models.schemas import CompareRequest, CompareResponse
from backend.services.engine import engine_service

router = APIRouter(prefix="/api", tags=["compare"])


@router.post("/compare", response_model=CompareResponse)
async def compare(req: CompareRequest):
    """Compare two documents."""
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    result = engine.compare_documents(req.source_a, req.source_b, req.focus)

    return CompareResponse(
        comparison=result.get("comparison", ""),
        source_a=result.get("source_a", req.source_a),
        source_b=result.get("source_b", req.source_b),
        query=result.get("query", req.focus),
        duration_s=result.get("duration_s", 0.0),
        chunks_a=result.get("chunks_a", 0),
        chunks_b=result.get("chunks_b", 0),
    )
