"""FastAPI app exposing /ask (Phase 3).

/recommend, /tutor/session, and /ingest arrive in later phases (PROJECT.md
Section 10). The semantic cache is deliberately not wired in yet — Phase 5.

Run from the repo root: python -m uvicorn backend.main:app --port 8000
"""

import logging
import re
import time

from fastapi import FastAPI
from pydantic import BaseModel

from backend.cache import semantic_cache
from backend.llm.client import build_prompt, generate
from backend.rag.ingest import get_embedder
from backend.rag.retrieve import get_chunks_by_ids, retrieve

logger = logging.getLogger("uvicorn.error")  # visible in uvicorn's output

# Chunks with cosine distance above this are treated as irrelevant. Measured
# 2026-07-17 on the starting KB: on-topic hits score 0.33-0.53, off-KB
# questions (Redis/Cassandra) 0.59+. Re-tune against the Phase 6 eval set.
RELEVANCE_MAX_DISTANCE = 0.58
TOP_K = 4

app = FastAPI(title="DBSage", version="0.1.0")


class AskRequest(BaseModel):
    question: str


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
        results = retrieve(request.question, k=TOP_K, embedding=embedding)
        chunks = [c for c in results if c["distance"] <= RELEVANCE_MAX_DISTANCE]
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
