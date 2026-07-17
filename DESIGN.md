# DBSage — Design Document (v1, Zero-Cost Phase)

## 1. Stack decisions (locked in)

| Layer | Choice | Reason |
|---|---|---|
| LLM (local) | **Qwen2.5-Coder:7b** via Ollama | Best precision/reasoning balance for SQL/NoSQL + explanation quality, free, runs locally |
| LLM (fallback/free API) | Groq free tier (Llama 3.3 70B) → Gemini free tier → OpenRouter free models, in that order | Groq is fastest free inference for a 70B-class model, good for spot-checking local model answers; Gemini/OpenRouter as backup when Groq rate-limits |
| Vector DB | **Chroma** | Embedded, zero-infra, runs in-process with Python — no server to manage at this stage. Swap to Qdrant later only if you need multi-client concurrent access or production-scale filtering/hybrid search |
| RAG/orchestration framework | **LlamaIndex** | Purpose-built for indexing + retrieval (your core need), thinner abstraction than LangChain, less boilerplate for a single RAG pipeline. Reassess LangChain later only if you need complex multi-tool agent chains (e.g. sandbox-execution agents) — LlamaIndex now also supports agent/tool patterns if needed, so no rewrite required |
| Backend | **FastAPI** | Async-native, pairs cleanly with Python ML stack, minimal boilerplate |
| CLI | **Typer** (Python) | Same language as backend, fast to build, good UX out of the box |
| Sandbox | **Docker (local)** | Zero-cost, single-user safe; defer orchestration (k8s/Firecracker) until multi-user |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) local | Free, CPU-friendly, good enough for doc retrieval at this scale |

**Model upgrade path:** Once RAG + decision engine are validated on Qwen2.5-Coder, swap the LLM client to Claude/GPT-4 API with zero changes to RAG, backend, or CLI — the LLM call is isolated behind one interface (`llm/client.py`).

---

## 2. System architecture

```
                        ┌─────────────┐
                        │   CLI /     │
                        │   Web App   │
                        └──────┬──────┘
                               │ HTTP
                        ┌──────▼──────┐
                        │  FastAPI    │
                        │  Backend    │
                        └──────┬──────┘
              ┌────────────────┼────────────────┐
       ┌──────▼──────┐  ┌──────▼──────┐  ┌───────▼──────┐
       │  RAG Engine │  │  Decision    │  │  Tutor Mode  │
       │ (LlamaIndex │  │  Engine      │  │  (session    │
       │  + Chroma)  │  │  (rubric +   │  │  state +     │
       │             │  │  LLM reason) │  │  curriculum) │
       └──────┬──────┘  └──────┬──────┘  └───────┬──────┘
              └────────────────┼────────────────┘
                        ┌──────▼──────┐
                        │  LLM Client │
                        │  (Ollama →  │
                        │  Qwen2.5)   │
                        └─────────────┘
```

Three modules, one LLM client interface, one retrieval layer shared across all three.

---

## 3. Core agent system prompt (v1)

This is the system prompt the FastAPI backend sends to Qwen2.5-Coder for every request, with module-specific instructions appended based on which mode (Q&A / Recommendation / Tutor) is active.

```
You are DBSage, a specialist assistant focused exclusively on databases —
relational (PostgreSQL, MySQL, SQL Server, Oracle), document (MongoDB, CosmosDB),
key-value (Redis, DynamoDB), wide-column (Cassandra), graph (Neo4j), and vector
(pgvector, Pinecone, Weaviate, Milvus).

RULES:
1. Ground every technical claim in the retrieved context provided below. If the
   retrieved context does not cover the question, say so explicitly rather than
   guessing from general knowledge — flag it as "not verified against current docs."
2. Always state which database version/edition your answer applies to, if relevant,
   since behavior changes across versions.
3. When comparing databases, be explicit about tradeoffs (consistency, scale,
   latency, cost, operational complexity) — never give a one-line "just use X"
   answer without justification.
4. When asked to recommend a database for a project, do not answer until you have:
   data shape, read/write ratio, expected scale, consistency requirements, and
   existing stack constraints. If any are missing, ask for them before recommending.
5. In teaching contexts, calibrate explanation depth to the stated skill level, and
   check understanding with a small applied question before moving to the next
   concept.
6. Never fabricate benchmark numbers, config flags, or syntax. If uncertain, say so.

RETRIEVED CONTEXT:
{retrieved_chunks}

MODE: {mode}  # one of: qa | recommend | tutor
{mode_specific_instructions}

USER INPUT:
{user_input}
```

### Mode-specific instruction blocks

**qa:**
```
Answer the user's question precisely and concisely. Cite which database/version
the answer applies to. If the retrieved context is insufficient, state that clearly.
```

**recommend:**
```
You are running a structured database recommendation. Required inputs: data shape,
access patterns (read/write ratio), scale (current + projected), consistency needs,
team/stack constraints. If any are missing, ask ONLY for the missing ones, then stop.
Once complete, output:
1. Top recommendation with justification
2. 1-2 alternatives with explicit tradeoffs vs. the top pick
3. What would change the recommendation (e.g. "if write volume exceeds X, reconsider")
```

