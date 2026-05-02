# knowledge_vault/ingestion/ingestor.py
# ============================================================
# Document Ingestion Pipeline — The Knowledge Vault
#
# Responsibility chain:
#   Raw File → Loader → Raw Documents → Splitter → Chunks
#              → Embedder → Vectors → ChromaDB (Core Ledger)
#
# Designed for low-memory machines: documents are processed
# and embedded in batches to avoid OOM on 4GB devices.
# ============================================================

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import List, Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredHTMLLoader,
    UnstructuredMarkdownLoader,
    Docx2txtLoader,
)
from langchain_core.documents import Document
from loguru import logger

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import (
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    SUPPORTED_EXTENSIONS,
    LOGS_DIR,
)
from ingestion.embedder import VaultEmbedder
from ingestion.vector_store import VaultVectorStore


# ── Logger Setup ──────────────────────────────────────────────
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    level="INFO",
)
logger.add(
    LOGS_DIR / "ingestion.log",
    rotation="5 MB",
    retention="7 days",
    level="DEBUG",
)


# ── File → LangChain Document Loader Map ─────────────────────
_LOADER_MAP = {
    ".pdf":  PyPDFLoader,
    ".txt":  TextLoader,
    ".md":   UnstructuredMarkdownLoader,
    ".html": UnstructuredHTMLLoader,
    ".docx": Docx2txtLoader,
}


def _get_file_hash(file_path: Path) -> str:
    """SHA-256 fingerprint of a file — used to skip re-ingestion."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            sha256.update(block)
    return sha256.hexdigest()


def load_document(file_path: Path) -> List[Document]:
    """
    Load a single file into a list of LangChain Document objects.
    Each Document contains page_content (str) and metadata (dict).

    Raises:
        ValueError: If the file extension is not supported.
        RuntimeError: If the loader fails to parse the file.
    """
    ext = file_path.suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    loader_cls = _LOADER_MAP[ext]
    logger.debug(f"Loading '{file_path.name}' with {loader_cls.__name__}")

    try:
        loader = loader_cls(str(file_path))
        docs = loader.load()
    except Exception as exc:
        raise RuntimeError(f"Failed to load '{file_path.name}': {exc}") from exc

    # Enrich metadata on every page/document
    file_hash = _get_file_hash(file_path)
    for doc in docs:
        doc.metadata.update(
            {
                "source":    file_path.name,
                "file_path": str(file_path),
                "file_hash": file_hash,
                "file_type": ext.lstrip("."),
            }
        )

    logger.info(f"Loaded '{file_path.name}' → {len(docs)} raw document(s)")
    return docs


def split_documents(docs: List[Document]) -> List[Document]:
    """
    Split raw documents into smaller, overlapping chunks.

    Uses RecursiveCharacterTextSplitter which tries to split on
    natural boundaries (paragraphs → sentences → words) before
    resorting to hard character cuts.

    Returns:
        List of chunk Documents, each inheriting parent metadata
        plus a 'chunk_index' field.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        # Split priority: double newline → newline → period → space → char
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
        add_start_index=True,   # Adds 'start_index' to metadata
    )

    chunks = splitter.split_documents(docs)

    # Tag each chunk with its index within its source document
    source_counters: dict[str, int] = {}
    for chunk in chunks:
        src = chunk.metadata.get("source", "unknown")
        source_counters[src] = source_counters.get(src, 0)
        chunk.metadata["chunk_index"] = source_counters[src]
        source_counters[src] += 1

    total_chars = sum(len(c.page_content) for c in chunks)
    logger.info(
        f"Split into {len(chunks)} chunks "
        f"(avg {total_chars // max(len(chunks), 1)} chars/chunk)"
    )
    return chunks


