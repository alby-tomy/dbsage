"""FastAPI app exposing /ask (Phase 3).

/recommend, /tutor/session, and /ingest arrive in later phases (PROJECT.md
Section 10). The semantic cache is deliberately not wired in yet — Phase 5.

Run from the repo root: python -m uvicorn backend.main:app --port 8000
"""

import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.cache import semantic_cache
from backend.decision_engine import rubric
from backend.decision_engine.repo_scanner import scan_repo
from backend.llm.client import build_prompt, generate, generate_stream
from backend.rag.ingest import INGEST_META_PATH, get_embedder
from backend.rag.retrieve import get_chunks_by_ids, retrieve
from backend.sandbox import docker_manager
from backend.tutor import session_state

logger = logging.getLogger("uvicorn.error")  # visible in uvicorn's output

# Chunks with cosine distance above this are treated as irrelevant. Measured
# 2026-07-17 on the starting KB: on-topic hits score 0.33-0.53, off-KB
# questions (Redis/Cassandra) 0.59+. Re-tune against the Phase 6 eval set.
RELEVANCE_MAX_DISTANCE = 0.58
TOP_K = 4
# Post-baseline-v1 fix (2026-07-18, diagnosed from eval entry pg-crud-002):
# a lone passing chunk starves the context and skews answers. Chosen fix:
# same-document min-2 supplement, NOT a global cutoff raise — 0.65 globally
# would re-leak off-KB questions (Redis persistence measured 0.59-0.64) and
# still not surface the needed chunk (it ranked 6th at 0.6444, outside k=4);
# naive rank-2 supplement would add an unrelated doc's chunk (0.608). When
# exactly one chunk passes, we add the best remaining chunk (preferring the
# same source document, skipping zero-content "(intro)" header chunks) up to
# SUPPLEMENT_MAX_DISTANCE. Off-KB is unaffected: with zero passing chunks the
# supplement never fires, preserving the Rule 2 no-context path.
RETRIEVE_K = 8  # over-fetch so the supplement has candidates beyond rank 4
MIN_CHUNKS = 2
SUPPLEMENT_MAX_DISTANCE = 0.66

app = FastAPI(title="DBSage", version="0.1.0")


class AskRequest(BaseModel):
    question: str


class RecommendRequest(BaseModel):
    requirements: dict[str, str] = {}
    notes: str | None = None
    repo_path: str | None = None


class TutorRequest(BaseModel):
    session_id: str | None = None  # omit to start a new session
    db: str | None = None  # required on start: postgres | mongo
    skill_level: str | None = None  # required on start; may be updated later
    message: str | None = None  # learner's reply/question for the current turn
    advance: bool = False  # mark current topic complete, move to the next


# Phase 10: with syntactically-close DBs in the KB, cross-DB comparison
# passages (e.g. MySQL's upsert section contrasting PostgreSQL) contaminate
# single-DB queries — measured: "How do I do an upsert in PostgreSQL?" pulled
# a MySQL chunk at 0.4873. When a query names exactly ONE known DB, retrieval
# is filtered to it; naming two (comparison questions) or none leaves
# retrieval unfiltered on purpose.
DB_MENTION_PATTERNS = {
    "postgres": re.compile(r"\b(postgres(?:ql)?|pg)\b", re.IGNORECASE),
    "mysql": re.compile(r"\b(mysql|innodb|myisam)\b", re.IGNORECASE),
    "mongo": re.compile(r"\b(mongo(?:db)?|mongosh)\b", re.IGNORECASE),
    # Added Phase 10 (Redis KB existed one phase before this pattern did —
    # prior Redis contamination tests passed on semantic separation alone,
    # not this filter; fixed here alongside the CosmosDB addition).
    "redis": re.compile(r"\bredis\b", re.IGNORECASE),
    "cosmosdb": re.compile(r"\b(cosmos ?db|azure cosmos)\b", re.IGNORECASE),
}

