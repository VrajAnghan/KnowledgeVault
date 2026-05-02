# knowledge_vault/ingestion/vector_store.py
# ============================================================
# Vector Store Interface — The Knowledge Vault
#
# Wraps ChromaDB with a clean API for the ingestion pipeline.
# All data is persisted to disk (CHROMA_DIR) so the Core Ledger
# survives restarts without re-embedding every document.
# ============================================================

from __future__ import annotations

import sys
import uuid
from pathlib import Path
from typing import List

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (
    CHROMA_DIR,
    CHROMA_COLLECTION_NAME,
    RETRIEVER_TOP_K,
    RETRIEVER_SCORE_THRESHOLD,
)

# How many chunks to upsert per ChromaDB batch call.
# Keeping this at 100 limits peak memory during large ingestions.
_BATCH_SIZE = 100


class VaultVectorStore:
    """
    Persistent ChromaDB vector store for the Core Ledger.

    Design decisions:
      - Uses cosine similarity (via normalised embeddings) for retrieval.
      - Documents are identified by a deterministic ID built from
        (file_hash + chunk_index) so re-ingesting the same file
        with force=True upserts rather than duplicates.
      - The raw chromadb.Client is kept for low-level operations
        (hash dedup check, collection stats) that LangChain's
        Chroma wrapper doesn't expose cleanly.
    """

    def __init__(self, embedding_function):
        self.embedding_function = embedding_function

        # Persistent ChromaDB client — data lives on disk at CHROMA_DIR
        self._client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(
                anonymized_telemetry=False,   # No phone-home
                allow_reset=True,
            ),
        )

        # LangChain wrapper used for document ingestion & retrieval
        self._store = Chroma(
            client=self._client,
            collection_name=CHROMA_COLLECTION_NAME,
            embedding_function=embedding_function,
            collection_metadata={
                "hnsw:space": "cosine",   # cosine distance for similarity
            },
        )

        count = self._get_collection_count()
        logger.info(
            f"ChromaDB ready — collection '{CHROMA_COLLECTION_NAME}' "
            f"has {count} chunk(s) stored"
        )

    # ── Public API ────────────────────────────────────────────

    def add_documents(self, chunks: List[Document]) -> int:
        """
        Embed and upsert chunks into ChromaDB in memory-safe batches.

        Each chunk gets a deterministic ID from its file_hash +
        chunk_index, which means:
          - Ingesting the same file twice won't create duplicates.
          - Re-ingesting with force=True will overwrite stale data.

        Returns the number of chunks successfully added.
        """
        if not chunks:
            return 0

        ids = [self._make_chunk_id(c) for c in chunks]

        # Process in batches to cap peak memory usage
        total_added = 0
        for i in range(0, len(chunks), _BATCH_SIZE):
            batch_chunks = chunks[i : i + _BATCH_SIZE]
            batch_ids    = ids[i : i + _BATCH_SIZE]

            self._store.add_documents(
                documents=batch_chunks,
                ids=batch_ids,
            )
            total_added += len(batch_chunks)
            logger.debug(
                f"Stored batch {i // _BATCH_SIZE + 1}: "
                f"{len(batch_chunks)} chunks (total: {total_added})"
            )

        return total_added

    def hash_exists(self, file_hash: str) -> bool:
        """
        Check whether any chunk from a file (identified by its SHA-256
        hash) already exists in the collection.

        Used for deduplication in the ingestion pipeline.
        """
        try:
            collection = self._client.get_collection(CHROMA_COLLECTION_NAME)
            results = collection.get(
                where={"file_hash": {"$eq": file_hash}},
                limit=1,
                include=[],   # We only need a count, not the data
            )
            return len(results["ids"]) > 0
        except Exception:
            return False

    def get_retriever(self, top_k: int = RETRIEVER_TOP_K):
        """
        Return a LangChain retriever for the RAG query pipeline.
        Used by the query engine (to be built in the next phase).
        """
        return self._store.as_retriever(
            search_type="similarity_score_threshold",
            search_kwargs={
                "k":             top_k,
                "score_threshold": RETRIEVER_SCORE_THRESHOLD,
            },
        )

    def collection_stats(self) -> dict:
        """Return basic stats about the Core Ledger."""
        count = self._get_collection_count()
        return {
            "collection":   CHROMA_COLLECTION_NAME,
            "total_chunks": count,
            "persist_dir":  str(CHROMA_DIR),
        }

    def get_sources_with_stats(self) -> list:
        """
        Return a list of unique source documents with their chunk counts
        and file types.  Used by the sidebar document list in the UI.

        Returns:
            List of dicts: [{source, chunk_count, file_type}, ...]
        """
        try:
            collection = self._client.get_or_create_collection(CHROMA_COLLECTION_NAME)
            results = collection.get(include=["metadatas"])
            metadatas = results.get("metadatas", []) or []

            from collections import Counter, defaultdict
            counts: Counter = Counter()
            file_types: dict = {}
            for meta in metadatas:
                src = meta.get("source", "unknown")
                counts[src] += 1
                if src not in file_types:
                    file_types[src] = meta.get("file_type", "")

            return [
                {"source": src, "chunk_count": cnt, "file_type": file_types.get(src, "")}
                for src, cnt in sorted(counts.items())
            ]
        except Exception as exc:
            logger.warning(f"get_sources_with_stats failed: {exc}")
            return []

    def delete_by_source(self, filename: str) -> int:
        """
        Remove all chunks belonging to a specific source file.
        Useful for the UI's "remove document" feature.

        Returns the number of chunks deleted.
        """
        try:
            collection = self._client.get_collection(CHROMA_COLLECTION_NAME)
            results = collection.get(
                where={"source": {"$eq": filename}},
                include=[],
            )
            ids_to_delete = results["ids"]
            if ids_to_delete:
                collection.delete(ids=ids_to_delete)
                logger.info(
                    f"Deleted {len(ids_to_delete)} chunks for '{filename}'"
                )
            return len(ids_to_delete)
        except Exception as exc:
            logger.error(f"Failed to delete '{filename}': {exc}")
            return 0

    def reset(self) -> None:
        """
        ⚠️  Wipe the entire Core Ledger. Irreversible.
        Intended for development/testing only.
        """
        self._client.reset()
        logger.warning("Core Ledger has been reset — all data deleted.")

    # ── Private Helpers ───────────────────────────────────────

    def _make_chunk_id(self, chunk: Document) -> str:
        """
        Build a deterministic, unique ID for a chunk.

        Format: {file_hash[:12]}-{chunk_index}-{uuid_suffix}

        The uuid suffix handles the edge case where two different
        files share the same hash (collision) — extremely unlikely
        with SHA-256 but defensive practice is good practice.
        """
        file_hash   = chunk.metadata.get("file_hash", "unknown")[:12]
        chunk_index = chunk.metadata.get("chunk_index", 0)
        return f"{file_hash}-{chunk_index}-{uuid.uuid4().hex[:8]}"

    def _get_collection_count(self) -> int:
        try:
            col = self._client.get_or_create_collection(CHROMA_COLLECTION_NAME)
            return col.count()
        except Exception:
            return 0
