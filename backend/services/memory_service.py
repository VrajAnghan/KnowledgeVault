import uuid
from datetime import datetime, timezone
import math
from typing import List, Dict, Any, Optional
from uuid import UUID

from loguru import logger
from backend.services import db


class MemoryService:
    def __init__(self):
        # In-memory storage fallback when database is offline
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._messages: Dict[str, List[Dict[str, Any]]] = {}

    async def create_session(self, title: str = "New Conversation") -> str:
        """Create a new chat session and return its ID."""
        pool = await db.get_pool()
        if pool is None:
            session_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            self._sessions[session_id] = {
                "id": UUID(session_id),
                "title": title,
                "created_at": now,
                "updated_at": now
            }
            self._messages[session_id] = []
            logger.info(f"MemoryService: Created in-memory session {session_id}")
            return session_id

        row = await pool.fetchrow(
            "INSERT INTO chat_sessions (title) VALUES ($1) RETURNING id",
            title
        )
        return str(row["id"])

    async def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recent chat sessions."""
        pool = await db.get_pool()
        if pool is None:
            sorted_sessions = sorted(
                self._sessions.values(),
                key=lambda x: x["updated_at"],
                reverse=True
            )
            return [
                {
                    "id": s["id"],
                    "title": s["title"],
                    "created_at": s["created_at"],
                    "updated_at": s["updated_at"]
                }
                for s in sorted_sessions[:limit]
            ]

        rows = await pool.fetch(
            "SELECT id, title, created_at, updated_at FROM chat_sessions ORDER BY updated_at DESC LIMIT $1",
            limit
        )
        return [dict(r) for r in rows]

    async def get_session_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all messages for a specific session."""
        pool = await db.get_pool()
        if pool is None:
            if session_id not in self._messages:
                return []
            return [
                {
                    "role": m["role"],
                    "content": m["content"],
                    "created_at": m["created_at"]
                }
                for m in self._messages[session_id]
            ]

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
        pool = await db.get_pool()
        if pool is None:
            if session_id not in self._messages:
                now = datetime.now(timezone.utc)
                self._sessions[session_id] = {
                    "id": UUID(session_id),
                    "title": "Conversation",
                    "created_at": now,
                    "updated_at": now
                }
                self._messages[session_id] = []
            
            now = datetime.now(timezone.utc)
            self._messages[session_id].append({
                "role": role,
                "content": content,
                "created_at": now,
                "embedding": embedding
            })
            self._sessions[session_id]["updated_at"] = now
            logger.debug(f"MemoryService: Added message to in-memory session {session_id}")
            return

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
        Excludes the current session to avoid circular context if needed.
        """
        if not query_embedding:
            return ""

        pool = await db.get_pool()
        if pool is None:
            # Python implementation of cosine similarity for fallback context recall
            def dot_product(v1, v2):
                return sum(x * y for x, y in zip(v1, v2))
            def norm(v):
                return math.sqrt(sum(x * x for x in v))

            candidates = []
            for sid, msgs in self._messages.items():
                if current_session_id and sid == current_session_id:
                    continue
                for m in msgs:
                    if m.get("embedding") and m.get("role") == "assistant":
                        candidates.append((m["content"], m["embedding"]))

            if not candidates:
                return ""

            q_norm = norm(query_embedding)
            if q_norm == 0:
                return ""

            scored_candidates = []
            for content, emb in candidates:
                emb_norm = norm(emb)
                if emb_norm == 0:
                    continue
                sim = dot_product(query_embedding, emb) / (q_norm * emb_norm)
                scored_candidates.append((content, sim))

            # Sort by similarity descending
            scored_candidates.sort(key=lambda x: x[1], reverse=True)
            top_matches = scored_candidates[:top_k]

            if not top_matches:
                return ""

            context = "\n---\n".join([f"Past Fact: {c[0][:500]}..." for c in top_matches])
            return f"\n[LONG-TERM MEMORY RECALLED (IN-MEMORY)]\n{context}\n"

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

