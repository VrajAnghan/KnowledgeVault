# knowledge_vault/retrieval/analytics.py
# ============================================================
# Analytics Tracker — The Knowledge Vault
#
# Persists query events to a local JSON file so the UI can
# display usage statistics without any external service.
# Thread-safe via a filelock-style approach (single-process
# Streamlit apps are fine with simple JSON append).
# ============================================================

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import ANALYTICS_FILE


class AnalyticsTracker:
    """
    Lightweight analytics store.  Writes one JSON record per query to
    ANALYTICS_FILE.  All read operations process the file in memory
    (fine for thousands of queries).
    """

    def __init__(self):
        self._path = ANALYTICS_FILE
        # Create file with empty list if it doesn't exist
        if not self._path.exists():
            self._path.write_text("[]", encoding="utf-8")

    # ── Write ──────────────────────────────────────────────────

    def record_query(
        self,
        question: str,
        duration_s: float,
        source_count: int,
        context_found: bool,
        tab: str = "chat",
    ) -> None:
        """Append one query event to the analytics log."""
        event = {
            "ts":            datetime.now(timezone.utc).isoformat(),
            "question":      question[:200],   # cap to 200 chars
            "duration_s":    round(duration_s, 3),
            "source_count":  source_count,
            "context_found": context_found,
            "tab":           tab,
        }
        try:
            records = self._load()
            records.append(event)
            # Keep only the last 1000 events to bound file size
            records = records[-1000:]
            self._path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        except Exception:
            pass  # analytics must never crash the main app

    # ── Read ───────────────────────────────────────────────────

    def get_summary(self) -> dict:
        """
        Returns a summary dict for the Analytics tab:
          - total_queries
          - avg_response_s
          - context_hit_rate  (0–1)
          - top_questions      (list of {question, count})
          - queries_by_day     (list of {date, count})
          - tab_distribution   (dict tab→count)
        """
        records = self._load()
        if not records:
            return self._empty_summary()

        total = len(records)
        avg_dur = sum(r.get("duration_s", 0) for r in records) / total
        hit_rate = sum(1 for r in records if r.get("context_found")) / total

        # Top questions (normalize: lower + strip ?)
        q_counter: Counter = Counter()
        for r in records:
            q = r.get("question", "").lower().rstrip("?").strip()
            if q:
                q_counter[q] += 1
        top_qs = [
            {"question": q, "count": c}
            for q, c in q_counter.most_common(10)
        ]

        # Queries by day (last 30 days)
        day_counter: Counter = Counter()
        for r in records:
            ts = r.get("ts", "")
            if ts:
                day = ts[:10]  # YYYY-MM-DD
                day_counter[day] += 1
        queries_by_day = [
            {"date": d, "count": c}
            for d, c in sorted(day_counter.items())[-30:]
        ]

        # Tab distribution
        tab_dist: Counter = Counter(r.get("tab", "chat") for r in records)

        return {
            "total_queries":    total,
            "avg_response_s":   round(avg_dur, 2),
            "context_hit_rate": round(hit_rate * 100, 1),
            "top_questions":    top_qs,
            "queries_by_day":   queries_by_day,
            "tab_distribution": dict(tab_dist),
        }

    def get_recent(self, n: int = 20) -> List[dict]:
        """Return the last n query records, newest first."""
        records = self._load()
        return list(reversed(records[-n:]))

    # ── Private ────────────────────────────────────────────────

    def _load(self) -> list:
        try:
            text = self._path.read_text(encoding="utf-8")
            return json.loads(text) if text.strip() else []
        except Exception:
            return []

    @staticmethod
    def _empty_summary() -> dict:
        return {
            "total_queries":    0,
            "avg_response_s":   0.0,
            "context_hit_rate": 0.0,
            "top_questions":    [],
            "queries_by_day":   [],
            "tab_distribution": {},
        }