# Post-v5-baseline fix: DBSage's persona claims expertise across a much wider
# set of databases than are actually ingested (see BASE_SYSTEM_PROMPT). A
# question naming one of the NOT-YET-INGESTED ones (e.g. DynamoDB, Cassandra)
# never matches DB_MENTION_PATTERNS, so detect_db_filter() returns None and
# retrieval runs unfiltered — which is exactly how v5's three off-KB leaks
# happened: CosmosDB's RU/partitioning content is semantically close enough
# to DynamoDB/Cassandra concepts to pass the relevance cutoff and get
# presented as grounded. This broader set is used ONLY for the Rule 2
# mismatch check below — it must NOT feed detect_db_filter/retrieval, since
# filtering retrieval to a DB with zero KB content would just (correctly)
# return nothing, which is already handled; the gap was in the confidence
# claim, not the retrieval call.
OUT_OF_KB_DB_PATTERNS = {
    "sqlserver": re.compile(r"\b(sql\s?server|mssql|t-sql)\b", re.IGNORECASE),
    "oracle": re.compile(r"\boracle\b", re.IGNORECASE),
    "dynamodb": re.compile(r"\bdynamodb\b", re.IGNORECASE),
    "cassandra": re.compile(r"\bcassandra\b", re.IGNORECASE),
    "neo4j": re.compile(r"\bneo4j\b", re.IGNORECASE),
    "pgvector": re.compile(r"\bpgvector\b", re.IGNORECASE),
    "pinecone": re.compile(r"\bpinecone\b", re.IGNORECASE),
    "weaviate": re.compile(r"\bweaviate\b", re.IGNORECASE),
    "milvus": re.compile(r"\bmilvus\b", re.IGNORECASE),
}
ALL_DB_MENTION_PATTERNS = {**DB_MENTION_PATTERNS, **OUT_OF_KB_DB_PATTERNS}


def detect_db_filter(text: str) -> str | None:
    """Single in-KB database named, for routing retrieval. Never matches
    out-of-KB names (see OUT_OF_KB_DB_PATTERNS) — that's intentional; this
    function decides what to filter retrieval BY, not what to check answers
    AGAINST (see detect_named_db for that)."""
    mentioned = [db for db, pat in DB_MENTION_PATTERNS.items() if pat.search(text)]
    return mentioned[0] if len(mentioned) == 1 else None


def detect_two_dbs(text: str) -> list[str] | None:
    """Exactly two in-KB databases named — a comparison question."""
    mentioned = [db for db, pat in DB_MENTION_PATTERNS.items() if pat.search(text)]
    return mentioned if len(mentioned) == 2 else None


def detect_named_db(text: str) -> str | None:
    """Single database named, in-KB or not — used only to check whether the
    retrieved chunks actually match what the question is about."""
    mentioned = [db for db, pat in ALL_DB_MENTION_PATTERNS.items() if pat.search(text)]
    return mentioned[0] if len(mentioned) == 1 else None


def select_chunks(results: list[dict]) -> list[dict]:
    """Relevance filter + single-chunk supplement (single-DB / unfiltered path)."""
    chunks = [c for c in results if c["distance"] <= RELEVANCE_MAX_DISTANCE][:TOP_K]
    if 0 < len(chunks) < MIN_CHUNKS:
        chunks += supplement_chunks(chunks, results)
    return chunks


def supplement_chunks(passing: list[dict], results: list[dict]) -> list[dict]:
    """Top up a single-chunk context to MIN_CHUNKS (see comment above)."""
    have = {c["id"] for c in passing}
    candidates = [
        c
        for c in results
        if c["id"] not in have
        and c["distance"] <= SUPPLEMENT_MAX_DISTANCE
        and c["heading"] != "(intro)"
    ]
    same_doc = [c for c in candidates if c["source"] == passing[0]["source"]]
    return (same_doc or candidates)[: MIN_CHUNKS - len(passing)]


