# backend/routes/chat.py
# ============================================================
# Chat Routes — /api/query and /api/query/stream
# Feature 4: optional chain-of-thought (enable_cot)
# Feature 11: semantic cache check before LLM call
# ============================================================

from __future__ import annotations

import hashlib
import json
import time
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.models.schemas import QueryRequest, QueryResponse, ReasoningTrace
from backend.services.engine import engine_service

router = APIRouter(prefix="/api", tags=["chat"])


def _embed_query(question: str) -> list:
    """Embed the query for cache lookup. Returns [] on failure."""
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        import sys
        from pathlib import Path
        _ROOT = Path(__file__).resolve().parents[2]
        if str(_ROOT) not in sys.path:
            import sys as _sys
            _sys.path.insert(0, str(_ROOT))
        from config import EMBEDDING_MODEL_NAME
        embedder = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL_NAME,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        return embedder.embed_query(question)
    except Exception:
        return []


@router.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    """
    Non-streaming RAG query. Supports:
    - Feature 4: chain-of-thought when enable_cot=true
    - Feature 11: semantic cache (L1 → L2 → L3 LLM)
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    t0 = time.perf_counter()
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    # ── Feature 11: Semantic cache check ─────────────────────
    embedding = []
    cache_hit = False
    cache_tier = None

    try:
        from backend.services.semantic_cache import semantic_cache
        embedding = _embed_query(req.question)
        if embedding:
            cached = semantic_cache.get(embedding)
            if cached:
                latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                return QueryResponse(
                    answer=cached.get("answer", ""),
                    sources=cached.get("sources", []),
                    duration=cached.get("duration", 0.0),
                    context_found=cached.get("context_found", False),
                    followups=cached.get("followups", []),
                    cache_hit=True,
                    cache_tier=cached.get("cache_tier", "L1"),
                    latency_ms=latency_ms,
                )
    except Exception:
        pass  # cache failures must never block the query

    # ── Phase 2: Agentic Research path ────────────────────────
    if req.enable_agentic:
        try:
            from backend.services.agentic_research import agentic_research_service
            agentic_result = await agentic_research_service.run(
                question=req.question,
                vector_store=engine.vector_store,
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)

            trace_data = agentic_result.get("reasoning_trace", {})
            reasoning_trace = ReasoningTrace(**trace_data) if trace_data else None

            response = QueryResponse(
                answer=agentic_result.get("answer", ""),
                sources=agentic_result.get("sources", []),
                duration=agentic_result.get("duration", 0.0),
                context_found=agentic_result.get("context_found", False),
                followups=[],
                cache_hit=False,
                latency_ms=latency_ms,
                reasoning_trace=reasoning_trace,
            )

            # Cache the Agentic response
            _store_in_cache(embedding, response)
            return response
        except Exception as exc:
            from loguru import logger
            logger.warning(f"Agentic failed, falling back to standard: {exc}")

    # ── Feature 4: Chain-of-Thought path ─────────────────────
    if req.enable_cot:
        try:
            from backend.services.query_rewriter import query_rewriter_service
            cot_result = await query_rewriter_service.run(
                question=req.question,
                vector_store=engine.vector_store,
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)

            trace_data = cot_result.get("reasoning_trace", {})
            reasoning_trace = ReasoningTrace(**trace_data) if trace_data else None

            response = QueryResponse(
                answer=cot_result.get("answer", ""),
                sources=cot_result.get("sources", []),
                duration=cot_result.get("duration", 0.0),
                context_found=cot_result.get("context_found", False),
                followups=[],
                cache_hit=False,
                latency_ms=latency_ms,
                reasoning_trace=reasoning_trace,
            )

            # Cache the CoT response
            _store_in_cache(embedding, response)
            return response
        except Exception as exc:
            from loguru import logger
            logger.warning(f"CoT failed, falling back to standard: {exc}")

    # ── Standard RAG path ─────────────────────────────────────
    history = None
    if req.chat_history:
        history = [{"role": m.role, "content": m.content} for m in req.chat_history]

    result = engine.query(req.question, chat_history=history)

    followups = []
    if result.get("answer", "").strip():
        followups = engine.suggest_followups(req.question, result["answer"])

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

    response = QueryResponse(
        answer=result.get("answer", ""),
        sources=[
            {"source": s["source"], "chunk_index": s.get("chunk_index", "?"),
             "preview": s.get("preview", "")}
            for s in result.get("sources", [])
        ],
        duration=result.get("duration", 0.0),
        context_found=result.get("context_found", False),
        followups=followups,
        cache_hit=False,
        latency_ms=latency_ms,
    )

    # Store in cache
    _store_in_cache(embedding, response)
    return response


def _store_in_cache(embedding: list, response: QueryResponse) -> None:
    """Store a response in the semantic cache. Safe — never raises."""
    if not embedding or not response.answer.strip():
        return
    try:
        from backend.services.semantic_cache import semantic_cache
        key = hashlib.md5(str(embedding[:5]).encode()).hexdigest()
        semantic_cache.set(
            key=key,
            embedding=embedding,
            payload={
                "answer": response.answer,
                "sources": [s.model_dump() if hasattr(s, "model_dump") else s
                             for s in response.sources],
                "duration": response.duration,
                "context_found": response.context_found,
                "followups": response.followups,
            },
        )
    except Exception:
        pass


@router.post("/query/stream")
async def query_stream(req: QueryRequest):
    """SSE streaming RAG query. Streams tokens as they arrive."""
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    from backend.services.memory_service import memory_service
    
    # ── Phase 2: Session Management ──────────────────────────
    session_id = req.session_id
    if not session_id:
        session_id = await memory_service.create_session(title=req.question[:50])

    history = None
    if req.chat_history:
        history = [{"role": m.role, "content": m.content} for m in req.chat_history]

    # Get embedding for cache, memory, and persistence
    embedding = _embed_query(req.question)
    
    # Save user message immediately (fire-and-forget-ish)
    await memory_service.add_message(session_id, "user", req.question, embedding)

    # Check cache first
    try:
        from backend.services.semantic_cache import semantic_cache
        if embedding:
            cached = semantic_cache.get(embedding)
            if cached:
                def cache_event_generator():
                    yield f"data: {json.dumps({'type': 'cache_hit', 'tier': cached.get('cache_tier', 'L1'), 'session_id': session_id})}\n\n"
                    yield f"data: {json.dumps({'type': 'sources', 'sources': cached.get('sources', [])})}\n\n"
                    answer = cached.get("answer", "")
                    for chunk in [answer[i:i+20] for i in range(0, len(answer), 20)]:
                        yield f"data: {json.dumps({'type': 'token', 'token': chunk})}\n\n"
                    yield f"data: {json.dumps({'type': 'done', 'followups': cached.get('followups', []), 'cache_hit': True})}\n\n"

                return StreamingResponse(
                    cache_event_generator(),
                    media_type="text/event-stream",
                    headers={"X-Session-ID": session_id},
                )
    except Exception:
        pass

    # Recall past context from Memory
    recalled_context = ""
    if embedding:
        recalled_context = await memory_service.recall_context(embedding, current_session_id=session_id)
    
    # Injected long-term memory into the question if found
    augmented_question = req.question
    if recalled_context:
        augmented_question = f"{recalled_context}\n\nCurrent Question: {req.question}"

    # ── Phase 2: Agentic handling in streaming ────────────────
    if req.enable_agentic:
        try:
            from backend.services.agentic_research import agentic_research_service
            agentic_result = await agentic_research_service.run(
                question=augmented_question,
                vector_store=engine.vector_store,
            )
            
            trace_data = agentic_result.get("reasoning_trace", {})

            def agentic_event_generator():
                yield f"data: {json.dumps({'type': 'session_id', 'session_id': session_id})}\n\n"
                sources = agentic_result.get("sources", [])
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                
                answer = agentic_result.get("answer", "")
                
                # Save assistant message
                asyncio.create_task(memory_service.add_message(session_id, "assistant", answer))

                for chunk in [answer[i:i+20] for i in range(0, len(answer), 20)]:
                    yield f"data: {json.dumps({'type': 'token', 'token': chunk})}\n\n"
                    
                followups = []
                if answer.strip():
                    followups = engine.suggest_followups(req.question, answer)
                
                yield f"data: {json.dumps({'type': 'done', 'followups': followups, 'cache_hit': False, 'reasoning_trace': trace_data})}\n\n"

            return StreamingResponse(
                agentic_event_generator(),
                media_type="text/event-stream",
            )
        except Exception as exc:
            logger.warning(f"Agentic stream failed: {exc}")

    # ── Feature 4: CoT handling in streaming ────────────────
    if req.enable_cot:
        try:
            from backend.services.query_rewriter import query_rewriter_service
            cot_result = await query_rewriter_service.run(
                question=augmented_question,
                vector_store=engine.vector_store,
            )
            
            trace_data = cot_result.get("reasoning_trace", {})

            def cot_event_generator():
                yield f"data: {json.dumps({'type': 'session_id', 'session_id': session_id})}\n\n"
                sources = cot_result.get("sources", [])
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"
                
                answer = cot_result.get("answer", "")
                asyncio.create_task(memory_service.add_message(session_id, "assistant", answer))

                for chunk in [answer[i:i+20] for i in range(0, len(answer), 20)]:
                    yield f"data: {json.dumps({'type': 'token', 'token': chunk})}\n\n"
                    
                followups = []
                if answer.strip():
                    followups = engine.suggest_followups(req.question, answer)
                
                yield f"data: {json.dumps({'type': 'done', 'followups': followups, 'cache_hit': False, 'reasoning_trace': trace_data})}\n\n"

            return StreamingResponse(
                cot_event_generator(),
                media_type="text/event-stream",
            )
        except Exception as exc:
            logger.warning(f"CoT stream failed: {exc}")

    # Non-streaming query to get sources first
    result = engine.query(augmented_question, chat_history=history)
    sources = result.get("sources", [])

    def event_generator():
        yield f"data: {json.dumps({'type': 'session_id', 'session_id': session_id})}\n\n"
        yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

        full_answer = ""
        for token in engine.stream_query(augmented_question, chat_history=history):
            full_answer += token
            yield f"data: {json.dumps({'type': 'token', 'token': token})}\n\n"

        asyncio.create_task(memory_service.add_message(session_id, "assistant", full_answer))
        
        followups = engine.suggest_followups(req.question, full_answer)
        yield f"data: {json.dumps({'type': 'done', 'followups': followups, 'cache_hit': False})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )
