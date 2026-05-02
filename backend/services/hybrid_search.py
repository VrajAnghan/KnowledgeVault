# backend/services/hybrid_search.py
# ============================================================
# Feature 2 — Hybrid Search
# BM25 (keyword) + ChromaDB dense vectors + Cross-Encoder re-ranking
# Reciprocal Rank Fusion (RRF) to merge result lists.
# ============================================================

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import List, Literal, Optional

from loguru import logger
from pydantic import BaseModel

# ── Project root on path ──────────────────────────────────────
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_DIR,
    EMBEDDING_MODEL_NAME,
    RETRIEVER_TOP_K,
)


# ── Pydantic result model ─────────────────────────────────────

class SearchResult(BaseModel):
    source: str
    chunk_index: int | str = "?"
    preview: str
    match_type: Literal["semantic", "keyword", "hybrid"]
    relevance_score: float


# ── RRF (Reciprocal Rank Fusion) ─────────────────────────────

def _reciprocal_rank_fusion(
    ranked_lists: List[List[dict]],
    k: int = 60,
) -> List[dict]:
    """Merge N ranked lists using RRF scoring."""
    scores: dict[str, float] = {}
    data: dict[str, dict] = {}

    for ranked in ranked_lists:
        for rank, doc in enumerate(ranked, start=1):
            uid = f"{doc['source']}::{doc.get('chunk_index', 0)}"
            scores[uid] = scores.get(uid, 0.0) + 1.0 / (k + rank)
            data[uid] = doc

    return sorted(data.values(), key=lambda d: scores[
        f"{d['source']}::{d.get('chunk_index', 0)}"
    ], reverse=True)


# ── Hybrid Search Service ─────────────────────────────────────

