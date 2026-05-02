# backend/routes/documents.py
# ============================================================
# Document Routes — CRUD + file/URL upload
# Feature 5: triggers async doc-intelligence post-ingestion
# Feature 11: invalidates semantic cache on document change
# ============================================================

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, UploadFile, File

from backend.models.schemas import (
    DocumentInfo, IngestionResponse, UploadURLRequest,
)
from backend.services.engine import engine_service

import sys
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from config import CORE_LEDGER_DIR, SUPPORTED_EXTENSIONS

router = APIRouter(prefix="/api", tags=["documents"])


# ── Background task: doc intelligence ────────────────────────

async def _run_doc_intelligence(
    source: str,
    file_type: str,
    chunk_count: int,
    text_chunks: List[str],
    version_hash: str,
) -> None:
    """Async background: extract metadata + persist to DB."""
    try:
        from backend.services.doc_intelligence import (
            doc_intelligence_service,
            upsert_document_metadata,
        )
        metadata = await doc_intelligence_service.extract_metadata(
            source=source,
            file_type=file_type,
            text_chunks=text_chunks,
        )
        await upsert_document_metadata(
            source=source,
            file_type=file_type,
            chunk_count=chunk_count,
            metadata=metadata,
            version_hash=version_hash,
        )

        # Phase 3: Knowledge Graph Enrichment
        from config import GRAPH_ENRICHMENT_ENABLED
        if GRAPH_ENRICHMENT_ENABLED:
            try:
                from backend.services.graph_service import graph_service
                from retrieval.graph_builder import KnowledgeGraphBuilder
                from backend.services.engine import engine_service

                # Upsert Document node
                graph_service.upsert_document(source, metadata.dict())

                # Extract triples from the same text chunks
                builder = KnowledgeGraphBuilder(
                    engine_service.engine.llm, 
                    engine_service.engine.vector_store
                )
                excerpt = "\n\n".join(text_chunks[:5]) # Use more chunks for better graph
                triples = builder.extract_only(excerpt, source)
                
                if triples:
                    graph_service.upsert_triples(source, triples)
            except Exception as gexc:
                logger.warning(f"Graph enrichment failed for '{source}': {gexc}")

        # Invalidate semantic cache for this document version
        from backend.services.semantic_cache import semantic_cache
        semantic_cache.invalidate(version_hash)
    except Exception as exc:
        from loguru import logger
        logger.warning(f"BackgroundTask doc_intelligence failed for '{source}': {exc}")


# ── Endpoints ─────────────────────────────────────────────────

@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents(
    doc_type: Optional[str] = Query(None, description="Filter by document type"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    entity: Optional[str] = Query(None, description="Filter by entity name"),
    sentiment: Optional[str] = Query(None, description="Filter by sentiment"),
    search: Optional[str] = Query(None, description="Text search on source name"),
):
    """
    List all ingested documents with chunk counts and intelligence metadata.
    Supports filtering by doc_type, tag, entity, and sentiment.
    """
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    # Base list from ChromaDB / engine
    raw_docs = engine.get_documents_list()

    # Enrich with PostgreSQL metadata if available
    enriched = await _enrich_with_db_metadata(raw_docs)

    # Apply filters
    results = enriched
    if doc_type:
        results = [d for d in results if d.get("doc_type") == doc_type]
    if tag:
        results = [d for d in results if tag.lower() in [t.lower() for t in d.get("tags", [])]]
    if entity:
        entity_lower = entity.lower()
        results = [
            d for d in results
            if any(
                entity_lower in str(v).lower()
                for v in d.get("entities", {}).values()
            )
        ]
    if sentiment:
        results = [d for d in results if d.get("sentiment") == sentiment]
    if search:
        results = [d for d in results if search.lower() in d["source"].lower()]

    return [DocumentInfo(**d) for d in results]


async def _enrich_with_db_metadata(raw_docs: List[dict]) -> List[dict]:
    """Fetch intelligence metadata from Postgres and merge into raw doc dicts."""
    try:
        from backend.services.db import get_pool
        pool = await get_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT source, tags, doc_type, entities, summary, sentiment FROM documents"
            )
        db_map = {r["source"]: dict(r) for r in rows}
    except Exception:
        db_map = {}

    enriched = []
    for doc in raw_docs:
        meta = db_map.get(doc["source"], {})
        enriched.append({
            **doc,
            "tags": meta.get("tags") or [],
            "doc_type": meta.get("doc_type"),
            "entities": dict(meta.get("entities") or {}),
            "summary": meta.get("summary") or "",
            "sentiment": meta.get("sentiment"),
        })
    return enriched


