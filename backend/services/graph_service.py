# backend/services/graph_service.py
# ============================================================
# Knowledge Graph Service — The Knowledge Vault
# Manages Neo4j connections, schema, and Cypher queries.
# ============================================================

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

from loguru import logger
from neo4j import GraphDatabase, Driver

# Ensure project root is on sys.path
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

class GraphService:
    """
    Service to manage persistent storage and retrieval of 
    knowledge graph entities and relationships in Neo4j.
    """

    def __init__(self):
        self._driver: Optional[Driver] = None

    def _get_driver(self) -> Driver:
        if self._driver is None:
            try:
                self._driver = GraphDatabase.driver(
                    NEO4J_URI, 
                    auth=(NEO4J_USER, NEO4J_PASSWORD)
                )
                # Verify connectivity
                self._driver.verify_connectivity()
                logger.info("GraphService: Neo4j connection established ✓")
                self._initialize_schema()
            except Exception as exc:
                logger.error(f"GraphService: Failed to connect to Neo4j: {exc}")
                raise
        return self._driver

    def _initialize_schema(self):
        """Create constraints and indices for better performance."""
        with self._get_driver().session() as session:
            # Unique constraint on Entity name
            session.run("CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE")
            # Unique constraint on Document source
            session.run("CREATE CONSTRAINT doc_source IF NOT EXISTS FOR (d:Document) REQUIRE d.source IS UNIQUE")
            logger.info("GraphService: Neo4j schema initialized (constraints/indices)")

    def close(self):
        if self._driver:
            self._driver.close()
            self._driver = None

    # ── Persistence ───────────────────────────────────────────

    def upsert_document(self, source: str, metadata: Dict[str, Any]):
        """Create or update a Document node."""
        query = """
        MERGE (d:Document {source: $source})
        SET d.doc_type = $doc_type,
            d.summary = $summary,
            d.updated_at = timestamp()
        """
        try:
            with self._get_driver().session() as session:
                session.run(query, source=source, 
                            doc_type=metadata.get("doc_type"), 
                            summary=metadata.get("summary"))
        except Exception as exc:
            logger.error(f"GraphService: Failed to upsert document '{source}': {exc}")

    def upsert_triples(self, source: str, triples: List[Dict[str, str]]):
        """
        Ingest entity-relation-entity triples.
        Links entities to each other and to the source document.
        """
        query = """
        MERGE (d:Document {source: $source})
        WITH d
        UNWIND $triples AS t
        MERGE (e1:Entity {name: t.from})
        MERGE (e2:Entity {name: t.to})
        
        // Link entities to document
        MERGE (e1)-[:MENTIONED_IN]->(d)
        MERGE (e2)-[:MENTIONED_IN]->(d)
        
        // Create relationship between entities
        // We use APOC or dynamic relationship types if available, 
        // but for safety we use a generic RELATED_TO with a property.
        MERGE (e1)-[r:RELATED_TO {type: t.relation}]->(e2)
        SET r.updated_at = timestamp()
        """
        try:
            with self._get_driver().session() as session:
                session.run(query, source=source, triples=triples)
            logger.info(f"GraphService: Persisted {len(triples)} triples for '{source}'")
        except Exception as exc:
            logger.error(f"GraphService: Failed to persist triples for '{source}': {exc}")

    # ── Retrieval ─────────────────────────────────────────────

    def get_document_graph(self, source: Optional[str] = None) -> Dict[str, List]:
        """Fetch nodes and edges for visualization."""
        if source:
            query = """
            MATCH (d:Document {source: $source})<-[:MENTIONED_IN]-(e1:Entity)-[r:RELATED_TO]->(e2:Entity)-[:MENTIONED_IN]->(d)
            RETURN e1.name AS from, r.type AS relation, e2.name AS to
            """
        else:
            query = """
            MATCH (e1:Entity)-[r:RELATED_TO]->(e2:Entity)
            RETURN e1.name AS from, r.type AS relation, e2.name AS to
            LIMIT 200
            """
        
        try:
            with self._get_driver().session() as session:
                result = session.run(query, source=source)
                triples = [dict(record) for record in result]
                return {"triples": triples}
        except Exception as exc:
            logger.error(f"GraphService: Failed to fetch graph: {exc}")
            return {"triples": [], "error": str(exc)}

    def query_related_context(self, entity_names: List[str], max_neighbors: int = 10) -> List[str]:
        """
        Find neighbors of given entities to provide graph-augmented context.
        Returns a list of strings describing the relationships.
        """
        query = """
        UNWIND $names AS name
        MATCH (e:Entity {name: name})-[r:RELATED_TO]-(neighbor:Entity)
        RETURN e.name AS entity, r.type AS rel, neighbor.name AS neighbor
        LIMIT $limit
        """
        try:
            with self._get_driver().session() as session:
                result = session.run(query, names=entity_names, limit=max_neighbors)
                facts = []
                for rec in result:
                    facts.append(f"{rec['entity']} {rec['rel']} {rec['neighbor']}")
                return facts
        except Exception as exc:
            logger.warning(f"GraphService: Context query failed: {exc}")
            return []

# Module-level singleton
graph_service = GraphService()
