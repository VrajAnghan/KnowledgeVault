# backend/services/doc_intelligence.py
# ============================================================
# Feature 5 — Document Intelligence
# Auto-tagging, metadata extraction, entity recognition,
# sentiment, and document type classification.
# Runs as an async background task post-ingestion.
# ============================================================

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from loguru import logger
from pydantic import BaseModel, Field

# ── Project root on path ──────────────────────────────────────
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from config import LLM_OLLAMA_MODEL, LLM_OLLAMA_URL

# ── Pydantic output model ─────────────────────────────────────


class DocumentMetadata(BaseModel):
    """Structured metadata extracted from a document by the LLM."""

    tags: List[str] = Field(
        default_factory=list,
        description="3–8 key topic tags, lowercase, no spaces (use hyphens)",
    )
    doc_type: str = Field(
        default="unknown",
        description=(
            "Document type: one of [research-paper, contract, report, "
            "news-article, tutorial, reference, email, other]"
        ),
    )
    entities: dict = Field(
        default_factory=dict,
        description=(
            "Named entities grouped by type. Keys: people, organizations, "
            "locations, dates. Each value is a list of strings."
        ),
    )
    summary: str = Field(
        default="",
        description="A concise 2-sentence summary of the document's main content.",
    )
    sentiment: str = Field(
        default="neutral",
        description="Overall document sentiment: one of [positive, negative, neutral, mixed]",
    )


# ── Extraction prompt ─────────────────────────────────────────

_SYSTEM_PROMPT = """You are a document intelligence assistant. 
Analyze the document excerpt and return ONLY a valid JSON object with these exact fields:
- tags: array of 3-8 lowercase topic tags (use hyphens, not spaces)
- doc_type: one of [research-paper, contract, report, news-article, tutorial, reference, email, other]
- entities: object with keys "people", "organizations", "locations", "dates" (each an array of strings)
- summary: exactly 2 sentences summarizing the document
- sentiment: one of [positive, negative, neutral, mixed]

Return ONLY the JSON object, no markdown, no explanation."""

_USER_PROMPT_TEMPLATE = """Document title: {title}
Document type hint: {file_type}

Content excerpt (first ~2000 chars):
{excerpt}

Return the JSON metadata object now:"""


# ── Extraction service ────────────────────────────────────────


class DocIntelligenceService:
    """
    Async document metadata extraction using Ollama + structured output.
    Falls back to safe defaults if extraction fails — never crashes ingestion.
    """

    def __init__(self):
        self._llm = None

    def _get_llm(self):
        """Lazy-init LLM to avoid blocking import."""
        if self._llm is None:
            from langchain_community.llms import Ollama

            self._llm = Ollama(
                model=LLM_OLLAMA_MODEL,
                base_url=LLM_OLLAMA_URL,
                temperature=0.0,
                num_predict=512,
            )
        return self._llm

    async def extract_metadata(
        self,
        source: str,
        file_type: str,
        text_chunks: List[str],
    ) -> DocumentMetadata:
        """
        Run LLM extraction on the first N chars of the document.
        Returns a DocumentMetadata Pydantic model.
        """
        # Build excerpt from first 2 chunks (~2000 chars)
        excerpt = "\n\n".join(text_chunks[:2])[:2000]
        title = Path(source).stem.replace("_", " ").replace("-", " ").title()

        prompt = _USER_PROMPT_TEMPLATE.format(
            title=title,
            file_type=file_type,
            excerpt=excerpt,
        )

        try:
            import asyncio

            llm = self._get_llm()
            # Run sync LLM call in thread pool to keep FastAPI non-blocking
            full_prompt = f"{_SYSTEM_PROMPT}\n\n{prompt}"
            raw = await asyncio.get_event_loop().run_in_executor(
                None, llm.invoke, full_prompt
            )
            metadata = self._parse_llm_output(raw)
            logger.info(
                f"DocIntelligence: extracted metadata for '{source}' "
                f"tags={metadata.tags} type={metadata.doc_type}"
            )
            return metadata
        except Exception as exc:
            logger.warning(f"DocIntelligence: extraction failed for '{source}': {exc}")
            return DocumentMetadata(summary=f"Document: {title}")

    def _parse_llm_output(self, raw: str) -> DocumentMetadata:
        """Parse LLM JSON output, handling markdown fences."""
        text = raw.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(
                ln for ln in lines if not ln.startswith("```")
            ).strip()

        # Find the JSON object
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            text = text[start:end]

        data = json.loads(text)
        return DocumentMetadata(**data)

    @staticmethod
    def compute_version_hash(source: str, chunk_count: int) -> str:
        """Deterministic hash for cache invalidation."""
        raw = f"{source}:{chunk_count}"
        return hashlib.md5(raw.encode()).hexdigest()


# ── DB persistence ────────────────────────────────────────────


async def upsert_document_metadata(
    source: str,
    file_type: str,
    chunk_count: int,
    metadata: DocumentMetadata,
    version_hash: str,
) -> None:
    """
    Upsert document row with extracted metadata into PostgreSQL.
    Silently skips if DB is unavailable.
    """
    try:
        from backend.services.db import get_pool

        pool = await get_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO documents
                    (source, file_type, chunk_count, tags, doc_type,
                     entities, summary, sentiment, version_hash, metadata)
                VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8, $9, $10::jsonb)
                ON CONFLICT (source) DO UPDATE SET
                    file_type    = EXCLUDED.file_type,
                    chunk_count  = EXCLUDED.chunk_count,
                    tags         = EXCLUDED.tags,
                    doc_type     = EXCLUDED.doc_type,
                    entities     = EXCLUDED.entities::jsonb,
                    summary      = EXCLUDED.summary,
                    sentiment    = EXCLUDED.sentiment,
                    version_hash = EXCLUDED.version_hash,
                    metadata     = EXCLUDED.metadata::jsonb,
                    updated_at   = CURRENT_TIMESTAMP
                """,
                source,
                file_type,
                chunk_count,
                metadata.tags,
                metadata.doc_type,
                json.dumps(metadata.entities),
                metadata.summary,
                metadata.sentiment,
                version_hash,
                json.dumps({}),
            )
        logger.info(f"DB: upserted document metadata for '{source}'")
    except Exception as exc:
        logger.warning(f"DB: failed to upsert document metadata: {exc}")


# ── Module-level singleton ────────────────────────────────────
doc_intelligence_service = DocIntelligenceService()
