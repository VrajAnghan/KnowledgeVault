# tests/conftest.py
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure AUTH_DISABLED is set to true for tests unless explicitly overridden
os.environ["AUTH_DISABLED"] = "true"

# 1. Ensure project root is in sys.path so imports work properly
project_root = Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import pytest
from langchain_core.documents import Document

# ── Reusable test data ──────────────────────────────────────────
@pytest.fixture
def sample_documents():
    """Fixture providing sample Document objects for testing."""
    return [
        Document(
            page_content="The refund policy for our company is 30 days. Customers can request a full refund.",
            metadata={"source": "refund_policy.txt", "file_hash": "a1b2c3d4", "file_type": "txt", "author": "Finance"}
        ),
        Document(
            page_content="Our office hours are Monday through Friday, 9 AM to 5 PM. We are closed on weekends.",
            metadata={"source": "office_hours.txt", "file_hash": "e5f6g7h8", "file_type": "txt", "author": "HR"}
        )
    ]

# ── Mock DB Connection Pool ─────────────────────────────────────
class MockConnection:
    async def fetch(self, query, *args):
        # Return mock records/rows
        return []

    async def execute(self, query, *args):
        return "SUCCESS"

class MockPool:
    def acquire(self):
        class AsyncContextManager:
            async def __aenter__(self):
                return MockConnection()
            async def __aexit__(self, exc_type, exc_val, exc_tb):
                pass
        return AsyncContextManager()

    async def close(self):
        pass

@pytest.fixture(autouse=True)
def mock_db():
    """Mock the db connection pool globally to avoid real PostgreSQL connections."""
    with patch("backend.services.db.get_pool") as mock_get_pool, \
         patch("backend.services.db.close_pool") as mock_close_pool:
        pool = MockPool()
        mock_get_pool.return_value = pool
        yield pool

# ── Mock QueryEngine ────────────────────────────────────────────
@pytest.fixture
def mock_engine():
    """Fixture providing a mock QueryEngine with configured return values."""
    mock = MagicMock()
    
    # Configure mock responses
    mock.get_documents_list.return_value = [
        {"source": "refund_policy.txt", "chunk_count": 3, "file_type": "txt"},
        {"source": "office_hours.txt", "chunk_count": 5, "file_type": "txt"}
    ]
    
    mock.get_analytics_summary.return_value = {
        "total_queries": 10,
        "avg_response_s": 0.5,
        "context_hit_rate": 0.8,
        "top_questions": [{"question": "What is the refund policy?", "count": 5}],
        "queries_by_day": [{"day": "2026-05-22", "count": 10}],
        "tab_distribution": {"chat": 10}
    }
    
    mock.query.return_value = {
        "answer": "The refund policy is 30 days.",
        "sources": [{"source": "refund_policy.txt", "chunk_index": 0, "preview": "The refund policy for our company is 30 days."}],
        "duration": 0.15,
        "context_found": True
    }
    
    mock.suggest_followups.return_value = ["Can I get a full refund?", "What is the process?"]
    
    mock_ingestor = MagicMock()
    mock_ingestor.ingest_file.return_value = {
        "status": "ok",
        "source": "test.txt",
        "chunks_added": 3,
        "duration_s": 0.5,
        "text_chunks": ["chunk1", "chunk2", "chunk3"]
    }
    mock.get_ingestor.return_value = mock_ingestor

    mock_url_ingestor = MagicMock()
    mock_url_ingestor.ingest_url.return_value = {
        "status": "ok",
        "source": "http://example.com",
        "chunks_added": 2,
        "duration_s": 0.4,
        "text_chunks": ["url_chunk1", "url_chunk2"]
    }
    mock.get_url_ingestor.return_value = mock_url_ingestor

    return mock

# ── Mock FastAPI TestClient ─────────────────────────────────────
@pytest.fixture
def test_client(mock_engine):
    """Fixture providing a FastAPI TestClient configured to use the mock engine."""
    from backend.services.engine import engine_service, EngineService
    
    # 1. Override the engine property to avoid initializing the real engine
    engine_service._engine = mock_engine
    
    # 2. Patch the heavy initialize method to do nothing
    with patch.object(EngineService, "initialize", return_value=None), \
         patch("backend.services.hybrid_search.hybrid_search_service.refresh_bm25_index", return_value=None), \
         patch("backend.services.semantic_cache.semantic_cache.invalidate", return_value=None):
         
        from fastapi.testclient import TestClient
        from backend.main import app
        
        with TestClient(app) as client:
            yield client