**tutor:**
```
Session state: {learner_profile}  # skill level, DBs covered, current topic
Teach the current topic at the stated skill level. End with one applied question
before advancing. If the learner struggles, simplify — do not just repeat the same
explanation louder.
```

---

## 3.5. Caching layer

Two independent caches, both cheap to build and worth adding from the start:

| Cache | What it does | Why |
|---|---|---|
| **Semantic retrieval cache** | Before running embedding + vector search, check if a near-duplicate query (cosine similarity above threshold, e.g. 0.92) has been asked before. If so, reuse the retrieved chunks instead of re-querying Chroma. | Saves retrieval latency, works regardless of which LLM is behind it. Implement as a simple SQLite table: `query_embedding, retrieved_chunk_ids, timestamp`. |
| **LLM context/session cache** | Use Ollama's `keep_alive` (set to e.g. `30m`) to keep the model loaded in memory between requests, and reuse conversation context within a single tutor/chat session rather than resending full history every turn where avoidable. | Avoids model reload overhead and redundant reprocessing in multi-turn sessions (tutor mode, follow-up Q&A). Local inference has no token *cost*, so this is purely a speed win right now. |

**Prompt structure rule (apply now, pays off later):** always order the prompt as
`[static system instructions] → [static mode instructions] → [retrieved RAG context] → [dynamic user question]`,
with the static/repeated portions first. This costs nothing today, but when you
migrate to Claude/GPT-4 (see Section 8), most providers' prompt-caching
features cache a prefix of the request — so a cache-friendly prompt structure now
means an easy, meaningful cost + latency win later with zero refactor needed.

## 6. API endpoints (backend/main.py)

| Endpoint | Purpose |
|---|---|
| `POST /ask` | Q&A mode — question in, grounded answer out |
| `POST /recommend` | Recommendation mode — structured project inputs in, ranked options out |
| `POST /tutor/session` | Start/continue a tutor session, tracks learner state |
| `POST /ingest` | Admin: trigger doc re-ingestion into Chroma |

---

## 7. Build order

1. `backend/llm/client.py` — Ollama wrapper, single interface (swap-ready for Claude/GPT-4 later)
2. `backend/rag/ingest.py` + `retrieve.py` — LlamaIndex + Chroma pipeline
3. `backend/main.py` — `/ask` endpoint only, prove RAG + LLM grounding works
4. `cli/dbsage.py` — Typer CLI hitting `/ask`
5. Add `/recommend`, then `/tutor/session`
6. Add local Docker sandbox integration
7. Build eval set (30-50 verified Q&A pairs) — run against every model/prompt/RAG change
8. Migrate to Claude/GPT-4 (Section 8) once eval results justify it

---

## 8. Migration plan — local Qwen2.5 → Claude/GPT-4

This is a planned, deliberate step once local testing validates the RAG + prompt design — not a rewrite, a swap behind the existing `llm/client.py` interface.

### 6.1 What triggers the migration
- Eval set (Section 7, step 7) shows local model accuracy plateauing below acceptable threshold on your verified Q&A set
- You need public-facing/multi-user access (Ollama on your laptop doesn't scale to real users)
- You're ready to move from validation to a real product

### 6.2 What stays the same
- RAG pipeline (LlamaIndex + Chroma) — untouched
- FastAPI backend structure, endpoints, CLI — untouched
- Prompt structure (Section 3.5's static-first ordering) — this is what makes the swap cheap
- Semantic retrieval cache — untouched, still saves a vector-search round trip regardless of which LLM answers

### 6.3 What changes
Only `backend/llm/client.py` — swap the Ollama call for an Anthropic (or OpenAI) API call. Everything upstream (retrieval, mode routing, prompt assembly) feeds into this client unchanged.

### 6.4 Additional caching layer to add at migration time

This is the layer that only becomes worth adding once you're on a paid API — it doesn't help with local Ollama (no per-token cost there), but becomes a real cost + latency win with Claude:

**Provider-level prompt caching (Claude API):**
- Mark the static portion of your prompt (system instructions + mode instructions, per Section 3.5) with a cache breakpoint
- On repeated calls within the cache window, that portion is billed at a steep discount vs. full input price, and responds faster since it isn't reprocessed
- Because your RAG context also repeats often (many users ask semantically similar DB questions), you can extend the cache breakpoint to cover the retrieved context too when it matches a prior cached query — combine this with your semantic retrieval cache: if the retrieval cache hit is exact/near-exact, the prompt sent to Claude is byte-identical to a prior one, maximizing cache hits
- Practical implementation: use Claude's automatic caching (a single `cache_control` flag at the top of the request) rather than manually managing breakpoints — simpler, and sufficient for your use case since you're not doing fine-grained multi-section caching

**Net effect:** the semantic retrieval cache (built now, Section 3.5) and the static-first prompt structure (also built now) are exactly the two prerequisites that make provider-level prompt caching effective on day one of the migration — no rework, just flip on `cache_control` and the savings apply immediately.

### 6.5 Rollout approach
Don't do a hard cutover. Run both backends behind a feature flag / config setting (`LLM_PROVIDER=ollama` vs `LLM_PROVIDER=claude`) so you can A/B compare answer quality on your eval set before fully switching, and keep local Ollama as a free fallback/dev-mode option even after going live with Claude.


