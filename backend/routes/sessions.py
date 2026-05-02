# backend/routes/sessions.py
# ============================================================
# Session Routes — /api/sessions
# ============================================================

from fastapi import APIRouter, HTTPException
from backend.models.schemas import SessionList, SessionMetadata, ChatMessage
from backend.services.memory_service import memory_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("/", response_model=SessionList)
async def list_sessions():
    """List all recent chat sessions."""
    sessions = await memory_service.list_sessions()
    return {"sessions": [SessionMetadata(**s) for s in sessions]}


@router.get("/{session_id}/history")
async def get_history(session_id: str):
    """Get all messages for a specific session."""
    try:
        history = await memory_service.get_session_history(session_id)
        return {"history": history}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Session not found: {e}")


@router.post("/")
async def create_session(title: str = "New Conversation"):
    """Create a new chat session."""
    session_id = await memory_service.create_session(title)
    return {"session_id": session_id}
