# knowledge_vault/ingestion/embedder.py
# ============================================================
# Embedding Engine — The Knowledge Vault
#
# Wraps sentence-transformers/all-MiniLM-L6-v2 via LangChain's
# HuggingFaceEmbeddings. The model is loaded once and cached
# as a singleton to avoid redundant disk I/O on repeated calls.
# ============================================================

from __future__ import annotations

import sys
from pathlib import Path
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import EMBEDDING_MODEL_NAME, EMBEDDING_DEVICE


class VaultEmbedder:
    """
    Lightweight embedding wrapper using all-MiniLM-L6-v2.

    Model specs:
      - Parameters : ~22 million
      - Disk size   : ~80 MB
      - Output dims : 384
      - Speed       : ~14,000 sentences/sec on modern CPU
      - Quality     : Excellent for semantic search tasks

    Why this model?
      It hits the sweet spot for our hardware target: fast enough
      to embed large documents without a GPU, small enough to fit
      comfortably in 4GB RAM alongside ChromaDB + the LLM.
    """

    _instance: HuggingFaceEmbeddings | None = None

    def __init__(self):
        if VaultEmbedder._instance is None:
            logger.info(
                f"Loading embedding model '{EMBEDDING_MODEL_NAME}' "
                f"on {EMBEDDING_DEVICE}…"
            )
            try:
                VaultEmbedder._instance = HuggingFaceEmbeddings(
                    model_name=EMBEDDING_MODEL_NAME,
                    model_kwargs={
                        "device": EMBEDDING_DEVICE,
                        # Disable gradient computation — inference only
                    },
                    encode_kwargs={
                        # Normalise vectors → cosine similarity = dot product
                        # This is required for ChromaDB's cosine distance metric
                        "normalize_embeddings": True,
                        # Process in small batches to limit peak RAM usage
                        "batch_size": 32,
                        # Show a progress bar for large batches
                    },
                    # Cache the tokenizer + model weights locally
                    cache_folder=None,   # Uses HuggingFace default ~/.cache
                )
            except RuntimeError as e:
                if "client has been closed" in str(e):
                    logger.warning("Caught closed httpx client from huggingface_hub. Resetting session...")
                    try:
                        from huggingface_hub import close_session
                        close_session()
                    except ImportError:
                        pass
                    
                    VaultEmbedder._instance = HuggingFaceEmbeddings(
                        model_name=EMBEDDING_MODEL_NAME,
                        model_kwargs={"device": EMBEDDING_DEVICE},
                        encode_kwargs={
                            "normalize_embeddings": True,
                            "batch_size": 32,
                        },
                        cache_folder=None,
                    )
                else:
                    raise
            logger.info("Embedding model loaded ✓")
        else:
            logger.debug("Reusing cached embedding model instance")

    def get_embedding_function(self) -> HuggingFaceEmbeddings:
        """Return the underlying LangChain-compatible embedding object."""
        return VaultEmbedder._instance  # type: ignore[return-value]

    def embed_query(self, text: str) -> list[float]:
        """
        Embed a single query string.
        Used at retrieval time (not ingestion).
        """
        return VaultEmbedder._instance.embed_query(text)  # type: ignore

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a batch of document texts.
        Used during ingestion; batching is handled by encode_kwargs.
        """
        return VaultEmbedder._instance.embed_documents(texts)  # type: ignore