class KnowledgeVaultIngestor:
    """
    Orchestrates the full ingestion pipeline for The Knowledge Vault.

    Usage:
        ingestor = KnowledgeVaultIngestor()
        result   = ingestor.ingest_file(Path("my_doc.pdf"))
        print(result)
    """

    def __init__(self, vector_store=None):
        logger.info("Initialising Knowledge Vault Ingestor…")
        self.embedder     = VaultEmbedder()
        self.vector_store = vector_store or VaultVectorStore(self.embedder.get_embedding_function())
        logger.info("Ingestor ready ✓")

    def ingest_file(
        self,
        file_path: Path,
        force_reingest: bool = False,
    ) -> dict:
        """
        Full pipeline: file → chunks → embeddings → ChromaDB.

        Args:
            file_path:      Path to the document to ingest.
            force_reingest: If True, re-embed even if hash already exists.

        Returns:
            A result dict with keys: status, source, chunks_added, duration_s.
        """
        file_path = Path(file_path)
        start_time = time.perf_counter()

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        logger.info(f"▶ Ingesting: {file_path.name}")

        # ── Deduplication check ───────────────────────────────
        file_hash = _get_file_hash(file_path)
        if not force_reingest and self.vector_store.hash_exists(file_hash):
            logger.info(
                f"⏭  '{file_path.name}' already in Core Ledger (hash match). "
                "Skipping. Pass force_reingest=True to override."
            )
            return {
                "status":       "skipped",
                "source":       file_path.name,
                "chunks_added": 0,
                "duration_s":   round(time.perf_counter() - start_time, 3),
                "reason":       "duplicate",
            }

        # ── Step 1: Load ──────────────────────────────────────
        raw_docs = load_document(file_path)

        # ── Step 2: Chunk ─────────────────────────────────────
        chunks = split_documents(raw_docs)

        if not chunks:
            logger.warning(f"No text extracted from '{file_path.name}'. Skipping.")
            return {
                "status":       "skipped",
                "source":       file_path.name,
                "chunks_added": 0,
                "duration_s":   round(time.perf_counter() - start_time, 3),
                "reason":       "empty_document",
            }

        # ── Step 3: Embed + Store ─────────────────────────────
        # add_documents handles batching internally (see vector_store.py)
        added = self.vector_store.add_documents(chunks)

        duration = round(time.perf_counter() - start_time, 3)
        logger.info(
            f"✅ '{file_path.name}' ingested: "
            f"{added} chunks added in {duration}s"
        )

        return {
            "status":       "success",
            "source":       file_path.name,
            "chunks_added": added,
            "duration_s":   duration,
        }

    def ingest_directory(
        self,
        directory: Path,
        force_reingest: bool = False,
    ) -> List[dict]:
        """
        Ingest all supported files found (recursively) in a directory.

        Returns a list of per-file result dicts.
        """
        directory = Path(directory)
        files = [
            p for p in directory.rglob("*")
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        ]

        if not files:
            logger.warning(f"No supported files found in '{directory}'")
            return []

        logger.info(f"Found {len(files)} file(s) in '{directory}'")
        results = []
        for i, fp in enumerate(files, 1):
            logger.info(f"[{i}/{len(files)}] Processing…")
            try:
                result = self.ingest_file(fp, force_reingest=force_reingest)
            except Exception as exc:
                logger.error(f"Failed to ingest '{fp.name}': {exc}")
                result = {
                    "status":       "error",
                    "source":       fp.name,
                    "chunks_added": 0,
                    "error":        str(exc),
                }
            results.append(result)

        # Summary
        success = sum(1 for r in results if r["status"] == "success")
        skipped = sum(1 for r in results if r["status"] == "skipped")
        errors  = sum(1 for r in results if r["status"] == "error")
        logger.info(
            f"Batch complete — ✅ {success} ingested | "
            f"⏭  {skipped} skipped | ❌ {errors} errors"
        )
        return results


# ── CLI Entry Point ───────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Knowledge Vault — Document Ingestion CLI"
    )
    parser.add_argument(
        "path",
        type=Path,
        help="Path to a file or directory to ingest into the Core Ledger",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-ingest documents even if they already exist (by hash)",
    )
    args = parser.parse_args()

    ingestor = KnowledgeVaultIngestor()

    if args.path.is_dir():
        results = ingestor.ingest_directory(args.path, force_reingest=args.force)
    else:
        results = [ingestor.ingest_file(args.path, force_reingest=args.force)]

    print("\n── Ingestion Summary ──────────────────")
    for r in results:
        status_icon = {"success": "✅", "skipped": "⏭ ", "error": "❌"}.get(
            r["status"], "?"
        )
        print(f"{status_icon} {r['source']:40s} chunks: {r.get('chunks_added', 0)}")
