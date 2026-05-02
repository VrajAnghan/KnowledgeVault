# backend/services/memory_service.py
# ============================================================
# Memory Engine — Long-Term Context & Persistence
# Features:
# - Session persistence in Postgres
# - Semantic recall (finding past messages related to query)
# ============================================================

from __future__ import annotations

import json
from typing import List, Dict, Any, Optional
from uuid import UUID

from loguru import logger
from backend.services.db import get_pool


class MemoryService:
    def __init__(self):
        pass

    async def create_session(self, title: str = "New Conversation") -> str:
        """Create a new chat session and return its ID."""
        pool = await get_pool()
        row = await pool.fetchrow(
            "INSERT INTO chat_sessions (title) VALUES ($1) RETURNING id",
            title
        )
        return str(row["id"])

    async def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recent chat sessions."""
        pool = await get_pool()
        rows = await pool.fetch(
            "SELECT id, title, created_at, updated_at FROM chat_sessions ORDER BY updated_at DESC LIMIT $1",
            limit
        )
        return [dict(r) for r in rows]

    async def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all messages for a specific session."""
        pool = await get_pool()
        rows = await pool.fetch(
            "SELECT role, content, created_at FROM chat_messages WHERE session_id = $1 ORDER BY created_at ASC",
            UUID(session_id)
        )
        return [dict(r) for r in rows]

    async def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str, 
        embedding: Optional[List[float]] = None
    ) -> None:
        """Save a message to the database."""
        pool = await get_pool()
        try:
            await pool.execute(
                """
                INSERT INTO chat_messages (session_id, role, content, embedding)
                VALUES ($1, $2, $3, $4)
                """,
                UUID(session_id),
                role,
                content,
                embedding
            )
            # Update session timestamp
            await pool.execute(
                "UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = $1",
                UUID(session_id)
            )
        except Exception as e:
            logger.error(f"Failed to add message to memory: {e}")

    async def recall_context(
        self, 
        query_embedding: List[float], 
        top_k: int = 3,
        current_session_id: Optional[str] = None
    ) -> str:
        """
        Perform semantic search over ALL past messages to find relevant facts.
        Excludes the current session to avoid circular context if needed, 
        but usually we want to search everything.
        """
        if not query_embedding:
            return ""

        pool = await get_pool()
        try:
            # Vector search across messages (excluding current session if provided)
            # We filter for assistant messages mostly as they contain the 'facts' provided by RAG
            query = """
                SELECT content, role
                FROM chat_messages
                WHERE embedding IS NOT NULL
                AND role = 'assistant'
            """
            if current_session_id:
                query += f" AND session_id != '{current_session_id}'"
            
            query += " ORDER BY embedding <=> $1 LIMIT $2"
            
            rows = await pool.fetch(query, query_embedding, top_k)
            
            if not rows:
                return ""
            
            context = "\n---\n".join([f"Past Fact: {r['content'][:500]}..." for r in rows])
            return f"\n[LONG-TERM MEMORY RECALLED]\n{context}\n"
        except Exception as e:
            logger.warning(f"Memory recall failed: {e}")
            return ""

# Singleton
memory_service = MemoryService()