@router.post("/upload", response_model=IngestionResponse)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload and ingest a single document. Triggers async intelligence extraction."""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    dest = CORE_LEDGER_DIR / file.filename
    shutil.copy(tmp_path, dest)
    tmp_path.unlink()

    ingestor = engine_service.get_ingestor()
    result = ingestor.ingest_file(dest)

    # Trigger async intelligence pipeline
    if result.get("status") == "ok":
        from backend.services.doc_intelligence import DocIntelligenceService
        version_hash = DocIntelligenceService.compute_version_hash(
            file.filename, result.get("chunks_added", 0)
        )
        # Gather text chunks for extraction (use the stored chunks if available)
        text_chunks = result.get("text_chunks", [])
        background_tasks.add_task(
            _run_doc_intelligence,
            source=file.filename,
            file_type=suffix.lstrip("."),
            chunk_count=result.get("chunks_added", 0),
            text_chunks=text_chunks,
            version_hash=version_hash,
        )
        # Also refresh BM25 index
        background_tasks.add_task(_refresh_bm25)
        intelligence_status = "running"
    else:
        intelligence_status = "skipped"

    return IngestionResponse(
        status=result.get("status", "error"),
        source=result.get("source", file.filename),
        chunks_added=result.get("chunks_added", 0),
        duration_s=result.get("duration_s", 0.0),
        error=result.get("error"),
        intelligence_status=intelligence_status,
    )


@router.post("/upload-url", response_model=IngestionResponse)
async def upload_url(req: UploadURLRequest, background_tasks: BackgroundTasks):
    """Ingest a web page URL. Triggers async intelligence extraction."""
    if not req.url.strip():
        raise HTTPException(status_code=400, detail="URL is required")

    url_ingestor = engine_service.get_url_ingestor()
    result = url_ingestor.ingest_url(req.url.strip())

    if result.get("status") == "ok":
        from backend.services.doc_intelligence import DocIntelligenceService
        source = result.get("source", req.url)
        version_hash = DocIntelligenceService.compute_version_hash(
            source, result.get("chunks_added", 0)
        )
        text_chunks = result.get("text_chunks", [])
        background_tasks.add_task(
            _run_doc_intelligence,
            source=source,
            file_type="url",
            chunk_count=result.get("chunks_added", 0),
            text_chunks=text_chunks,
            version_hash=version_hash,
        )
        background_tasks.add_task(_refresh_bm25)
        intelligence_status = "running"
    else:
        intelligence_status = "skipped"

    return IngestionResponse(
        status=result.get("status", "error"),
        source=result.get("source", req.url),
        chunks_added=result.get("chunks_added", 0),
        duration_s=result.get("duration_s", 0.0),
        error=result.get("error"),
        intelligence_status=intelligence_status,
    )


@router.delete("/documents/{source}")
async def delete_document(source: str, background_tasks: BackgroundTasks):
    """Delete a document by source name. Also purges cache entries."""
    engine = engine_service.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Engine not ready")

    success = engine.delete_document(source)
    if not success:
        raise HTTPException(status_code=500, detail=f"Failed to delete '{source}'")

    # Clean up DB record
    background_tasks.add_task(_delete_db_record, source)
    # Rebuild BM25 index
    background_tasks.add_task(_refresh_bm25)

    return {"status": "deleted", "source": source}


@router.get("/documents/facets")
async def get_facets():
    """Return available filter facets: all doc_types, tags, sentiments."""
    try:
        from backend.services.db import get_pool
        pool = await get_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT
                    array_agg(DISTINCT doc_type) FILTER (WHERE doc_type IS NOT NULL) AS doc_types,
                    array_agg(DISTINCT sentiment) FILTER (WHERE sentiment IS NOT NULL) AS sentiments
                FROM documents
                """
            )
            tag_rows = await conn.fetch(
                "SELECT DISTINCT unnest(tags) AS tag FROM documents WHERE tags IS NOT NULL"
            )

        row = rows[0] if rows else {}
        return {
            "doc_types": list(row.get("doc_types") or []),
            "sentiments": list(row.get("sentiments") or []),
            "tags": [r["tag"] for r in tag_rows],
        }
    except Exception:
        return {"doc_types": [], "sentiments": [], "tags": []}


# ── Background helpers ────────────────────────────────────────

async def _delete_db_record(source: str) -> None:
    try:
        from backend.services.db import get_pool
        pool = await get_pool()
        async with pool.acquire() as conn:
            await conn.execute("DELETE FROM documents WHERE source = $1", source)
    except Exception:
        pass


async def _refresh_bm25() -> None:
    try:
        from backend.services.hybrid_search import hybrid_search_service
        hybrid_search_service.refresh_bm25_index()
    except Exception:
        pass
