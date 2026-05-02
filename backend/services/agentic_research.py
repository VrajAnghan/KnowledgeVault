# backend/services/agentic_research.py
# ============================================================
# Phase 2 — Agentic Research Mode
# Multi-actor workflow using LangGraph for deep research.
# ============================================================

from __future__ import annotations

import asyncio
import json
import time
from typing import Annotated, Dict, List, Any

from loguru import logger
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langchain_community.chat_models import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config import LLM_OLLAMA_MODEL, LLM_OLLAMA_URL, RETRIEVER_TOP_K


# ── Schemas ───────────────────────────────────────────────────

class ResearchState(TypedDict):
    question: str
    sub_queries: List[str]
    memos: List[Dict[str, Any]]
    sources: List[Dict[str, Any]]
    final_answer: str
    duration_ms: float
    start_time: float


# ── Prompts ───────────────────────────────────────────────────

_ORCHESTRATOR_SYSTEM = """You are a master research orchestrator.
Your goal is to break down a complex user question into 1 to 3 focused sub-queries that can be researched independently.
If the question is simple, just return the original question as the only sub-query.
Return ONLY a JSON object: {"sub_queries": ["query 1", "query 2"]}"""

_MEMO_SYSTEM = """You are a diligent researcher. 
Given a specific sub-query and a set of context chunks, write a concise summary (memo) answering the sub-query based ONLY on the context.
If the context doesn't contain the answer, say "No relevant information found."
DO NOT hallucinate."""

_SYNTHESIZER_SYSTEM = """You are an expert synthesizer.
Given a user's original question and several research memos containing facts from our knowledge base, synthesize a comprehensive, well-structured final answer.
Cite your sources implicitly based on the memos.
If the memos say no information is found, answer that you don't have enough information."""


# ── Nodes ─────────────────────────────────────────────────────

class AgenticResearchService:
    def __init__(self):
        self._llm = None
        self._llm_json = None
        self.graph = self._build_graph()

    def _get_llm(self, format=""):
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=LLM_OLLAMA_MODEL,
            base_url=LLM_OLLAMA_URL,
            temperature=0.0,
            format=format
        )

    async def orchestrator_node(self, state: ResearchState) -> dict:
        """Analyzes the question and generates sub-queries."""
        llm = self._get_llm(format="json")
        messages = [
            SystemMessage(content=_ORCHESTRATOR_SYSTEM),
            HumanMessage(content=f"Question: {state['question']}")
        ]
        try:
            raw = await asyncio.to_thread(llm.invoke, messages)
            data = json.loads(raw.content)
            queries = data.get("sub_queries", [state["question"]])
            # Cap at 3 to prevent extreme latency
            queries = queries[:3]
        except Exception as e:
            logger.warning(f"Orchestrator failed: {e}")
            queries = [state["question"]]
        
        return {"sub_queries": queries}

    async def researcher_node(self, state: ResearchState) -> dict:
        """Runs vector search and generates a memo for each sub-query."""
        queries = state["sub_queries"]
        # In a real deployed LangGraph, we'd use Map-Reduce fan-out with Send().
        # Here, we'll manually gather tasks to avoid complex Send() API if using older LangGraph versions.
        
        vector_store = self._vector_store_ref
        llm = self._get_llm()
        
        async def research_query(q: str):
            try:
                # Retrieve chunks
                docs = await asyncio.to_thread(
                    vector_store._store.similarity_search, q, k=RETRIEVER_TOP_K
                )
                
                chunks = []
                context_str = ""
                for doc in docs:
                    text = doc.page_content
                    src = doc.metadata.get("source", "unknown")
                    idx = doc.metadata.get("chunk_index", "?")
                    chunks.append({"source": src, "chunk_index": idx, "preview": text[:200], "text": text})
                    context_str += f"[{src}]\n{text[:500]}\n\n"
                
                # Generate memo
                messages = [
                    SystemMessage(content=_MEMO_SYSTEM),
                    HumanMessage(content=f"Sub-query: {q}\n\nContext:\n{context_str}")
                ]
                raw = await asyncio.to_thread(llm.invoke, messages)
                
                return {
                    "query": q,
                    "memo": raw.content.strip(),
                    "chunks": chunks
                }
            except Exception as e:
                logger.warning(f"Researcher failed for '{q}': {e}")
                return {"query": q, "memo": "Failed to research.", "chunks": []}

        results = await asyncio.gather(*(research_query(q) for q in queries))
        
        memos = []
        sources = []
        seen_hashes = set()
        
        for r in results:
            memos.append({"query": r["query"], "memo": r["memo"]})
            for c in r["chunks"]:
                chash = hash(c["text"])
                if chash not in seen_hashes:
                    seen_hashes.add(chash)
                    sources.append({
                        "source": c["source"],
                        "chunk_index": c["chunk_index"],
                        "preview": c["preview"]
                    })
        
        # Keep top 8 sources max
        return {"memos": memos, "sources": sources[:8]}

    async def synthesizer_node(self, state: ResearchState) -> dict:
        """Synthesizes the final answer from all memos."""
        memos = state["memos"]
        
        memos_str = "\n\n".join(f"Query: {m['query']}\nFindings: {m['memo']}" for m in memos)
        
        messages = [
            SystemMessage(content=_SYNTHESIZER_SYSTEM),
            HumanMessage(content=f"Original Question: {state['question']}\n\nResearch Memos:\n{memos_str}\n\nSynthesize a final answer.")
        ]
        
        llm = self._get_llm()
        raw = await asyncio.to_thread(llm.invoke, messages)
        
        duration = (time.perf_counter() - state["start_time"]) * 1000
        return {"final_answer": raw.content.strip(), "duration_ms": duration}

    def _build_graph(self):
        workflow = StateGraph(ResearchState)
        
        workflow.add_node("orchestrator", self.orchestrator_node)
        workflow.add_node("researcher", self.researcher_node)
        workflow.add_node("synthesizer", self.synthesizer_node)
        
        workflow.add_edge(START, "orchestrator")
        workflow.add_edge("orchestrator", "researcher")
        workflow.add_edge("researcher", "synthesizer")
        workflow.add_edge("synthesizer", END)
        
        return workflow.compile()

    async def run(self, question: str, vector_store) -> dict:
        """Execute the agentic research graph."""
        self._vector_store_ref = vector_store
        
        initial_state = {
            "question": question,
            "sub_queries": [],
            "memos": [],
            "sources": [],
            "final_answer": "",
            "start_time": time.perf_counter(),
            "duration_ms": 0.0
        }
        
        # Run graph
        final_state = await self.graph.ainvoke(initial_state)
        
        # Format response
        trace = {
            "rewritten_queries": final_state.get("sub_queries", []),
            "reasoning_summary": json.dumps(final_state.get("memos", []), indent=2),
            "evidence_scores": [],
            "duration_ms": final_state.get("duration_ms", 0.0)
        }
        
        return {
            "answer": final_state.get("final_answer", ""),
            "sources": final_state.get("sources", []),
            "context_found": len(final_state.get("sources", [])) > 0,
            "duration": final_state.get("duration_ms", 0.0) / 1000.0,
            "reasoning_trace": trace,
        }

# Module singleton
agentic_research_service = AgenticResearchService()
