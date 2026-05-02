# backend/services/engine.py
# ============================================================
# Singleton Engine Service
# Wraps QueryEngine + helpers for use by all FastAPI routes.
# ============================================================

from __future__ import annotations

import sys
from pathlib import Path
from loguru import logger

# Ensure project root is on sys.path so imports resolve
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))


class EngineService:
    """
    Lazy-initialised singleton that holds the QueryEngine,
    TagManager, and Ingestors.  Created once at app startup.
    """

    def __init__(self):
        self._engine = None
        self._tag_manager = None
        self._ingestor = None
        self._url_ingestor = None

    # ── Lazy init (called from FastAPI lifespan) ──────────────

    def initialize(self) -> None:
        """Heavy init — call once from lifespan startup."""
        logger.info("EngineService: initialising QueryEngine…")
        from retrieval.query_engine import QueryEngine
        self._engine = QueryEngine()
        logger.info("EngineService: QueryEngine ready ✓")

    @property
    def engine(self):
        if self._engine is None:
            self.initialize()
        return self._engine

    @property
    def tag_manager(self):
        if self._tag_manager is None:
            from ingestion.tag_manager import TagManager
            self._tag_manager = TagManager()
        return self._tag_manager

    def get_ingestor(self):
        if self._ingestor is None:
            from ingestion.ingestor import KnowledgeVaultIngestor
            self._ingestor = KnowledgeVaultIngestor(
                vector_store=self.engine.vector_store
            )
        return self._ingestor

    def get_url_ingestor(self):
        if self._url_ingestor is None:
            from ingestion.url_ingestor import URLIngestor
            self._url_ingestor = URLIngestor(
                vector_store=self.engine.vector_store
            )
        return self._url_ingestor


# Module-level singleton — imported by all route modules
engine_service = EngineService()