class HybridSearchService:
    """
    Executes BM25 + dense vector retrieval in parallel,
    merges with RRF, then re-ranks top-20 with a cross-encoder.
    """

    def __init__(self):
        self._embedder = None
        self._cross_encoder = None
        self._bm25_corpus: List[dict] = []   # [{text, source, chunk_index}, ...]
        self._bm25_index = None

    # ── Lazy loaders ─────────────────────────────────────────

    def _get_embedder(self):
        if self._embedder is None:
            from langchain_huggingface import HuggingFaceEmbeddings
            self._embedder = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL_NAME,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embedder

    def _get_cross_encoder(self):
        if self._cross_encoder is None:
            try:
                from sentence_transformers import CrossEncoder
                self._cross_encoder = CrossEncoder(
                    "cross-encoder/ms-marco-MiniLM-L-6-v2",
                    max_length=512,
                )
                logger.info("HybridSearch: cross-encoder loaded ✓")
            except Exception as exc:
                logger.warning(f"HybridSearch: cross-encoder unavailable: {exc}")
                self._cross_encoder = False
        return self._cross_encoder if self._cross_encoder is not False else None

    def _get_chroma(self):
        import chromadb
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        return client.get_or_create_collection(CHROMA_COLLECTION_NAME)

    # ── BM25 index ────────────────────────────────────────────

    def _build_bm25_index(self, corpus: List[dict]):
        try:
            import bm25s
            texts = [d["text"] for d in corpus]
            tokenized = bm25s.tokenize(texts)
            retriever = bm25s.BM25()
            retriever.index(tokenized)
            self._bm25_corpus = corpus
            self._bm25_index = (retriever, tokenized)
            logger.info(f"HybridSearch: BM25 index built ({len(corpus)} docs)")
        except ImportError:
            logger.warning("HybridSearch: bm25s not installed, keyword search disabled")

    def refresh_bm25_index(self) -> None:
        """Rebuild BM25 index from all ChromaDB chunks. Call post-ingestion."""
        try:
            col = self._get_chroma()
            all_items = col.get(include=["documents", "metadatas"])
            corpus = []
            for i, (doc, meta) in enumerate(
                zip(all_items["documents"], all_items["metadatas"])
            ):
                corpus.append({
                    "text": doc,
                    "source": meta.get("source", "unknown"),
                    "chunk_index": meta.get("chunk_index", i),
                })
            self._build_bm25_index(corpus)
        except Exception as exc:
            logger.warning(f"HybridSearch: BM25 refresh failed: {exc}")

    # ── Retrieval methods ─────────────────────────────────────

    def _dense_retrieve(self, query: str, top_k: int) -> List[dict]:
        """Vector similarity retrieval from ChromaDB."""
        try:
            embedder = self._get_embedder()
            col = self._get_chroma()
            qvec = embedder.embed_query(query)
            results = col.query(
                query_embeddings=[qvec],
                n_results=min(top_k, col.count()),
                include=["documents", "metadatas", "distances"],
            )
            out = []
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                out.append({
                    "text": doc,
                    "source": meta.get("source", "unknown"),
                    "chunk_index": meta.get("chunk_index", "?"),
                    "score": float(1 - dist),
                    "match_type": "semantic",
                })
            return out
        except Exception as exc:
            logger.warning(f"HybridSearch: dense retrieval error: {exc}")
            return []

    def _bm25_retrieve(self, query: str, top_k: int) -> List[dict]:
        """BM25 keyword retrieval."""
        if self._bm25_index is None:
            self.refresh_bm25_index()
        if self._bm25_index is None:
            return []
        try:
            import bm25s
            retriever, _ = self._bm25_index
            tokenized_query = bm25s.tokenize([query])
            results, scores = retriever.retrieve(tokenized_query, k=min(top_k, len(self._bm25_corpus)))
            out = []
            for doc_idx, score in zip(results[0], scores[0]):
                corpus_entry = self._bm25_corpus[doc_idx]
                out.append({
                    **corpus_entry,
                    "score": float(score),
                    "match_type": "keyword",
                })
            return out
        except Exception as exc:
            logger.warning(f"HybridSearch: BM25 retrieval error: {exc}")
            return []

    def _graph_retrieve(self, query: str) -> List[str]:
        """Fetch related context from Neo4j by extracting query entities."""
        from config import GRAPH_ENRICHMENT_ENABLED
        if not GRAPH_ENRICHMENT_ENABLED:
            return []
        
        try:
            from backend.services.graph_service import graph_service
            # Simple heuristic: nouns/capitalized words as potential entities
            import re
            potential_entities = re.findall(r'\b[A-Z][a-z]+\b', query)
            if not potential_entities:
                return []
            
            return graph_service.query_related_context(potential_entities)
        except Exception as exc:
            logger.warning(f"HybridSearch: Graph retrieval error: {exc}")
            return []

    def _cross_encode_rerank(
        self, query: str, candidates: List[dict], top_k: int
    ) -> List[dict]:
        """Re-rank candidates with cross-encoder. Falls back to score sort."""
        ce = self._get_cross_encoder()
        if ce is None or not candidates:
            return candidates[:top_k]
        try:
            pairs = [(query, c["text"]) for c in candidates]
            scores = ce.predict(pairs, show_progress_bar=False)
            for i, score in enumerate(scores):
                candidates[i]["relevance_score"] = float(score)
            reranked = sorted(candidates, key=lambda x: x.get("relevance_score", 0), reverse=True)
            return reranked[:top_k]
        except Exception as exc:
            logger.warning(f"HybridSearch: cross-encoder rerank error: {exc}")
            return candidates[:top_k]

    # ── Public API ────────────────────────────────────────────

    async def search(
        self,
        query: str,
        top_k: int = RETRIEVER_TOP_K,
        mode: Literal["semantic", "keyword", "hybrid"] = "hybrid",
        pre_rerank_k: int = 20,
    ) -> dict:
        """
        Run hybrid search and return ranked results + graph context.
        """
        loop = asyncio.get_event_loop()

        # Step 1: Vector/BM25 retrieval
        if mode == "semantic":
            candidates = await loop.run_in_executor(
                None, self._dense_retrieve, query, pre_rerank_k
            )
        elif mode == "keyword":
            candidates = await loop.run_in_executor(
                None, self._bm25_retrieve, query, pre_rerank_k
            )
        else:  # hybrid — parallel retrieval + RRF
            dense_fut = loop.run_in_executor(None, self._dense_retrieve, query, pre_rerank_k)
            bm25_fut = loop.run_in_executor(None, self._bm25_retrieve, query, pre_rerank_k)
            dense_results, bm25_results = await asyncio.gather(dense_fut, bm25_fut)

            # Tag match type before fusion
            dense_results = [{**r, "match_type": "semantic"} for r in dense_results]
            bm25_results = [{**r, "match_type": "keyword"} for r in bm25_results]

            # RRF merge, then mark as hybrid
            merged = _reciprocal_rank_fusion([dense_results, bm25_results])
            for r in merged:
                r["match_type"] = "hybrid"
            candidates = merged

        # Step 2: Parallel Graph context retrieval
        graph_fut = loop.run_in_executor(None, self._graph_retrieve, query)
        
        # Step 3: Cross-encoder re-ranking
        reranked = await loop.run_in_executor(
            None, self._cross_encode_rerank, query, candidates, top_k
        )
        
        graph_facts = await graph_fut

        return {
            "results": [
                SearchResult(
                    source=r.get("source", "unknown"),
                    chunk_index=r.get("chunk_index", "?"),
                    preview=r.get("text", "")[:300],
                    match_type=r.get("match_type", "hybrid"),
                    relevance_score=round(r.get("relevance_score", r.get("score", 0.0)), 4),
                )
                for r in reranked
            ],
            "graph_context": graph_facts
        }


# ── Module-level singleton ────────────────────────────────────
hybrid_search_service = HybridSearchService()
