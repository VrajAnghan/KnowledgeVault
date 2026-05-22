# knowledge_vault/tests/test_retrieval.py
# ============================================================
# Unit Tests — Query Engine (mocked — no Ollama needed to run)
# Run with: python -m pytest tests/ -v
# ============================================================

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from retrieval.prompt_templates import format_context
from langchain_core.documents import Document


def make_doc(content, source="notes.txt", chunk_index=0):
    return Document(
        page_content=content,
        metadata={"source": source, "chunk_index": chunk_index},
    )


# ── format_context ─────────────────────────────────────────────

class TestFormatContext:
    def test_empty_list_returns_empty_string(self):
        assert format_context([]) == ""

    def test_single_doc_contains_source(self):
        doc = make_doc("The refund window is 30 days.", "policy.pdf", 0)
        result = format_context([doc])
        assert "policy.pdf" in result
        assert "30 days" in result

    def test_multiple_docs_numbered(self):
        docs = [
            make_doc("Content A", "a.txt", 0),
            make_doc("Content B", "b.txt", 1),
        ]
        result = format_context(docs)
        assert "[1]" in result
        assert "[2]" in result

    def test_chunk_index_present(self):
        doc = make_doc("Some content", "doc.pdf", chunk_index=7)
        result = format_context([doc])
        assert "chunk 7" in result


# ── QueryEngine (mocked) ───────────────────────────────────────

class TestQueryEngineMocked:
    """
    Tests the QueryEngine logic without requiring Ollama or ChromaDB.
    All external dependencies are replaced with mocks.
    """

    @patch("retrieval.query_engine.ChatOllama")
    @patch("retrieval.query_engine.VaultVectorStore")
    @patch("retrieval.query_engine.VaultEmbedder")
    def test_query_returns_expected_keys(
        self, mock_embedder, mock_store_cls, mock_ollama_cls
    ):
        """Result dict must always contain answer, sources, duration, context_found."""
        # Wire up mocks
        mock_store = MagicMock()
        mock_store_cls.return_value = mock_store
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = [
            make_doc("Test context content.", "test.pdf", 0)
        ]
        mock_store.get_retriever.return_value = mock_retriever
        mock_store.collection_stats.return_value = {"total_chunks": 5}

        mock_llm = MagicMock()
        mock_llm.return_value = "Mocked answer."
        mock_ollama_cls.return_value = mock_llm

        from retrieval.query_engine import QueryEngine
        engine = QueryEngine()
        engine._chain = MagicMock()
        engine._chain.invoke.return_value = "Mocked answer."

        result = engine.query("What is in my notes?")

        assert "answer"        in result
        assert "sources"       in result
        assert "duration"      in result
        assert "context_found" in result

    @patch("retrieval.query_engine.ChatOllama")
    @patch("retrieval.query_engine.VaultVectorStore")
    @patch("retrieval.query_engine.VaultEmbedder")
    def test_empty_question_handled(
        self, mock_embedder, mock_store_cls, mock_ollama_cls
    ):
        """An empty question must return gracefully without hitting the LLM."""
        mock_store = MagicMock()
        mock_store_cls.return_value = mock_store
        mock_store.get_retriever.return_value = MagicMock()

        from retrieval.query_engine import QueryEngine
        engine = QueryEngine()
        result = engine.query("   ")

        assert result["answer"] == "Please enter a question."
        assert result["sources"] == []
        assert result["context_found"] is False

    @patch("retrieval.query_engine.ChatOllama")
    @patch("retrieval.query_engine.VaultVectorStore")
    @patch("retrieval.query_engine.VaultEmbedder")
    def test_no_context_fallback(
        self, mock_embedder, mock_store_cls, mock_ollama_cls
    ):
        """When retriever returns no docs, context_found should be False."""
        mock_store = MagicMock()
        mock_store_cls.return_value = mock_store
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = []   # No relevant chunks
        mock_store.get_retriever.return_value = mock_retriever

        mock_llm = MagicMock()
        mock_ollama_cls.return_value = mock_llm

        from retrieval.query_engine import QueryEngine
        engine = QueryEngine()

        fallback_chain = MagicMock()
        fallback_chain.invoke.return_value = "No relevant context found."

        with patch.object(engine, "retriever") as mock_ret:
            mock_ret.invoke.return_value = []
            with patch(
                "retrieval.query_engine.NO_CONTEXT_PROMPT"
            ) as mock_prompt:
                mock_prompt.__or__ = MagicMock(return_value=fallback_chain)
                result = engine.query("Tell me about quantum physics")
                assert result["context_found"] is False
                assert result["sources"] == []
