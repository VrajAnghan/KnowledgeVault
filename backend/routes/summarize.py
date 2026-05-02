# backend/routes/summarize.py
# ============================================================
# Summarization Route — /api/summarize
# ============================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.models.schemas import SummarizeRequest, SummarizeResponse
from backend.services.engine import engine_service

router = APIRouter(prefix="/api", tags=["summarize"])


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(req: SummarizeRequest):
    """Summarize a document in the specified mode."""
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    result = engine.summarize(req.source, mode=req.mode)

    return SummarizeResponse(
        summary=result.get("summary", ""),
        mode=result.get("mode", req.mode),
        source=result.get("source", req.source),
        duration_s=result.get("duration_s", 0.0),
        chunks_used=result.get("chunks_used", 0),
    )
