# backend/services/query_rewriter.py
# ============================================================
# Feature 4 — Query Rewriting + Chain-of-Thought Reasoning
# LCEL chain: QueryRewriter → EvidenceEvaluator → AnswerGenerator
# Uses LangChain MultiQueryRetriever for expanded retrieval.
# ============================================================

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path
from typing import List, Optional

from loguru import logger
from pydantic import BaseModel

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config import LLM_OLLAMA_MODEL, LLM_OLLAMA_URL, RETRIEVER_TOP_K


# ── Output models ─────────────────────────────────────────────

class RewrittenQueries(BaseModel):
    queries: List[str]

class EvidenceScore(BaseModel):
    chunk_preview: str
    relevance: float   # 0.0–1.0
    used: bool

class ReasoningTrace(BaseModel):
    rewritten_queries: List[str] = []
    evidence_scores: List[EvidenceScore] = []
    reasoning_summary: str = ""
    duration_ms: float = 0.0


# ── Prompts ───────────────────────────────────────────────────

_REWRITE_SYSTEM = """You are a query expansion expert. 
Given the user's question, generate exactly 3 alternative phrasings that capture different angles, 
terminology, and specificity levels. Return ONLY a JSON object like:
{"queries": ["phrasing 1", "phrasing 2", "phrasing 3"]}
No explanation, no markdown."""

_EVIDENCE_SYSTEM = """You are an evidence evaluator. 
Given a question and a context chunk, rate how relevant the chunk is on a scale 0.0 to 1.0.
Return ONLY a JSON object: {"relevance": 0.75}
0.0 = completely irrelevant, 1.0 = directly answers the question."""

_COT_SYSTEM = """You are a careful reasoning assistant.
First, think step-by-step through the evidence provided.
Then give a clear, well-structured answer with citations to the source documents.
Format your reasoning as:
THINKING: [your step-by-step analysis]
ANSWER: [your final response]"""


# ── Query Rewriter ────────────────────────────────────────────

