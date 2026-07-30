# DBSage

An AI agent specialized exclusively in databases — expert Q&A, database
recommendation, and adaptive tutoring — running entirely locally during the
validation phase (Ollama + Chroma + Docker sandbox, zero recurring cost).

**Full spec:** [PROJECT.md](PROJECT.md) (single source of truth).
**Architecture reference:** [DESIGN.md](DESIGN.md).

## Status

Phase 12 (web dashboard) backend layer AND the frontend sidebar shell +
Dashboard overview + Ask page are complete and browser-verified (React +
Vite + TS in `frontend/`; `npm run dev` on :5173, proxies `/api/*` to the
backend on :8000 — see the entries at the end of this section for both
halves). Phases 1-9 complete — all MVP Definition of Done
items (PROJECT.md Section 2) are checked; Phase 10 (DB coverage expansion) is
underway. `backend/llm/client.py`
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
commentary. Phase 10 adds MySQL 8.4 to the knowledge base (`knowledge_base/
mysql/8.4/`: indexing, transactions-acid, crud, innodb-locking — the InnoDB
locking file is the deliberate architecture-contrast doc against Postgres's
MVCC) plus a single-DB retrieval filter (`main.py: detect_db_filter`) that
stops syntactically-close DBs from cross-contaminating single-DB queries, and
a Rule 1 addition so ambiguous no-DB-specified questions get per-database
answers instead of silently picking one. Baselines: `baseline_v3.md` (49
entries; Postgres/Mongo entries unchanged at 92.6%; one new MySQL retrieval
gap found and logged, not yet fixed — see the file for details).

