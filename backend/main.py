"""FastAPI app exposing /ask (Phase 3).

/recommend, /tutor/session, and /ingest arrive in later phases (PROJECT.md
Section 10). The semantic cache is deliberately not wired in yet — Phase 5.

Run from the repo root: python -m uvicorn backend.main:app --port 8000
"""

import logging
import re
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.cache import semantic_cache
from backend.decision_engine import rubric
from backend.decision_engine.repo_scanner import scan_repo
from backend.llm.client import build_prompt, generate
from backend.rag.ingest import get_embedder
from backend.rag.retrieve import get_chunks_by_ids, retrieve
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


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    # Retrieval stage: embed once, check the semantic cache, fall back to
    # vector search. The cache only skips the search — never the LLM call
    # (Rule 2 compliance is phrasing-sensitive even with identical context).
    retrieval_start = time.perf_counter()
    embedding = get_embedder().encode([request.question])[0]
    cached = semantic_cache.lookup(embedding)
    cache_similarity = None
    if cached is not None:
        chunks = get_chunks_by_ids(cached["chunk_ids"])
        cache_similarity = cached["similarity"]
        logger.info(
            "[semantic-cache] HIT sim=%s: %r ~ cached %r",
            cached["similarity"],
            request.question,
            cached["cached_query"],
        )
    else:
        chunks = retrieve_and_select(request.question, embedding=embedding)
        semantic_cache.store(
            request.question, embedding, [c["id"] for c in chunks]
        )
        logger.info("[semantic-cache] MISS: %r (stored)", request.question)
    retrieval_ms = round((time.perf_counter() - retrieval_start) * 1000, 1)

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
        "cache_hit": cached is not None,
        "cache_similarity": cache_similarity,
        "timings": {"retrieval_ms": retrieval_ms, "llm_ms": llm_ms},
        "sources": [
            {key: c[key] for key in ("id", "source", "heading", "distance")}
            for c in chunks
        ],
    }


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
