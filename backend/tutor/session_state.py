"""Learner session state for tutor mode (Phase 8, PROJECT.md Section 11).

Tracks skill level, topics completed, and current position in a fixed
curriculum sequence per database. Progress persists per learner in SQLite
(Section 11: session state must survive across requests and restarts — this
is why the module exists rather than folding state into each prompt).
"""

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "tutor_sessions.db"

# Section 11 curriculum skeletons, verbatim.
CURRICULA: dict[str, list[str]] = {
    "postgres": [
        "Installation & setup", "CRUD basics", "Data types", "Indexes",
        "Joins", "Transactions & ACID", "Query planning/optimization",
        "Replication", "Scaling", "Backup/recovery", "Production operations",
    ],
    "mongo": [
        "Installation & setup", "CRUD basics", "Document/schema design",
        "Indexes", "Aggregation pipeline (the join-equivalent)", "Transactions",
        "Replica sets", "Sharding", "Backup/recovery", "Production operations",
    ],
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tutor_sessions (
    session_id TEXT PRIMARY KEY,
    db TEXT NOT NULL,
    skill_level TEXT NOT NULL,
    topic_index INTEGER NOT NULL,
    topics_completed TEXT NOT NULL,
    created TEXT NOT NULL,
    updated TEXT NOT NULL
)
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_session(row) -> dict:
    session = {
        "session_id": row[0],
        "db": row[1],
        "skill_level": row[2],
        "topic_index": row[3],
        "topics_completed": json.loads(row[4]),
    }
    curriculum = CURRICULA[session["db"]]
    idx = session["topic_index"]
    session["current_topic"] = curriculum[idx] if idx < len(curriculum) else None
    session["next_topic"] = (
        curriculum[idx + 1] if idx + 1 < len(curriculum) else None
    )
    session["curriculum_length"] = len(curriculum)
    return session


def create_session(db: str, skill_level: str) -> dict:
    if db not in CURRICULA:
        raise ValueError(
            f"Unknown db {db!r} — expected one of: {', '.join(CURRICULA)}"
        )
    session_id = uuid.uuid4().hex[:12]
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO tutor_sessions VALUES (?, ?, ?, 0, '[]', ?, ?)",
            (session_id, db, skill_level, _now(), _now()),
        )
    return get_session(session_id)


def get_session(session_id: str) -> dict | None:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT session_id, db, skill_level, topic_index, topics_completed "
            "FROM tutor_sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
    return _row_to_session(row) if row else None


def update_skill(session_id: str, skill_level: str) -> dict:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "UPDATE tutor_sessions SET skill_level = ?, updated = ? "
            "WHERE session_id = ?",
            (skill_level, _now(), session_id),
        )
    return get_session(session_id)


def advance_session(session_id: str) -> dict:
    """Mark the current topic complete and move to the next one."""
    session = get_session(session_id)
    if session is None:
        raise KeyError(session_id)
    if session["current_topic"] is not None:
        completed = session["topics_completed"] + [session["current_topic"]]
        with closing(_connect()) as conn, conn:
            conn.execute(
                "UPDATE tutor_sessions SET topic_index = ?, "
                "topics_completed = ?, updated = ? WHERE session_id = ?",
                (
                    session["topic_index"] + 1,
                    json.dumps(completed),
                    _now(),
                    session_id,
                ),
            )
    return get_session(session_id)


def list_sessions(page: int = 1, page_size: int = 20) -> dict:
    """Paginated session list, newest-updated first (Phase 12: backs both
    GET /tutor/sessions and the dashboard's active-session count). "Active"
    means the curriculum isn't complete yet (current_topic is not None)."""
    with closing(_connect()) as conn:
        total = conn.execute("SELECT COUNT(*) FROM tutor_sessions").fetchone()[0]
        rows = conn.execute(
            "SELECT session_id, db, skill_level, topic_index, topics_completed "
            "FROM tutor_sessions ORDER BY updated DESC LIMIT ? OFFSET ?",
            (page_size, (page - 1) * page_size),
        ).fetchall()
    sessions = [_row_to_session(row) for row in rows]
    with closing(_connect()) as conn:
        all_progress = conn.execute(
            "SELECT db, topic_index FROM tutor_sessions"
        ).fetchall()
    active = sum(
        1 for db, idx in all_progress if idx < len(CURRICULA.get(db, []))
    )
    return {
        "items": sessions,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": max(1, -(-total // page_size)),
        },
        "active_count": active,
    }


def learner_profile(session: dict) -> str:
    """Render session state for the tutor-mode {learner_profile} slot."""
    completed = (
        ", ".join(session["topics_completed"]) if session["topics_completed"]
        else "(none yet)"
    )
    position = (
        f"{session['topic_index'] + 1}/{session['curriculum_length']}"
        if session["current_topic"]
        else "curriculum complete"
    )
    return (
        f"skill level: {session['skill_level']}; db: {session['db']}; "
        f"topics completed: {completed}; "
        f"current topic ({position}): {session['current_topic']}"
    )