class QueryRewriterService:
    """
    Implements Feature 4:
    1. Rewrites the query into 3 phrasings
    2. Retrieves context for all phrasings (multi-query fusion)
    3. Evaluates evidence quality per chunk
    4. Generates answer with CoT scratchpad
    """

    def __init__(self):
        self._llm = None

    def _get_llm(self):
        if self._llm is None:
            from langchain_community.llms import Ollama
            self._llm = Ollama(
                model=LLM_OLLAMA_MODEL,
                base_url=LLM_OLLAMA_URL,
                temperature=0.0,
                num_predict=300,
            )
        return self._llm

    # ── Step 1: Rewrite ───────────────────────────────────────

    async def rewrite_query(self, question: str) -> List[str]:
        """Generate 3 alternative query phrasings."""
        try:
            llm = self._get_llm()
            prompt = f"{_REWRITE_SYSTEM}\n\nOriginal question: {question}"
            raw = await asyncio.get_event_loop().run_in_executor(
                None, llm.invoke, prompt
            )
            import json
            text = raw.strip()
            start, end = text.find("{"), text.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(text[start:end])
                queries = data.get("queries", [])
                if queries:
                    return [question] + queries   # original + 3 rewrites
        except Exception as exc:
            logger.warning(f"QueryRewriter: rewrite failed: {exc}")
        return [question]

    # ── Step 2: Multi-query retrieval ─────────────────────────

    async def retrieve_for_queries(
        self, queries: List[str], vector_store
    ) -> List[dict]:
        """
        Retrieve chunks for all query phrasings, deduplicate by content hash.
        """
        seen: set[str] = set()
        all_chunks: List[dict] = []

        for q in queries:
            try:
                docs = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda query=q: vector_store._store.similarity_search(
                        query, k=RETRIEVER_TOP_K
                    ),
                )
                for doc in docs:
                    content_hash = hash(doc.page_content[:200])
                    if content_hash not in seen:
                        seen.add(content_hash)
                        all_chunks.append({
                            "text": doc.page_content,
                            "source": doc.metadata.get("source", "unknown"),
                            "chunk_index": doc.metadata.get("chunk_index", "?"),
                        })
            except Exception as exc:
                logger.warning(f"QueryRewriter: retrieval error for '{q}': {exc}")

        return all_chunks

    # ── Step 3: Evidence evaluation ───────────────────────────

    async def evaluate_evidence(
        self, question: str, chunks: List[dict]
    ) -> List[EvidenceScore]:
        """Score each chunk for relevance to the question."""
        import json

        scores: List[EvidenceScore] = []
        llm = self._get_llm()

        async def score_chunk(chunk: dict) -> EvidenceScore:
            prompt = (
                f"{_EVIDENCE_SYSTEM}\n\n"
                f"Question: {question}\n\n"
                f"Context chunk:\n{chunk['text'][:400]}"
            )
            try:
                raw = await asyncio.get_event_loop().run_in_executor(
                    None, llm.invoke, prompt
                )
                text = raw.strip()
                start, end = text.find("{"), text.rfind("}") + 1
                if start >= 0 and end > start:
                    data = json.loads(text[start:end])
                    rel = float(data.get("relevance", 0.5))
                else:
                    rel = 0.5
            except Exception:
                rel = 0.5

            return EvidenceScore(
                chunk_preview=chunk["text"][:150],
                relevance=rel,
                used=rel >= 0.4,
            )

        # Score top 5 chunks concurrently
        tasks = [score_chunk(c) for c in chunks[:5]]
        scores = list(await asyncio.gather(*tasks))
        return scores

    # ── Step 4: CoT answer generation ────────────────────────

    async def generate_cot_answer(
        self,
        question: str,
        chunks: List[dict],
        evidence_scores: List[EvidenceScore],
    ) -> tuple[str, str]:
        """
        Generate answer with chain-of-thought scratchpad.
        Returns (answer, reasoning_summary).
        """
        # Use only high-relevance chunks
        used_chunks = [
            c for c, es in zip(chunks, evidence_scores) if es.used
        ] or chunks[:3]

        context = "\n\n---\n\n".join(
            f"[{c['source']}]\n{c['text'][:500]}" for c in used_chunks
        )

        prompt = (
            f"{_COT_SYSTEM}\n\n"
            f"Question: {question}\n\n"
            f"Evidence:\n{context}\n\n"
            "Provide your reasoning and answer:"
        )

        try:
            llm = self._get_llm()
            # Use higher token budget for CoT
            from langchain_community.llms import Ollama
            llm_cot = Ollama(
                model=LLM_OLLAMA_MODEL,
                base_url=LLM_OLLAMA_URL,
                temperature=0.1,
                num_predict=600,
            )
            raw = await asyncio.get_event_loop().run_in_executor(
                None, llm_cot.invoke, prompt
            )

            # Parse THINKING / ANSWER sections
            if "ANSWER:" in raw:
                parts = raw.split("ANSWER:", 1)
                reasoning = parts[0].replace("THINKING:", "").strip()
                answer = parts[1].strip()
            else:
                reasoning = ""
                answer = raw.strip()

            return answer, reasoning
        except Exception as exc:
            logger.warning(f"QueryRewriter: CoT generation failed: {exc}")
            return "", ""

    # ── Main entry point ──────────────────────────────────────

    async def run(
        self,
        question: str,
        vector_store,
    ) -> dict:
        """
        Full pipeline: rewrite → retrieve → evaluate → answer.
        Returns dict compatible with QueryResponse schema.
        """
        t0 = time.perf_counter()

        # 1. Rewrite
        queries = await self.rewrite_query(question)

        # 2. Multi-query retrieval
        chunks = await self.retrieve_for_queries(queries, vector_store)

        # 3. Evidence evaluation
        evidence_scores = await self.evaluate_evidence(question, chunks)

        # 4. CoT answer
        answer, reasoning_summary = await self.generate_cot_answer(
            question, chunks, evidence_scores
        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        trace = ReasoningTrace(
            rewritten_queries=queries[1:],  # exclude original
            evidence_scores=evidence_scores,
            reasoning_summary=reasoning_summary,
            duration_ms=elapsed_ms,
        )

        sources = [
            {
                "source": c["source"],
                "chunk_index": c["chunk_index"],
                "preview": c["text"][:200],
            }
            for c in chunks[:5]
        ]

        return {
            "answer": answer,
            "sources": sources,
            "context_found": bool(chunks),
            "duration": elapsed_ms / 1000,
            "reasoning_trace": trace.model_dump(),
        }


# ── Module-level singleton ────────────────────────────────────
query_rewriter_service = QueryRewriterService()
