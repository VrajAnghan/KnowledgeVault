# knowledge_vault/ingestion/url_ingestor.py
# ============================================================
# URL / Web Page Ingestion — The Knowledge Vault
#
# Fetches a URL, extracts clean article text, then runs it
# through the standard chunk → embed → store pipeline.
#
# Primary extractor : trafilatura  (best-in-class article extraction)
# Fallback extractor: BeautifulSoup (handles non-article pages)
# ============================================================

from __future__ import annotations

import hashlib
import time
from urllib.parse import urlparse

from langchain_core.documents import Document
from loguru import logger

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ingestion.embedder import VaultEmbedder
from ingestion.vector_store import VaultVectorStore
from ingestion.ingestor import split_documents


def _url_to_source_name(url: str) -> str:
    """Create a human-readable source label from a URL."""
    try:
        parsed = urlparse(url)
        path = parsed.path.rstrip("/")
        if path:
            label = parsed.netloc + path
        else:
            label = parsed.netloc
        # Truncate if too long
        return label[:80] if len(label) > 80 else label
    except Exception:
        return url[:80]


def _url_hash(url: str) -> str:
    """Deterministic SHA-256 of the URL string (for dedup)."""
    return hashlib.sha256(url.encode()).hexdigest()


def fetch_url_text(url: str) -> str | None:
    """
    Extract clean main-content text from a URL.

    Strategy:
      1. Try trafilatura — purpose-built for article extraction.
         Strips nav, ads, footers, boilerplate.
      2. Fallback to BeautifulSoup — parses all visible text from
         <p> tags if trafilatura returns empty.

    Returns:
        Extracted text string, or None if both methods fail.
    """
    # ── Primary: trafilatura ──────────────────────────────────
    try:
        import trafilatura
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            text = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
                favor_recall=True,
            )
            if text and len(text.strip()) > 100:
                logger.info(f"trafilatura extracted {len(text)} chars from {url}")
                return text.strip()
    except ImportError:
        logger.warning("trafilatura not installed — falling back to BeautifulSoup")
    except Exception as e:
        logger.warning(f"trafilatura failed ({e}) — trying fallback")

    # ── Fallback: requests + BeautifulSoup ───────────────────
    try:
        import requests
        from bs4 import BeautifulSoup

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove script / style / nav / footer tags
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # Collect visible paragraph, list, and header text
        elements = soup.find_all(["h1", "h2", "h3", "h4", "p", "li"])
        text = "\n\n".join(e.get_text(separator=" ", strip=True) for e in elements)

        if text and len(text.strip()) > 100:
            logger.info(f"BeautifulSoup extracted {len(text)} chars from {url}")
            return text.strip()

        # Last resort: all body text
        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
            if text and len(text.strip()) > 50:
                return text.strip()

    except Exception as e:
        logger.error(f"BeautifulSoup fallback also failed: {e}")

    return None


class URLIngestor:
    """
    Ingest a web page URL into the Knowledge Vault's Core Ledger.

    Usage:
        ingestor = URLIngestor()
        result = ingestor.ingest_url("https://example.com/article")
    """

    def __init__(self, vector_store=None):
        logger.info("Initialising URL Ingestor…")
        self.embedder = VaultEmbedder()
        self.vector_store = vector_store or VaultVectorStore(self.embedder.get_embedding_function())
        logger.info("URL Ingestor ready ✓")

    def ingest_url(self, url: str, force_reingest: bool = False) -> dict:
        """
        Full pipeline: URL → text extraction → chunks → embeddings → ChromaDB.

        Args:
            url:            The web page URL to ingest.
            force_reingest: If True, re-embed even if URL already ingested.

        Returns:
            Result dict: {status, source, chunks_added, duration_s, url}
        """
        start = time.perf_counter()
        source_name = _url_to_source_name(url)
        url_hash = _url_hash(url)

        logger.info(f"▶ Ingesting URL: {url}")

        # ── Deduplication check ───────────────────────────────
        if not force_reingest and self.vector_store.hash_exists(url_hash):
            logger.info(f"⏭  URL already in Core Ledger. Skipping.")
            return {
                "status":       "skipped",
                "source":       source_name,
                "chunks_added": 0,
                "duration_s":   round(time.perf_counter() - start, 3),
                "url":          url,
                "reason":       "duplicate",
            }

        # ── Step 1: Fetch + Extract ───────────────────────────
        text = fetch_url_text(url)
        if not text:
            logger.error(f"Failed to extract text from URL: {url}")
            return {
                "status":       "error",
                "source":       source_name,
                "chunks_added": 0,
                "duration_s":   round(time.perf_counter() - start, 3),
                "url":          url,
                "error":        "Could not extract text from the URL. "
                                "The page may be JavaScript-rendered, paywalled, or empty.",
            }

        # ── Step 2: Wrap as LangChain Document ───────────────
        doc = Document(
            page_content=text,
            metadata={
                "source":    source_name,
                "file_path": url,
                "file_hash": url_hash,
                "file_type": "url",
                "url":       url,
            },
        )

        # ── Step 3: Chunk ─────────────────────────────────────
        chunks = split_documents([doc])
        if not chunks:
            return {
                "status":       "skipped",
                "source":       source_name,
                "chunks_added": 0,
                "duration_s":   round(time.perf_counter() - start, 3),
                "url":          url,
                "reason":       "empty_document",
            }

        # ── Step 4: Embed + Store ─────────────────────────────
        added = self.vector_store.add_documents(chunks)
        duration = round(time.perf_counter() - start, 3)

        logger.info(f"✅ URL ingested: {added} chunks in {duration}s")
        return {
            "status":       "success",
            "source":       source_name,
            "chunks_added": added,
            "duration_s":   duration,
            "url":          url,
        }
