"""SQLite-backed semantic retrieval cache (Phase 5, PROJECT.md Section 8).

Schema: query_embedding (float32 BLOB), retrieved_chunk_ids (JSON list),
timestamp — plus the query text for debuggability. A lookup compares the
incoming query embedding against all cached embeddings by cosine similarity;
>= SIMILARITY_THRESHOLD counts as a hit and reuses the stored chunk IDs,
skipping the vector search. The LLM call is never skipped (Rule 2 compliance
is phrasing-sensitive even with identical context).

O(n) scan per lookup is fine for a local, single-user cache.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

DB_PATH = Path(__file__).resolve().parents[1] / "semantic_cache.db"
SIMILARITY_THRESHOLD = 0.92  # Section 8: ~0.92 cosine similarity counts as a hit

_SCHEMA = """
CREATE TABLE IF NOT EXISTS semantic_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    query_embedding BLOB NOT NULL,
    retrieved_chunk_ids TEXT NOT NULL,
    timestamp TEXT NOT NULL
)
"""
# Phase 12: neither a hit nor a miss on its own tells you the live hit rate —
# store() only ever fires on a miss, so there was previously no record of how
# many lookups actually hit. One row per /ask call (hit or miss) here.
_EVENTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS cache_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hit INTEGER NOT NULL,
    timestamp TEXT NOT NULL
)
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_SCHEMA)
    conn.execute(_EVENTS_SCHEMA)
    return conn


def log_event(hit: bool) -> None:
    """Record one /ask call's cache outcome — call this for every request,
    hit or miss, so hit rate is computed over real traffic, not inferred."""
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO cache_events (hit, timestamp) VALUES (?, ?)",
            (int(hit), datetime.now(timezone.utc).isoformat()),
        )


def stats() -> dict:
    """Current live cache hit rate, over all logged events."""
    with closing(_connect()) as conn:
        total, hits = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(hit), 0) FROM cache_events"
        ).fetchone()
    return {
        "total_queries": total,
        "hits": hits,
        "hit_rate": round(hits / total, 4) if total else None,
    }


def daily_activity(days: int = 14) -> list[dict]:
    """Real /ask call volume per UTC day, oldest first, over the trailing
    `days` window — every day in the window is present (0-filled), so the
    dashboard chart doesn't have to distinguish "no data" from "zero calls".
    """
    since = (datetime.now(timezone.utc) - timedelta(days=days - 1)).date()
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT substr(timestamp, 1, 10) AS day, COUNT(*), COALESCE(SUM(hit), 0) "
            "FROM cache_events WHERE substr(timestamp, 1, 10) >= ? "
            "GROUP BY day",
            (since.isoformat(),),
        ).fetchall()
    by_day = {day: (count, hits) for day, count, hits in rows}
    out = []
    for i in range(days):
        d = (since + timedelta(days=i)).isoformat()
        count, hits = by_day.get(d, (0, 0))
        out.append({"date": d, "queries": count, "cache_hits": hits})
    return out


def lookup(
    query_embedding: np.ndarray, threshold: float = SIMILARITY_THRESHOLD
) -> dict | None:
    """Return the best cached entry at/above `threshold`, else None.

    Result: {"chunk_ids": list[str], "similarity": float, "cached_query": str}.
    """
    query_vec = np.asarray(query_embedding, dtype=np.float32).ravel()
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT query, query_embedding, retrieved_chunk_ids FROM semantic_cache"
        ).fetchall()
    best = None
    query_norm = np.linalg.norm(query_vec)
    for cached_query, blob, chunk_ids_json in rows:
        cached_vec = np.frombuffer(blob, dtype=np.float32)
        similarity = float(
            np.dot(query_vec, cached_vec)
            / (query_norm * np.linalg.norm(cached_vec))
        )
        if similarity >= threshold and (best is None or similarity > best["similarity"]):
            best = {
                "chunk_ids": json.loads(chunk_ids_json),
                "similarity": round(similarity, 4),
                "cached_query": cached_query,
            }
    return best


def store(query: str, query_embedding: np.ndarray, chunk_ids: list[str]) -> None:
    """Cache the retrieval outcome for a query (empty chunk_ids is valid —
    it caches the "nothing relevant in the KB" outcome)."""
    blob = np.asarray(query_embedding, dtype=np.float32).ravel().tobytes()
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO semantic_cache "
            "(query, query_embedding, retrieved_chunk_ids, timestamp) "
            "VALUES (?, ?, ?, ?)",
            (
                query,
                blob,
                json.dumps(chunk_ids),
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def clear() -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("DELETE FROM semantic_cache")
