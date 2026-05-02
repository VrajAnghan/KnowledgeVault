# knowledge_vault/ingestion/tag_manager.py
# ============================================================
# Tag Manager — The Knowledge Vault
#
# Allows users to assign and remove tags on documents.
# Tags are stored in a local JSON sidecar (TAGS_FILE).
# The retrieval engine can filter by tag using this store.
# ============================================================

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import TAGS_FILE


class TagManager:
    """
    Simple tag registry.

    Storage format (tags.json):
    {
      "document_name.pdf": ["machine learning", "research"],
      "notes.txt": ["personal", "todo"]
    }
    """

    def __init__(self):
        self._path = TAGS_FILE
        if not self._path.exists():
            self._path.write_text("{}", encoding="utf-8")

    # ── Write Operations ───────────────────────────────────────

    def add_tag(self, source: str, tag: str) -> None:
        """Add a tag to a document. No-op if already present."""
        tag = tag.strip().lower()
        if not tag:
            return
        data = self._load()
        tags = set(data.get(source, []))
        tags.add(tag)
        data[source] = sorted(tags)
        self._save(data)

    def remove_tag(self, source: str, tag: str) -> None:
        """Remove a tag from a document."""
        tag = tag.strip().lower()
        data = self._load()
        if source in data:
            tags = set(data[source])
            tags.discard(tag)
            data[source] = sorted(tags)
            self._save(data)

    def set_tags(self, source: str, tags: List[str]) -> None:
        """Replace all tags for a document."""
        data = self._load()
        data[source] = sorted(set(t.strip().lower() for t in tags if t.strip()))
        self._save(data)

    def remove_document(self, source: str) -> None:
        """Remove all tag entries for a deleted document."""
        data = self._load()
        data.pop(source, None)
        self._save(data)

    # ── Read Operations ────────────────────────────────────────

    def get_tags(self, source: str) -> List[str]:
        """Return tags for a specific document."""
        return self._load().get(source, [])

    def get_all_tags(self) -> Dict[str, List[str]]:
        """Return the full {source: [tags]} mapping."""
        return self._load()

    def get_all_unique_tags(self) -> List[str]:
        """Return a sorted list of all unique tags across all documents."""
        data = self._load()
        all_tags: Set[str] = set()
        for tags in data.values():
            all_tags.update(tags)
        return sorted(all_tags)

    def get_sources_by_tag(self, tag: str) -> List[str]:
        """Return all document names that have the given tag."""
        tag = tag.strip().lower()
        data = self._load()
        return [src for src, tags in data.items() if tag in tags]

    def filter_sources(self, selected_tags: List[str]) -> Optional[List[str]]:
        """
        Given a list of selected filter tags, return the list of source names
        that have ALL of those tags.  Returns None if no filters are active
        (meaning: retrieve from all documents).
        """
        if not selected_tags:
            return None  # No filter applied
        data = self._load()
        matched = []
        for src, tags in data.items():
            if all(t in tags for t in selected_tags):
                matched.append(src)
        return matched

    # ── Private ────────────────────────────────────────────────

    def _load(self) -> Dict[str, List[str]]:
        try:
            text = self._path.read_text(encoding="utf-8")
            return json.loads(text) if text.strip() else {}
        except Exception:
            return {}

    def _save(self, data: Dict[str, List[str]]) -> None:
        self._path.write_text(json.dumps(data, indent=2), encoding="utf-8")