Phase 10 also adds Redis 8.0 (`knowledge_base/redis/8.0/`: data-types,
expiry-ttl, persistence, commands-crud — persistence is the deliberate
architecture-contrast doc, since Redis is in-memory-first with optional
durability, the inverse of the other three DBs' disk-first model). The
deliberate Redis-TTL-vs-MongoDB-TTL-index overlap check came back clean in
both directions; `redis-syn-001` in the eval set is a permanent regression
test for it. Baseline: `baseline_v4.md` (59 entries; corrected entry-level
correctness 92.2% raw / 96.1% human-adjusted — see the file, the script's own
raw numbers double-count one already-known error as fixed when it wasn't).
Two process findings from this run, worth knowing before adding CosmosDB:
(1) a durable prompt change (the Rule 1 multi-DB clause) between eval runs
regenerates every answer's exact text at temperature 0, even for unrelated
questions — expected, not instability, but it invalidates byte-diff
regression checks for that run; content-level checking (coverage + expanded
manual reads) is required instead. (2) Validate future paraphrase pairs with
single-item `encode([text])` calls, not batched `encode([a, b])` — batching
inflated a real pair's similarity from 0.9154 (live) to 0.9920 (offline),
enough to make it clear the 0.92 cache threshold in validation but miss it
at runtime.

Phase 10 also adds Azure Cosmos DB for NoSQL (`knowledge_base/cosmosdb/
nosql/`: data-model-partitioning, consistency-levels, crud, request-units —
RU-based per-request costing is the architecture-contrast doc, since no
other DB in this KB meters individual operations in a normalized unit that
directly determines both cost and whether the next request succeeds; Cosmos
has no customer-facing version number, so the API surface (NoSQL, not
MongoDB/Cassandra/Gremlin/Table) is documented as the meaningful "version"
instead). Baseline: `baseline_v5.md` (71 entries) — **the first DB addition
that measurably degraded correctness**, unlike MySQL/Redis: corrected
entry-level correctness dropped to 84.1% raw / 92.1% adjusted (from v4's
92.2%/96.1%), and even restricted to only the 51 pre-existing entries
(CosmosDB's own content excluded entirely) it still dipped to 90.2%/94.1%.
Two confirmed causes: (1) a fabricated `CREATE CONTAINER ... WITH (...)` SQL
DDL syntax in `cosmos-ru-002` that doesn't exist in Cosmos DB at all — a
Rule 6 violation on a 100%-keyword-scored answer; (2) `redis-syn-001` (a
Redis-vs-MongoDB TTL comparison, unchanged since v2) regressed from 100% to
67% coverage with zero Redis/Mongo content changes — CosmosDB's TTL content
now crowds MongoDB's chunks out of the unfiltered top-4 for that 2-DB
comparison query, and the answer still claims full grounding it no longer
has. `detect_db_filter()` protects single-DB questions; two-DB comparison
questions have no equivalent protection and will likely get worse with each
future DB added — flagged as needing a structural fix (guarantee at least
one chunk per named DB) before the next addition, not further deferral.
Also: `my-innodb-001`'s known fabrication reproduced identically for a third
straight run, upgrading it from "tracked" to "confirmed stable, needs an
actual fix." Three off-KB leaks found (CosmosDB content answering DynamoDB/
Cassandra questions) — two of three self-disclosed the mismatch and dropped
confidence correctly, one didn't; all three were invisible to the eval
script's own `rule2_api_rate` metric, which only checks entries with zero
retrieved context, not wrong-database context.

All four v5 findings fixed and re-verified — `baseline_v6.md` (71 entries).
(1) `needs_rule2_enforcement()` in `main.py`: forces Low/unverified when the
question names a database (in-KB or not — `OUT_OF_KB_DB_PATTERNS` covers
DynamoDB/Cassandra/Neo4j/Oracle/SQL Server/Pinecone/Weaviate/Milvus/pgvector,
everything the persona claims expertise in but hasn't ingested) that none of
the retrieved chunks are actually from, even when `context_used` is true. All
3 leaks now correctly end at Low confidence. (2) `retrieve_and_select()` +
`select_chunks_multi_db()`: when exactly two known DBs are named, each is
retrieved and filtered independently and gets an equal share of the context
budget, instead of one global unfiltered ranking. `redis-syn-001` back to
100%. Side effect worth a future decision: this also correctly re-routed
`cosmos-ttl-001` (which also names two DBs) and revealed its v5 "100%" score
was itself ungrounded on the MongoDB side — the fix surfaced a pre-existing
problem rather than causing a new one, but the rigid equal split cost some
depth on the richer side; a minimum-1-per-DB (not equal-split) allocation is
the recommended refinement, not yet implemented. (3) `cosmos-ru-002`
confirmed Category B (the target chunk ranks #1, fully in context; the
fabricated `CREATE CONTAINER ...` SQL DDL syntax persists byte-identical) —
correctly reclassified, not a retrieval bug. (4) `my-innodb-001` resolved: the
two highest-ranked chunks for this question were near-empty `(intro)` stubs
carrying no real content; added substantive intro paragraphs to `indexing.md`
and `innodb-locking.md`, including the FULLTEXT-since-5.6 fact, confirmed
fixed live and in the full run.

Corrected entry-level correctness: 87.3% raw / 93.7% adjusted (up from v5's
84.1%/92.1%) — and the original pre-CosmosDB 51-entry set now scores 94.1%/
98.0%, *higher than v4's own baseline on those same 51 entries* (92.2%/96.1%).
One operational anomaly this run: two entries took 5.6 hours and 88 minutes
respectively (vs. the normal 35-200s) for reasons unrelated to these fixes —
likely serving-side resource contention, not investigated further; flagged in
case it recurs.

**Phase 12 backend (web dashboard) — built and verified, frontend not started.**
Four endpoints per PROJECT.md Section 10: `GET /dashboard/summary` (one
aggregated call, 60s server-side TTL cache, confirmed working), `GET
/eval/history` (paginated, newest-first, backed by a new hand-maintained
`backend/eval/baseline_index.json` — real numbers verified against the actual
`baseline_v1.md`-`v6.md` files), `GET /knowledge-base/stats` (per-DB chunk/
version/topic counts + last-ingestion timestamp, written by `ingest.py` on
every run into `backend/knowledge_base_meta.json`), and `POST /ask/stream`
(SSE). Also added `backend/eval/incidents.json`, a structured Category A/B
incident log (6 fixed Category A, 4 open-tracked Category B — matches
PROJECT.md Section 7 exactly) backing the dashboard's incident-count cards,
and live cache-hit-rate tracking (`semantic_cache.log_event()`/`stats()` —
the existing cache table only ever recorded misses, so hit rate had no data
source until now).

`/ask/stream` verified live against real generation, not just unit-tested:
sources arrive ~7s in, first token at ~82s (a 74s gap — sources genuinely
render well before generation starts), 400 tokens streamed over 113s with
distinct timestamps (real incremental streaming, not a buffered dump). The
Rule 2 streaming design question — `enforce_rule2()` needs the *complete*
answer text, which can't be corrected after tokens are already streamed to
the client — resolved as: stream raw tokens live, but the closing `done`
event always carries the complete, authoritative, possibly-corrected answer;
client contract is "if `done.rule2_enforced` is true, replace the streamed
text with `done.answer`." Verified both ways live, including the correction
case (a Cassandra question that leaked CosmosDB content streamed the model's
own wrong High-confidence claim, then `done.answer` correctly overrode it to
Low/unverified).

**Phase 12 frontend — sidebar shell, Dashboard overview, Ask page (browser-
verified, screenshots reviewed, not just typechecked).** `frontend/`: React +
Vite + TS, dark-only design tokens (deliberate, per Section 10's "dark
analytics dashboard" genre), no component library. `frontend-design` (the
skill PROJECT.md pointed to) doesn't exist in this environment — asked the
user rather than guessing a substitute; they chose to proceed on judgment.
`dataviz` (which does exist) was used for the eval-trend chart: a real
2-series line chart with a palette validated against the app's actual dark
surface via the skill's own script, plus a status-encoded ring per marker and
a live-annotation hover tooltip, screenshotted and read.

Found and fixed a real bug before any page worked: the Vite proxy originally
forwarded bare paths (`/ask`, `/recommend`, …) to the backend, which collided
with React Router's client-side pages of the same name — a plain browser GET
to the SPA route `/ask` got proxied to the backend's POST-only `/ask` and
404... actually 405'd, blanking the page. Fixed with an `/api/*` prefix +
rewrite, so page routes and API routes can never collide again as more pages
land.

`/ask/stream`'s binding contract (stream raw tokens live; on the closing
`done` event, if `rule2_enforced` is true, replace the displayed text with
`done.answer`) was verified with actual before/after text capture — polled
the DOM while the submit button was still disabled to catch the model's raw,
uncorrected `Confidence: High` claim on screen mid-stream, then confirmed the
final text correctly read `Confidence: Low` after `done` landed. The
standalone unverified-flag chip and the separate "Confidence corrected"
banner were confirmed to fire on their own distinct conditions (no context at
all, vs. wrong-database context), not conflated.

Known model limitation (2026-07-17): qwen2.5-coder:14b does not reliably honor
Rule 2 on its own — for off-knowledge-base questions it answers from memory and
fabricates a docs citation, even at temperature 0. `/ask` therefore enforces
the Low/unverified confidence line in code when no context was retrieved
(`rule2_enforced: true` in the response). Track raw compliance in the Phase 6
eval set; this is a data point for the Section 9 migration decision.

**Phase 12 dashboard re-theme (2026-07-30, explicit user override of the
earlier "don't copy the palette" design direction — logged transparently in
PROJECT.md's Section 10 "Superseded" note).** Re-skinned the dashboard to the
navy/indigo palette of the reference screenshot the user pointed at, kept
DBSage's own real metrics/branding. Two decisions worth remembering:

- The reference's "Pass vs fail" chart is a 2-slice donut; the `dataviz`
  skill's anti-pattern list explicitly calls that shape out (→ use a stat
  tile/meter instead). Surfaced the conflict to the user with
  `AskUserQuestion` instead of picking either side silently — they chose the
  skill's recommendation, shipped as a progress-ring meter
  (`PassRateMeter.tsx`) instead of a literal donut.
- Rather than leave both of the reference's lower charts as placeholders,
  checked whether real data existed for either — it did: `cache_events`
  (added earlier in Phase 12 for the cache-hit-rate stat) had been logging a
  timestamped row per real `/ask` call all along, just never aggregated.
  Added `daily_activity()` + `GET /dashboard/activity` and built a real
  per-day query-volume bar chart from it. The other lower chart
  (evaluation-type distribution) has no real backing data, so it stayed an
  explicit, honestly-worded placeholder card rather than being faked.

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

**Configuration (`.env`, added 2026-07-31):** every host/port DBSage talks to
(Ollama, the FastAPI backend, the Vite dev server) is read from a `.env` file
via `python-dotenv` / Vite's own `loadEnv` — nothing is hardcoded in source
anymore. Copy the example files and adjust if you're not running everything
on localhost with the default ports:

```
cp .env.example .env                    # DBSAGE_OLLAMA_URL, DBSAGE_LLM_MODEL, DBSAGE_API_URL
cp frontend/.env.example frontend/.env  # VITE_DEV_PORT, VITE_BACKEND_URL
```

Both `.env` files are gitignored (only the `.env.example` templates are
tracked). `backend/llm/client.py`, `cli/dbsage.py`, and
`backend/eval/run_eval.py` each `load_dotenv()` the root `.env` themselves
(don't rely on import order — reads happen at each module's own top level);
`frontend/vite.config.ts` reads `frontend/.env` via Vite's `loadEnv()` since
`vite.config.ts` runs in Node, not the browser. `DBSAGE_API_URL` and
`VITE_BACKEND_URL` both point at the backend — keep them in sync if you move
it off port 8000.
