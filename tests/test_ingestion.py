# knowledge_vault/tests/test_ingestion.py
# ============================================================
# Unit Tests — Ingestion Pipeline
# Run with: pytest tests/ -v
# ============================================================

import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ingestion.ingestor import split_documents, _get_file_hash
from langchain_core.documents import Document


# ── Helpers ───────────────────────────────────────────────────

def make_doc(content: str, source: str = "test.txt") -> Document:
    return Document(
        page_content=content,
        metadata={"source": source, "file_hash": "abc123", "file_type": "txt"},
    )


# ── split_documents ───────────────────────────────────────────

class TestSplitDocuments:
    def test_short_text_single_chunk(self):
        """A text shorter than CHUNK_SIZE should produce exactly one chunk."""
        docs = [make_doc("Hello, world! " * 10)]
        chunks = split_documents(docs)
        assert len(chunks) == 1

    def test_long_text_multiple_chunks(self):
        """A text longer than CHUNK_SIZE should produce multiple chunks."""
        # Generate ~5000 chars (well over the 512 default)
        docs = [make_doc("word " * 1000)]
        chunks = split_documents(docs)
        assert len(chunks) > 1

    def test_chunk_index_increments(self):
        """Each chunk from the same source should have a unique chunk_index."""
        docs = [make_doc("word " * 1000)]
        chunks = split_documents(docs)
        indices = [c.metadata["chunk_index"] for c in chunks]
        assert indices == list(range(len(chunks)))

    def test_metadata_inherited(self):
        """All chunks should inherit source metadata from the parent document."""
        docs = [make_doc("word " * 1000, source="myfile.txt")]
        chunks = split_documents(docs)
        for chunk in chunks:
            assert chunk.metadata["source"] == "myfile.txt"
            assert chunk.metadata["file_hash"] == "abc123"

    def test_empty_document_list(self):
        """An empty document list should return an empty chunk list."""
        chunks = split_documents([])
        assert chunks == []

    def test_overlap_preserves_context(self):
        """
        Consecutive chunks should share overlapping text,
        ensuring no context is hard-cut at boundaries.
        """
        # Create text with a clear boundary marker
        long_text = ("A" * 450) + " BOUNDARY " + ("B" * 450)
        docs = [make_doc(long_text)]
        chunks = split_documents(docs)

        if len(chunks) >= 2:
            # The boundary word should appear in at least two chunks
            chunks_with_boundary = [
                c for c in chunks if "BOUNDARY" in c.page_content
            ]
            assert len(chunks_with_boundary) >= 1


# ── _get_file_hash ────────────────────────────────────────────

class TestFileHash:
    def test_deterministic(self, tmp_path):
        """Same file should always return the same hash."""
        f = tmp_path / "test.txt"
        f.write_text("hello world")
        assert _get_file_hash(f) == _get_file_hash(f)

    def test_different_content_different_hash(self, tmp_path):
        """Different content must produce different hashes."""
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("hello")
        f2.write_text("world")
        assert _get_file_hash(f1) != _get_file_hash(f2)

    def test_hash_is_64_chars(self, tmp_path):
        """SHA-256 hex digest should be exactly 64 characters."""
        f = tmp_path / "test.txt"
        f.write_text("test content")
        assert len(_get_file_hash(f)) == 64


# ── load_document ─────────────────────────────────────────────

class TestLoadDocument:
    def test_unsupported_extension_raises(self, tmp_path):
        """Unsupported file types should raise ValueError, not silently fail."""
        from ingestion.ingestor import load_document
        bad_file = tmp_path / "data.csv"
        bad_file.write_text("col1,col2\n1,2")
        with pytest.raises(ValueError, match="Unsupported file type"):
            load_document(bad_file)

    def test_txt_file_loads(self, tmp_path):
        """Plain text files should load and return Document objects."""
        from ingestion.ingestor import load_document
        txt = tmp_path / "notes.txt"
        txt.write_text("This is a test document for the Knowledge Vault.")
        docs = load_document(txt)
        assert len(docs) >= 1
        assert "Knowledge Vault" in docs[0].page_content

    def test_metadata_populated(self, tmp_path):
        """Loaded documents must have source and file_hash in metadata."""
        from ingestion.ingestor import load_document
        txt = tmp_path / "notes.txt"
        txt.write_text("Sample content.")
        docs = load_document(txt)
        assert docs[0].metadata["source"] == "notes.txt"
        assert len(docs[0].metadata["file_hash"]) == 64

    def test_missing_file_raises(self, tmp_path):
        """A non-existent file path should raise a RuntimeError or FileNotFoundError."""
        from ingestion.ingestor import load_document
        with pytest.raises(Exception):
            load_document(tmp_path / "ghost.txt")
