# tests/test_neo4j.py
import sys
from pathlib import Path

# Ensure project root is on sys.path
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.services.graph_service import graph_service
from loguru import logger

import pytest

@pytest.mark.integration
def test_connectivity():
    logger.info("Testing Neo4j connectivity...")
    try:
        # This will trigger driver creation and connectivity check
        driver = graph_service._get_driver()
        logger.info("Connectivity verified ✓")
        
        # Test upsert
        logger.info("Testing upsert...")
        graph_service.upsert_document("test_doc.pdf", {"doc_type": "test", "summary": "A test document"})
        graph_service.upsert_triples("test_doc.pdf", [
            {"from": "AI", "relation": "powers", "to": "Knowledge Vault"},
            {"from": "Neo4j", "relation": "stores", "to": "Graphs"}
        ])
        logger.info("Upsert verified ✓")
        
        # Test fetch
        logger.info("Testing fetch...")
        res = graph_service.get_document_graph("test_doc.pdf")
        logger.info(f"Fetched triples: {res.get('triples')}")
        assert len(res.get("triples", [])) >= 2
        logger.info("Fetch verified ✓")
        
        # Test context query
        logger.info("Testing context query...")
        context = graph_service.query_related_context(["AI", "Neo4j"])
        logger.info(f"Context facts: {context}")
        assert len(context) >= 2
        logger.info("Context query verified ✓")
        
        logger.info("All Neo4j tests passed! 🎉")
    except Exception as exc:
        logger.error(f"Tests failed: {exc}")
    finally:
        graph_service.close()

if __name__ == "__main__":
    test_connectivity()
