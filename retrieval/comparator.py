# knowledge_vault/retrieval/comparator.py
from __future__ import annotations

import sys
import time
from pathlib import Path

from langchain_core.output_parsers import StrOutputParser
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import COMPARISON_TOP_K

_COMPARE_TMPL = """You are an expert analyst comparing two documents.

Document A — {source_a}:
{context_a}

Document B — {source_b}:
{context_b}

User's focus: {query}

Write a structured comparison with these sections:

## Similarities
## Key Differences
## Document A Strengths
## Document B Strengths
## Verdict

Comparison:"""


class DocumentComparator:
    def __init__(self, llm, vector_store):
        self.llm = llm
        self.vector_store = vector_store
        self._parser = StrOutputParser()

    def compare(self, source_a, source_b, query="general overview", top_k=COMPARISON_TOP_K):
        start = time.perf_counter()
        logger.info(f"Comparing '{source_a}' vs '{source_b}'")

        docs_a = self._get_chunks(source_a, query, top_k)
        docs_b = self._get_chunks(source_b, query, top_k)

        if not docs_a and not docs_b:
            msg = "Neither document was found in the vault. Please ingest them first."
            return self._err(source_a, source_b, query, msg)
        if not docs_a:
            return self._err(source_a, source_b, query, f"'{source_a}' not found in the vault.")
        if not docs_b:
            return self._err(source_a, source_b, query, f"'{source_b}' not found in the vault.")

        prompt = _COMPARE_TMPL.format(
            source_a=source_a, source_b=source_b,
            context_a=self._fmt(docs_a), context_b=self._fmt(docs_b),
            query=query,
        )

        try:
            comparison = (self.llm | self._parser).invoke(prompt).strip()
        except Exception as exc:
            comparison = f"Comparison failed: {exc}"

        return {
            "comparison": comparison,
            "source_a": source_a, "source_b": source_b, "query": query,
            "duration_s": round(time.perf_counter() - start, 2),
            "chunks_a": len(docs_a), "chunks_b": len(docs_b),
        }

    def _get_chunks(self, source, query, top_k):
        try:
            return self.vector_store._store.similarity_search(
                query=query, k=top_k, filter={"source": source})
        except Exception:
            return []

    def _fmt(self, docs):
        return "\n\n".join(
            f"[Chunk {d.metadata.get('chunk_index', i)}]\n{d.page_content.strip()}"
            for i, d in enumerate(docs, 1))

    @staticmethod
    def _err(sa, sb, q, msg):
        return {"comparison": msg, "source_a": sa, "source_b": sb,
                "query": q, "duration_s": 0.0, "chunks_a": 0, "chunks_b": 0}
