# DBSage

An AI agent specialized exclusively in databases — expert Q&A, database
recommendation, and adaptive tutoring — running entirely locally during the
validation phase (Ollama + Chroma + Docker sandbox, zero recurring cost).

**Full spec:** [PROJECT.md](PROJECT.md) (single source of truth).
**Architecture reference:** [DESIGN.md](DESIGN.md).

## Status

Phases 1-9 complete — all MVP Definition of Done items (PROJECT.md Section 2)
are checked. `backend/llm/client.py`
provides the single LLM interface (Ollama, `qwen2.5-coder:14b`, temperature 0),
the RAG pipeline (`backend/rag/ingest.py` + `retrieve.py`) serves curated
PostgreSQL 17 and MongoDB 8.0 docs from Chroma via all-MiniLM-L6-v2 embeddings,
and `backend/main.py` exposes `POST /ask` (retrieval → Section 7 prompt → LLM,
with a relevance cutoff and backend-enforced Rule 2 for ungrounded answers).
Ingest with `python -m backend.rag.ingest`; serve with
`python -m uvicorn backend.main:app --port 8000`. Phase 4 adds the Typer CLI:
`.\dbsage ask "your question"` from the repo root (Windows shim `dbsage.cmd`
wraps `python cli/dbsage.py`; set `DBSAGE_API_URL` if the backend isn't on
localhost:8000). Answers show cited sources; when no matching documentation is
found, the CLI prints a visible `[unverified — no matching documentation
found]` flag. Phase 5 adds the SQLite semantic retrieval cache
(`backend/cache/semantic_cache.py`, cosine similarity >= 0.92 reuses cached
chunk IDs and skips the vector search — never the LLM call); `/ask` reports
`cache_hit`/`cache_similarity`/`timings`. Phase 6 adds the 37-entry eval set
(`backend/eval/eval_set.jsonl`) and runner (`run_eval.py`); measured baselines
with human-review notes: `baseline_v1.md` (pre-retrieval-fix reference,
entry-level correctness 88.9%) and `baseline_v2.md` (current regression
baseline after the same-document min-2 retrieval supplement, 92.6% — clears
the MVP's >=90% gate). Phase 7 adds `/recommend`
(`backend/decision_engine/rubric.py` — deterministic required-inputs check,
asks only for missing fields without an LLM call; plus
`repo_scanner.py` — structured-signals-only local repo scan that pre-fills
stack/data-shape and never opens .env/credential-pattern files) and the CLI
commands `dbsage recommend` (conversational) / `dbsage recommend --repo <path>`
(`--no-input` lists missing fields and exits 2 for scripting); recommend-mode
prompts include the KNOWN SIGNALS slot and a Known Infrastructure output
field, and score-table totals are recomputed in code (`rubric.enforce_scores`
— totals are either "(recomputed)" or flagged "(unverified — model-stated)").
Phase 8 adds `/tutor/session` (`backend/tutor/session_state.py` — Section 11
curricula for postgres/mongo, SQLite-persisted per-learner progress at
`backend/tutor_sessions.db`) and the `dbsage tutor` CLI; lessons are
RAG-grounded per topic + learner message. Phase 9 adds the Docker sandbox
(`backend/sandbox/docker_manager.py` + `dbsage practice <db>`): disposable
postgres:17/mongo:8 containers, no published ports, seed -> query -> teardown
with a finally-guaranteed removal plus a labeled-container sweep at session
start that recovers from hard-interrupted runs; results get grounded /ask
commentary. Next: Phase 10 (expand DB coverage).

Known model limitation (2026-07-17): qwen2.5-coder:14b does not reliably honor
Rule 2 on its own — for off-knowledge-base questions it answers from memory and
fabricates a docs citation, even at temperature 0. `/ask` therefore enforces
the Low/unverified confidence line in code when no context was retrieved
(`rule2_enforced: true` in the response). Track raw compliance in the Phase 6
eval set; this is a data point for the Section 9 migration decision.

## Quickstart (current state)

Requires a running Ollama server with `qwen2.5-coder:14b` pulled.

```
pip install -r backend/requirements.txt
python backend/llm/client.py "Explain MVCC in PostgreSQL in one paragraph."
```

Or from Python:

```python
from backend.llm.client import generate, build_prompt

print(generate("raw prompt"))                       # Phase 1 interface
print(generate(build_prompt("How do Postgres indexes work?", mode="qa")))
```

Configuration via environment variables: `DBSAGE_OLLAMA_URL` (default
`http://localhost:11434`), `DBSAGE_LLM_MODEL` (default `qwen2.5-coder:14b`).
