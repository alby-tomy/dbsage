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


def select_chunks(results: list[dict]) -> list[dict]:
    """Relevance filter + single-chunk supplement (shared by /ask and /recommend)."""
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
        results = retrieve(request.question, k=RETRIEVE_K, embedding=embedding)
        chunks = select_chunks(results)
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
    if not chunks:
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

    user_input = rubric.build_recommendation_input(
        provided, known_signals=known_signals, notes=request.notes
    )
    # Ground the recommendation in KB docs where they genuinely apply
    # (consistency/transactions/scaling chunks); the relevance filter keeps
    # unrelated docs out, and with no relevant docs Rule 2 applies as usual.
    retrieval_query = " ".join(
        provided[field] for field in ("data_shape", "access_patterns", "consistency")
    )
    chunks = select_chunks(retrieve(retrieval_query, k=RETRIEVE_K))
    context = format_chunks(chunks) if chunks else ""
    prompt = build_prompt(user_input, retrieved_chunks=context, mode="recommend")
    answer = generate(prompt)
    rule2_enforced = False
    if not chunks:
        answer, rule2_enforced = enforce_rule2(answer)
    return {
        "status": "ok",
        "answer": answer,
        "context_used": bool(chunks),
        "rule2_enforced": rule2_enforced,
        "known_signals": known_signals,
        "sources": [
            {key: c[key] for key in ("id", "source", "heading", "distance")}
            for c in chunks
        ],
    }
