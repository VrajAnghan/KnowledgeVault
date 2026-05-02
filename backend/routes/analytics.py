# backend/routes/analytics.py
# ============================================================
# Analytics Route — /api/analytics
# ============================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.models.schemas import AnalyticsResponse
from backend.services.engine import engine_service

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics():
    """Return analytics summary."""
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    stats = engine.get_analytics_summary()
    return AnalyticsResponse(**stats)