def select_chunks_multi_db(per_db_results: dict[str, list[dict]]) -> list[dict]:
    """Balanced selection across exactly two named DBs (post-v5-baseline fix,
    diagnosed from redis-syn-001): retrieving one global unfiltered top-k for
    a comparison question lets a semantically-close third DB (e.g. CosmosDB's
    TTL content) crowd a genuinely relevant DB (MongoDB's TTL index) out of
    the ranking entirely as the KB grows. Each named DB is retrieved and
    filtered independently, then each gets an equal share of TOP_K, so
    neither side can be crowded out by the other or by anything else."""
    per_db_budget = max(TOP_K // len(per_db_results), 1)
    chunks = []
    for results in per_db_results.values():
        filtered = [c for c in results if c["distance"] <= RELEVANCE_MAX_DISTANCE]
        chunks += filtered[:per_db_budget]
    return chunks


def retrieve_and_select(query: str, embedding=None) -> list[dict]:
    """Shared retrieval + selection routing for /ask, /tutor/session, and
    /recommend: single named DB -> filtered top-k; exactly two named DBs ->
    balanced per-DB retrieval; otherwise -> unfiltered top-k."""
    single_db = detect_db_filter(query)
    if single_db:
        results = retrieve(query, k=RETRIEVE_K, embedding=embedding, db=single_db)
        return select_chunks(results)

    two_dbs = detect_two_dbs(query)
    if two_dbs:
        per_db_results = {
            db: retrieve(query, k=RETRIEVE_K, embedding=embedding, db=db)
            for db in two_dbs
        }
        return select_chunks_multi_db(per_db_results)

    results = retrieve(query, k=RETRIEVE_K, embedding=embedding)
    return select_chunks(results)


def format_chunks(chunks: list[dict]) -> str:
    """Render retrieved chunks for the RETRIEVED CONTEXT slot, with citations."""
    return "\n\n---\n\n".join(
        f"[{i}] source: {c['source']} :: {c['heading']} "
        f"(db: {c['db']}, version: {c['version']})\n{c['text']}"
        for i, c in enumerate(chunks, start=1)
    )


# Matches the final confidence line, e.g. "Confidence: High | Basis: ..."
# or "**Confidence: High** ..." — everything from there to the end of the text.
CONFIDENCE_LINE_RE = re.compile(
    r"\n[*_\s]*confidence\s*:[\s\S]*$", re.IGNORECASE
)
UNGROUNDED_FOOTER = "Confidence: Low\nBasis: no documentation retrieved, unverified"


def enforce_rule2(answer: str) -> tuple[str, bool]:
    """Backend enforcement of Rule 2 / NFR3 for ungrounded answers.

    qwen2.5-coder:14b does not reliably honor Rule 2 on its own (measured
    2026-07-17: it cited "official documentation" at High confidence for an
    off-KB Redis question, even at temperature 0). When no context was
    retrieved, the confidence line must be Low/unverified — enforced here
    rather than trusted to the model. Returns (answer, was_overridden).
    """
    match = CONFIDENCE_LINE_RE.search(answer)
    if match and re.search(r"confidence\s*:?[\s*_|]*low", match.group(0), re.IGNORECASE):
        return answer, False  # model already complied
    stripped = CONFIDENCE_LINE_RE.sub("", answer).rstrip()
    return f"{stripped}\n\n{UNGROUNDED_FOOTER}", True


def needs_rule2_enforcement(question: str, chunks: list[dict]) -> bool:
    """True when there's nothing to actually ground the answer in: either no
    chunks at all, or the question names a specific database (in-KB or not)
    that none of the retrieved chunks are actually from.

    Post-v5-baseline fix: `context_used: true` used to be trusted as "the
    answer is grounded," but v5 showed that's false when the question names
    a database the retrieval merely found something *adjacent* to — e.g. a
    DynamoDB question that only surfaced CosmosDB chunks (RU vs RCU are
    similar enough to pass the relevance cutoff). Forces Low/unverified in
    that case even though chunks is non-empty, since none of them are
    actually about the database the question asked about.
    """
    if not chunks:
        return True
    named_db = detect_named_db(question)
    if named_db is None:
        return False
    return named_db not in {c["db"] for c in chunks}


# Phase 12: structured project-history files the dashboard endpoints read.
# eval_set.jsonl content is opinionated prose/scores decided by a human during
# each baseline's review — these are the machine-readable index of that same
# history, not derived automatically, and are updated by hand alongside each
# new baseline_vN.md / incidents.json entry.
EVAL_DIR = Path(__file__).resolve().parent / "eval"
BASELINE_INDEX_PATH = EVAL_DIR / "baseline_index.json"
INCIDENTS_PATH = EVAL_DIR / "incidents.json"


def _load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _retrieve_with_cache(question: str) -> dict:
    """Shared retrieval stage for /ask and /ask/stream: embed once, check the
    semantic cache, fall back to vector search on a miss, log the hit/miss
    event for the live cache-hit-rate stat. The cache only ever skips the
    vector search — never the LLM call (Rule 2 compliance is phrasing-
    sensitive even with identical context)."""
    retrieval_start = time.perf_counter()
    embedding = get_embedder().encode([question])[0]
    cached = semantic_cache.lookup(embedding)
    cache_similarity = None
    if cached is not None:
        chunks = get_chunks_by_ids(cached["chunk_ids"])
        cache_similarity = cached["similarity"]
        logger.info(
            "[semantic-cache] HIT sim=%s: %r ~ cached %r",
            cached["similarity"], question, cached["cached_query"],
        )
    else:
        chunks = retrieve_and_select(question, embedding=embedding)
        semantic_cache.store(question, embedding, [c["id"] for c in chunks])
        logger.info("[semantic-cache] MISS: %r (stored)", question)
    semantic_cache.log_event(hit=cached is not None)
    return {
        "chunks": chunks,
        "cache_hit": cached is not None,
        "cache_similarity": cache_similarity,
        "retrieval_ms": round((time.perf_counter() - retrieval_start) * 1000, 1),
    }


def _source_list(chunks: list[dict]) -> list[dict]:
    return [
        {key: c[key] for key in ("id", "source", "heading", "distance")}
        for c in chunks
    ]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    retrieval = _retrieve_with_cache(request.question)
    chunks = retrieval["chunks"]

    # Empty context makes build_prompt inject NO_CONTEXT_MESSAGE (Rule 2).
    context = format_chunks(chunks) if chunks else ""
    prompt = build_prompt(request.question, retrieved_chunks=context, mode="qa")
    llm_start = time.perf_counter()
    answer = generate(prompt)
    llm_ms = round((time.perf_counter() - llm_start) * 1000, 1)

    rule2_enforced = False
    if needs_rule2_enforcement(request.question, chunks):
        answer, rule2_enforced = enforce_rule2(answer)
    return {
        "answer": answer,
        "context_used": bool(chunks),
        "rule2_enforced": rule2_enforced,
        "cache_hit": retrieval["cache_hit"],
        "cache_similarity": retrieval["cache_similarity"],
        "timings": {"retrieval_ms": retrieval["retrieval_ms"], "llm_ms": llm_ms},
        "sources": _source_list(chunks),
    }


@app.post("/ask/stream")
def ask_stream(request: AskRequest) -> StreamingResponse:
    """SSE variant of /ask (Phase 12, Section 10 layer 1). Event sequence:
    `sources` (sent the instant retrieval finishes — milliseconds — so the
    client can render citations before the first answer token, which takes
    60-140s to start arriving), then one `token` event per generated text
    fragment, then a final `done` event carrying the complete, Rule-2-
    enforced answer and all response metadata. `done`'s `answer` is the
    source of truth: if `rule2_enforced` is true there, the client must
    replace whatever was streamed with `done.answer`, since Rule 2 can only
    be checked against the *complete* generated text (see enforce_rule2)."""

    def sse(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    def event_stream():
        try:
            retrieval = _retrieve_with_cache(request.question)
        except Exception as exc:
            yield sse("error", {"message": str(exc)})
            return
        chunks = retrieval["chunks"]

        yield sse("sources", {
            "context_used": bool(chunks),
            "cache_hit": retrieval["cache_hit"],
            "cache_similarity": retrieval["cache_similarity"],
            "retrieval_ms": retrieval["retrieval_ms"],
            "generation_started_at": datetime.now(timezone.utc).isoformat(),
            "sources": _source_list(chunks),
        })

        context = format_chunks(chunks) if chunks else ""
        prompt = build_prompt(request.question, retrieved_chunks=context, mode="qa")

        llm_start = time.perf_counter()
        pieces = []
        try:
            for piece in generate_stream(prompt):
                pieces.append(piece)
                yield sse("token", {"text": piece})
        except Exception as exc:
            yield sse("error", {"message": str(exc)})
            return
        llm_ms = round((time.perf_counter() - llm_start) * 1000, 1)

        answer = "".join(pieces).strip()
        rule2_enforced = False
        if needs_rule2_enforcement(request.question, chunks):
            answer, rule2_enforced = enforce_rule2(answer)

        yield sse("done", {
            "answer": answer,
            "context_used": bool(chunks),
            "rule2_enforced": rule2_enforced,
            "cache_hit": retrieval["cache_hit"],
            "cache_similarity": retrieval["cache_similarity"],
            "timings": {"retrieval_ms": retrieval["retrieval_ms"], "llm_ms": llm_ms},
            "sources": _source_list(chunks),
        })

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/tutor/session")
def tutor_session(request: TutorRequest) -> dict:
    if request.session_id is None:
        if not request.db or not request.skill_level:
            raise HTTPException(
                status_code=400,
                detail="Starting a session requires db (postgres|mongo) and "
                "skill_level.",
            )
        try:
            session = session_state.create_session(request.db, request.skill_level)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    else:
        session = session_state.get_session(request.session_id)
        if session is None:
            raise HTTPException(
                status_code=404, detail=f"No session {request.session_id!r}"
            )
        if request.skill_level and request.skill_level != session["skill_level"]:
            session = session_state.update_skill(
                request.session_id, request.skill_level
            )
        if request.advance:
            session = session_state.advance_session(request.session_id)

    if session["current_topic"] is None:
        return {
            "status": "complete",
            "session": session,
            "answer": "Curriculum complete — every topic has been covered. "
            "Start a new session to revisit a database from the beginning.",
        }

    # Ground the lesson in KB docs for the current topic where they exist;
    # topics without ingested docs honestly fall back to Rule 2 behavior.
    # The learner's message joins the retrieval query — a follow-up naming a
    # specific feature (e.g. MERGE) must pull that chunk into context, or the
    # model answers it from stale training memory (found in Phase 8 testing).
    retrieval_query = f"{session['db']} {session['current_topic']}"
    if request.message:
        retrieval_query += f" {request.message[:300]}"
    chunks = retrieve_and_select(retrieval_query)
    context = format_chunks(chunks) if chunks else ""
    user_input = (
        request.message
        or f"Teach me the current topic: {session['current_topic']}."
    )
    prompt = build_prompt(
        user_input,
        retrieved_chunks=context,
        mode="tutor",
        learner_profile=session_state.learner_profile(session),
    )
    answer = generate(prompt)
    rule2_enforced = False
    if needs_rule2_enforcement(retrieval_query, chunks):
        answer, rule2_enforced = enforce_rule2(answer)
    return {
        "status": "ok",
        "session": session,
        "answer": answer,
        "context_used": bool(chunks),
        "rule2_enforced": rule2_enforced,
        "sources": [
            {key: c[key] for key in ("id", "source", "heading", "distance")}
            for c in chunks
        ],
    }


@app.post("/recommend")
def recommend(request: RecommendRequest) -> dict:
    known_signals = None
    if request.repo_path:
        try:
            known_signals = scan_repo(request.repo_path)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    provided = rubric.merge_signals(request.requirements, known_signals)
    missing = rubric.missing_fields(provided)
    if missing:
        # Deterministic ask-only-for-missing (FR4) — no LLM call until the
        # required inputs are complete.
        return {
            "status": "need_input",
            "missing": missing,
            "questions": rubric.questions_for(missing),
            "prefilled": {
                k: v for k, v in provided.items() if k not in request.requirements
            },
            "known_signals": known_signals,
        }

    user_input = rubric.build_recommendation_input(provided, notes=request.notes)
    # Ground the recommendation in KB docs where they genuinely apply
    # (consistency/transactions/scaling chunks); the relevance filter keeps
    # unrelated docs out, and with no relevant docs Rule 2 applies as usual.
    retrieval_query = " ".join(
        provided[field] for field in ("data_shape", "access_patterns", "consistency")
    )
    chunks = retrieve_and_select(retrieval_query)
    context = format_chunks(chunks) if chunks else ""
    prompt = build_prompt(
        user_input,
        retrieved_chunks=context,
        mode="recommend",
        known_signals=rubric.format_signals(known_signals),
    )
    answer = generate(prompt)
    answer, score_report = rubric.enforce_scores(answer)
    if score_report["status"] == "non_numeric":
        # Section 7: reject/re-request on non-numeric score cells. A temp-0
        # retry would reproduce the same output, so re-request with slight
        # variation; keep the retry only if it actually parses clean.
        logger.info(
            "[recommend] non-numeric score cells %s — re-requesting",
            score_report["non_numeric_cells"],
        )
        retry_answer, retry_report = rubric.enforce_scores(
            generate(prompt, temperature=0.3)
        )
        if retry_report["status"] == "ok":
            answer, score_report = retry_answer, retry_report
    rule2_enforced = False
    if needs_rule2_enforcement(retrieval_query, chunks):
        answer, rule2_enforced = enforce_rule2(answer)
    return {
        "status": "ok",
        "answer": answer,
        "context_used": bool(chunks),
        "rule2_enforced": rule2_enforced,
        "known_signals": known_signals,
        "score_enforcement": score_report,
        "sources": [
            {key: c[key] for key in ("id", "source", "heading", "distance")}
            for c in chunks
        ],
    }


# ---------------------------------------------------------------------------
# Phase 12: dashboard read endpoints. All are cheap/local (file reads, one
# SQLite count query, an optional docker ps) — no LLM calls, no retrieval.
# ---------------------------------------------------------------------------

_DASHBOARD_CACHE_TTL_SECONDS = 60  # Section 10: short-TTL, read far more than it changes
_dashboard_cache: dict = {"computed_at": 0.0, "body": None}


def _paginate(items: list, page: int, page_size: int) -> dict:
    page = max(page, 1)
    page_size = max(1, min(page_size, 100))
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": len(items),
            "total_pages": max(1, -(-len(items) // page_size)),
        },
    }


@app.get("/dashboard/summary")
def dashboard_summary() -> dict:
    """One aggregated call for the whole dashboard overview page — the
    frontend must never fan this out into 6+ separate requests (Section 10).
    Cached server-side for _DASHBOARD_CACHE_TTL_SECONDS."""
    now = time.monotonic()
    if _dashboard_cache["body"] is not None and (
        now - _dashboard_cache["computed_at"] < _DASHBOARD_CACHE_TTL_SECONDS
    ):
        return _dashboard_cache["body"]

    kb_meta = _load_json(
        INGEST_META_PATH, {"per_db": {}, "total_chunks": 0, "last_ingested_at": None}
    )
    baseline_data = _load_json(BASELINE_INDEX_PATH, {"baselines": [], "current_canonical": None})
    incidents = _load_json(INCIDENTS_PATH, {"incidents": []})["incidents"]
    canonical = next(
        (b for b in baseline_data["baselines"] if b["version"] == baseline_data.get("current_canonical")),
        None,
    )
    tutor = session_state.list_sessions(page=1, page_size=1)
    sandbox = docker_manager.list_active_sessions()

    body = {
        "dbs_covered": {"count": len(kb_meta["per_db"]), "list": sorted(kb_meta["per_db"])},
        "latest_eval": canonical,
        "incidents": {
            "category_a_open": sum(
                1 for i in incidents if i["category"] == "A" and i["status"] != "fixed"
            ),
            "category_b_open": sum(
                1 for i in incidents if i["category"] == "B" and i["status"] != "fixed"
            ),
        },
        "cache": semantic_cache.stats(),
        "tutor_sessions": {
            "active": tutor["active_count"],
            "total": tutor["pagination"]["total_items"],
        },
        "sandbox_sessions": {
            "active": sandbox["active_count"],
            "docker_available": sandbox["docker_available"],
        },
        "knowledge_base": {
            "total_chunks": kb_meta["total_chunks"],
            "last_ingested_at": kb_meta["last_ingested_at"],
        },
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
    _dashboard_cache["body"] = body
    _dashboard_cache["computed_at"] = now
    return body


@app.get("/dashboard/activity")
def dashboard_activity(days: int = 14) -> dict:
    """Real /ask call volume per day, over cache_events — not cached like
    /dashboard/summary since it's cheap (one grouped SQLite query) and the
    dashboard wants it fresh after a just-run query."""
    days = max(1, min(days, 90))
    return {"days": semantic_cache.daily_activity(days)}


@app.get("/eval/history")
def eval_history(page: int = 1, page_size: int = 20) -> dict:
    """Baseline version list, newest first, with the annotated deltas
    recorded in baseline_index.json (kept in sync with PROJECT.md Section 7
    by hand — the human-reviewed findings are the source of truth, this is
    the structured index of them)."""
    data = _load_json(BASELINE_INDEX_PATH, {"baselines": [], "current_canonical": None})
    newest_first = list(reversed(data["baselines"]))
    result = _paginate(newest_first, page, page_size)
    result["current_canonical"] = data.get("current_canonical")
    return result


@app.get("/knowledge-base/stats")
def knowledge_base_stats() -> dict:
    """Per-DB chunk counts, versions, and topics, plus when the KB was last
    (re)ingested. Written by backend/rag/ingest.py on every ingest run."""
    stats = _load_json(INGEST_META_PATH, None)
    if stats is None:
        raise HTTPException(
            status_code=503,
            detail="Knowledge base has not been ingested yet — run "
            "python -m backend.rag.ingest",
        )
    return stats
