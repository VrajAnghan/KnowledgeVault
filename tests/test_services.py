# tests/test_services.py
import pytest
from unittest.mock import MagicMock
from langchain_core.documents import Document

# Ensure we import the tested components
from backend.services.semantic_cache import _L1Cache
from retrieval.prompt_templates import format_context
from ingestion.ingestor import split_documents

# ── test_semantic_cache_l1 ──────────────────────────────────────
class TestSemanticCacheL1:
    def test_exact_match_hit(self):
        """L1 Cache should hit on an exact embedding match."""
        cache = _L1Cache(max_size=5)
        embedding = [1.0, 0.0, 0.0]
        payload = {"answer": "Paris is the capital of France."}
        
        cache.set("q1", embedding, payload)
        
        hit = cache.get(embedding)
        assert hit is not None
        assert hit["key"] == "q1"
        assert hit["answer"] == payload["answer"]

    def test_orthogonal_miss(self):
        """L1 Cache should miss on an orthogonal embedding (distance >= threshold)."""
        cache = _L1Cache(max_size=5)
        
        # [1.0, 0.0, 0.0] and [0.0, 1.0, 0.0] are orthogonal (cosine distance = 1.0)
        cache.set("q1", [1.0, 0.0, 0.0], {"answer": "Paris"})
        
        hit = cache.get([0.0, 1.0, 0.0])
        assert hit is None

    def test_similar_within_threshold_hit(self):
        """L1 Cache should hit if the embedding is within the similarity threshold (distance < 0.05)."""
        cache = _L1Cache(max_size=5)
        
        # Distance between [1.0, 0.0, 0.0] and [1.0, 0.01, 0.0] is ~0.00005, well below 0.05
        cache.set("q1", [1.0, 0.0, 0.0], {"answer": "Paris"})
        
        hit = cache.get([1.0, 0.01, 0.0])
        assert hit is not None
        assert hit["key"] == "q1"

    def test_similar_outside_threshold_miss(self):
        """L1 Cache should miss if the embedding distance is above the threshold (e.g. ~0.29)."""
        cache = _L1Cache(max_size=5)
        
        # Distance between [1.0, 0.0, 0.0] and [1.0, 1.0, 0.0] is 1 - 1/sqrt(2) ≈ 0.29, above 0.05
        cache.set("q1", [1.0, 0.0, 0.0], {"answer": "Paris"})
        
        hit = cache.get([1.0, 1.0, 0.0])
        assert hit is None

    def test_lru_eviction(self):
        """L1 Cache should evict the oldest entry when max_size is exceeded."""
        cache = _L1Cache(max_size=2)
        
        cache.set("k1", [1.0, 0.0, 0.0], {"answer": "Ans 1"})
        cache.set("k2", [0.0, 1.0, 0.0], {"answer": "Ans 2"})
        
        # Access k1 to make it most recently used
        cache.get([1.0, 0.0, 0.0])
        
        # Add k3, which should evict k2 (since k1 was accessed, it's newer than k2)
        cache.set("k3", [0.0, 0.0, 1.0], {"answer": "Ans 3"})
        
        assert cache.get([1.0, 0.0, 0.0]) is not None  # k1 should still be present
        assert cache.get([0.0, 1.0, 0.0]) is None      # k2 should be evicted
        assert cache.get([0.0, 0.0, 1.0]) is not None  # k3 should be present

    def test_invalidate_by_version(self):
        """L1 Cache should correctly invalidate entries associated with a version hash."""
        cache = _L1Cache(max_size=5)
        
        cache.set("k1", [1.0, 0.0, 0.0], {"answer": "Ans 1", "version_hash": "v1.0"})
        cache.set("k2", [0.0, 1.0, 0.0], {"answer": "Ans 2", "version_hash": "v2.0"})
        
        # Invalidate version v1.0
        deleted_count = cache.invalidate_by_version("v1.0")
        assert deleted_count == 1
        
        assert cache.get([1.0, 0.0, 0.0]) is None      # k1 should be invalidated
        assert cache.get([0.0, 1.0, 0.0]) is not None  # k2 should still be present


# ── test_format_context_empty ───────────────────────────────────
class TestFormatContextEmpty:
    def test_empty_list_returns_empty_string(self):
        """Providing an empty list should return an empty string."""
        assert format_context([]) == ""

    def test_none_returns_empty_string(self):
        """Providing None should return an empty string."""
        assert format_context(None) == ""


# ── test_split_documents_preserves_metadata ──────────────────────
class TestSplitDocumentsPreservesMetadata:
    def test_metadata_propagation(self):
        """split_documents must preserve parent document metadata and add chunk_index."""
        # Create a document long enough to be split (CHUNK_SIZE is 512)
        parent_doc = Document(
            page_content="A " * 600,  # ~1200 characters
            metadata={
                "source": "manual.pdf",
                "file_hash": "sha256_mock_hash",
                "file_type": "pdf",
                "author": "Engineering Team",
                "category": "docs"
            }
        )
        
        chunks = split_documents([parent_doc])
        
        # Verify document was split
        assert len(chunks) > 1
        
        # Verify metadata is preserved and chunk index increments
        for idx, chunk in enumerate(chunks):
            assert chunk.metadata["source"] == "manual.pdf"
            assert chunk.metadata["file_hash"] == "sha256_mock_hash"
            assert chunk.metadata["file_type"] == "pdf"
            assert chunk.metadata["author"] == "Engineering Team"
            assert chunk.metadata["category"] == "docs"
            assert chunk.metadata["chunk_index"] == idx
