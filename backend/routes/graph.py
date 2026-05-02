# backend/routes/graph.py
# ============================================================
# Knowledge Graph Route — /api/graph
# ============================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.models.schemas import GraphRequest, GraphResponse
from backend.services.engine import engine_service

router = APIRouter(prefix="/api", tags=["graph"])


@router.post("/graph", response_model=GraphResponse)
async def build_graph(req: GraphRequest):
    """Build knowledge graph and return nodes/edges as JSON."""
    from config import GRAPH_ENRICHMENT_ENABLED
    source = req.source if req.source and req.source != "All Documents" else None

    # Phase 3: Fetch from persistent Neo4j if enabled
    if GRAPH_ENRICHMENT_ENABLED:
        try:
            from backend.services.graph_service import graph_service
            result = graph_service.get_document_graph(source)
            if not result.get("error") and result.get("triples"):
                return _format_graph_response(result["triples"])
        except Exception as exc:
            from loguru import logger
            logger.warning(f"Neo4j graph fetch failed, falling back to on-the-fly: {exc}")

    # Fallback: On-the-fly extraction (Original Phase 1 logic)
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    result = engine.build_knowledge_graph(source)
    if result.get("error"):
        return GraphResponse(error=result["error"])

    return _format_graph_response(result.get("triples", []))


def _format_graph_response(triples: list) -> GraphResponse:
    """Helper to convert triples to GraphResponse JSON."""
    nodes_set = set()
    for t in triples:
        nodes_set.add(t.get("from", ""))
        nodes_set.add(t.get("to", ""))
    nodes_set.discard("")

    node_list = sorted(list(nodes_set))
    node_map = {name: str(i + 1) for i, name in enumerate(node_list)}

    nodes = [{"id": node_map[n], "label": n} for n in node_list]
    edges = []
    for t in triples:
        frm = t.get("from", "").strip()
        to_ = t.get("to", "").strip()
        rel = t.get("relation", "").strip()
        if frm and to_ and frm in node_map and to_ in node_map:
            edges.append({
                "source": node_map[frm],
                "target": node_map[to_],
                "label": rel,
            })

    return GraphResponse(
        nodes=nodes,
        edges=edges,
        node_count=len(nodes),
        edge_count=len(edges),
    )
