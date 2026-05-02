# knowledge_vault/retrieval/summarizer.py
# ============================================================
# Smart Summarization Engine — The Knowledge Vault
#
# Retrieves the most representative chunks from a document
# and uses the LLM to generate three types of summaries:
#   - short:     2-3 sentence executive summary
#   - bullets:   key points as bullet list
#   - highlights: named entities, dates, and critical facts
# ============================================================

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Literal

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import SUMMARIZE_MAX_TOKENS, SUMMARIZE_TOP_K

SummaryMode = Literal["short", "bullets", "highlights"]

# ── Prompt Templates ──────────────────────────────────────────

_SHORT_TMPL = """You are an expert summarizer. Read the following document excerpts and produce a clear, concise executive summary in 2-3 sentences. Focus on the main topic, key arguments, and conclusions.

Document: {source}

Excerpts:
{context}

Executive Summary (2-3 sentences):"""

_BULLETS_TMPL = """You are an expert summarizer. Read the following document excerpts and produce 5-8 key bullet points. Each bullet should be one line, starting with "• ".

Document: {source}

Excerpts:
{context}

Key Points:"""

_HIGHLIGHTS_TMPL = """You are an expert analyst. Read the following document excerpts and extract the most important facts, figures, dates, names, and conclusions. Format as a structured list with short headings.

Document: {source}

Excerpts:
{context}

Key Highlights (facts, figures, names, dates, conclusions):"""


class DocumentSummarizer:
    """
    Generates structured summaries of indexed documents.

    Requires:
      - An initialized Ollama LLM instance
      - A LangChain retriever (from VaultVectorStore)
    """

    def __init__(self, llm, retriever):
        self.llm = llm
        self.retriever = retriever
        self._parser = StrOutputParser()

    def summarize(
        self,
        source_name: str,
        mode: SummaryMode = "short",
        top_k: int = SUMMARIZE_TOP_K,
    ) -> dict:
        """
        Generate a summary of the given document.

        Args:
            source_name: The document filename (as stored in metadata.source).
            mode:        "short", "bullets", or "highlights".
            top_k:       Number of chunks to retrieve for summarization.

        Returns:
            Dict with keys: summary, mode, source, duration_s, chunks_used.
        """
        start = time.perf_counter()
        logger.info(f"Summarizing '{source_name}' (mode={mode})")

        # Retrieve representative chunks using a generic summary query
        query = f"What is {source_name} about? Main topics and key points."
        docs = self.retriever.invoke(query)

        # Filter to only chunks from the requested source
        source_docs = [d for d in docs if d.metadata.get("source") == source_name]

        # If filtering leaves nothing (source not yet in top_k), widen search
        if not source_docs:
            # Use all retrieved docs as fallback
            source_docs = docs

        if not source_docs:
            return {
                "summary":    "No content found for this document in the vault. Please ingest it first.",
                "mode":       mode,
                "source":     source_name,
                "duration_s": 0.0,
                "chunks_used": 0,
            }

        context = self._format_context(source_docs[:top_k])

        # Select prompt template
        tmpl = {
            "short":      _SHORT_TMPL,
            "bullets":    _BULLETS_TMPL,
            "highlights": _HIGHLIGHTS_TMPL,
        }.get(mode, _SHORT_TMPL)

        prompt = tmpl.format(source=source_name, context=context)

        try:
            raw = (self.llm | self._parser).invoke(prompt)
            summary = raw.strip()
        except Exception as exc:
            logger.error(f"Summarization failed: {exc}")
            summary = f"Summarization failed: {exc}"

        duration = round(time.perf_counter() - start, 2)
        logger.info(f"Summary generated in {duration}s ({len(source_docs)} chunks)")

        return {
            "summary":     summary,
            "mode":        mode,
            "source":      source_name,
            "duration_s":  duration,
            "chunks_used": len(source_docs),
        }

    def _format_context(self, docs: list) -> str:
        parts = []
        for i, doc in enumerate(docs, 1):
            chunk = doc.metadata.get("chunk_index", i)
            parts.append(f"[Chunk {chunk}]\n{doc.page_content.strip()}")
        return "\n\n---\n\n".join(parts)
