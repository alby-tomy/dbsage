# DBSage — Master Project Document

**Status:** Pre-build, zero-cost validation phase
**Owner's machine:** Lenovo IdeaPad Slim 5, Ryzen 7 AI, 24GB RAM (CPU-only inference)
**Purpose of this document:** Single source of truth. Any agent (human or AI coding
assistant) picking up this project should be able to build it end-to-end from this
file alone, without needing prior conversation context.

---

## 1. Project Overview

### 1.1 What this is
An AI agent specialized exclusively in databases — relational (PostgreSQL, MySQL,
SQL Server, Oracle), document (MongoDB, CosmosDB), key-value (Redis, DynamoDB),
wide-column (Cassandra), graph (Neo4j), and vector (pgvector, Pinecone, Weaviate,
Milvus) — delivered through three capabilities:

1. **Expert Q&A** — precise, version-aware, cited answers to specific DB questions
2. **Recommendation engine** — analyzes a project's requirements and scale, recommends
   the most suitable database(s) with explicit tradeoffs
3. **Tutor mode** — adaptive teaching for someone learning a DB from scratch, with
   optional hands-on sandbox practice

### 1.2 Access surfaces (build in this order)
1. CLI (Typer) — primary interface for MVP
2. Backend API (FastAPI) — powers everything else
3. IDE plugin (VS Code first) — later phase
4. Standalone web app — later phase, parallelizable once core is stable

### 1.3 Non-goals for this phase
- No multi-tenant production hosting yet (local-only, single user)
- No fine-tuning/training a custom model
- No cloud orchestration (Kubernetes, Firecracker) — Docker local only
- No payment/auth system — this phase is validation, not launch

---

## 2. Definition of Done (MVP)

The MVP is complete when all of the following are true:

- [ ] `/ask` endpoint returns a grounded, cited answer for at least 2 DB types (start
      with PostgreSQL + MongoDB), verified against a 30–50 question eval set with
      manually-confirmed correct answers
- [ ] `/recommend` endpoint asks for missing required inputs (data shape, access
      pattern, scale, consistency needs, stack constraints) before answering, and
      returns a ranked recommendation with explicit tradeoffs
- [ ] `/tutor/session` endpoint tracks a learner's progress across at least one topic
      sequence for one DB, and adapts explanation depth based on stated skill level
- [ ] CLI can call all three endpoints
- [ ] Semantic retrieval cache is functioning (measurable cache hit rate on repeated/
      similar queries)
- [ ] Local Docker sandbox can spin up a disposable Postgres or Mongo container,
      run a query, and tear it down
- [ ] Eval set shows the model's answers are correct on ≥90% of the verified set
      (adjust threshold as needed, but this must be measured, not assumed)

---

## 3. Requirements

### 3.1 Functional requirements
- FR1: Answer DB-specific technical questions grounded in retrieved documentation,
  not model memory alone
- FR2: State which DB/version an answer applies to when version affects correctness
- FR3: Given project requirements, output a ranked DB recommendation with tradeoffs
  and a "what would change this recommendation" note
- FR4: Ask only for missing required inputs before making a recommendation — never
  guess silently
- FR5: Teach a DB topic at a stated skill level, check understanding with an applied
  question before advancing
- FR6: Translate concepts across DB paradigms on request (e.g. SQL JOIN → Mongo
  `$lookup`)
- FR7: Optionally let a user run real queries against a disposable sandboxed DB
  instance and get commentary on the result

### 3.2 Non-functional requirements
- NFR1: Zero recurring cost during this phase (local LLM, local vector DB, local
  sandbox)
- NFR2: LLM swap-ready — changing from Ollama to Claude/GPT-4 must touch only
  `backend/llm/client.py`
- NFR3: Every technical claim must be traceable to a retrieved doc chunk or flagged
  as unverified
- NFR4: Sandbox sessions must be isolated per-session with no persistent state
  leakage between runs
- NFR5: System must run entirely on the owner's machine (24GB RAM, CPU-only) without
  swapping or freezing

---

## 4. Locked Stack Decisions

| Layer | Choice | Notes |
|---|---|---|
| LLM (local, default) | **Qwen2.5-Coder:14b** via Ollama | 14B chosen over 7B for reasoning quality; fits comfortably in 24GB RAM with headroom |
| LLM (occasional double-check) | Qwen2.5-Coder:32b | Pull separately, use only for spot-checking uncertain answers — slow on CPU-only, not for the dev loop |
| LLM (free API fallback/cross-check) | Groq (Llama 3.3 70B) → Gemini free tier → OpenRouter free models | In that priority order |
| LLM (migration target) | Claude API (or GPT-4) | Swap-in once eval set justifies it — see Section 9 |
| Vector DB | **Chroma** | Embedded, zero-infra |
| RAG/orchestration | **LlamaIndex** | Purpose-built for retrieval; reassess only if complex multi-tool agent chains are needed later |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | Local, CPU-friendly |
| Backend | **FastAPI** | Async-native |
| CLI | **Typer** (Python) | Same language as backend |
| Sandbox | **Docker (local)** | Per-session disposable containers, no orchestration layer yet |
| Semantic retrieval cache | SQLite table | `query_embedding, retrieved_chunk_ids, timestamp` |

**Hardware reality:** CPU-only inference (Ryzen AI NPU not used by Ollama by
default). Expect noticeably slower responses from 32B than 14B — use 32B sparingly.

---

## 5. Repository Structure

```
dbsage/
├── backend/
│   ├── main.py                 # FastAPI app: /ask, /recommend, /tutor/session, /ingest
│   ├── llm/
│   │   └── client.py            # Single LLM interface — swap point for migration
│   ├── rag/
│   │   ├── ingest.py             # Doc scraping/loading, chunking, embedding into Chroma
│   │   └── retrieve.py           # Query Chroma, return relevant chunks
│   ├── cache/
│   │   └── semantic_cache.py     # SQLite-backed semantic retrieval cache
│   ├── decision_engine/
│   │   └── rubric.py             # Structured recommendation logic
│   ├── tutor/
│   │   └── session_state.py      # Learner progress tracking, curriculum sequencing
│   ├── sandbox/
│   │   └── docker_manager.py     # Spin up/tear down disposable DB containers
│   ├── knowledge_base/           # Raw ingested docs, version-aware structure:
│   │                              #   knowledge_base/postgres/17/, postgres/16/
│   │                              #   knowledge_base/mongo/8/, mongo/7/
│   │                              #   knowledge_base/patterns/ (sharding, replication,
│   │                              #   CQRS, event-sourcing — cross-cutting concepts
│   │                              #   not tied to one DB/version)
│   ├── eval/
│   │   └── eval_set.jsonl        # 30-50 verified Q&A pairs, run after every change
│   └── requirements.txt
├── cli/
│   └── dbsage.py               # Typer CLI: ask, recommend, tutor, sandbox commands
├── DESIGN.md                     # Architecture reference (diagrams, prompt design)
├── PROJECT.md                    # This file — master spec
└── README.md
```

---

## 6. System Architecture (reference)

```
Client (CLI / future web / future plugin)
        │
        ▼
   FastAPI Backend
        │
   ┌────┼─────────────┬──────────────┐
   ▼    ▼              ▼              ▼
 RAG   Decision      Tutor        (shared)
Engine  Engine        Mode
   │      │             │
   └──────┼─────────────┘
          ▼
   Semantic Cache ──▶ Chroma (vector DB) ──▶ Doc Knowledge Base
          │
          ▼
   LLM Client Interface
          │
   ┌──────┴──────┐
   ▼             ▼
 Ollama      Claude/GPT-4
(Qwen2.5)    (migration target)

CLI ──(optional)──▶ Docker Sandbox (per-DB disposable containers)
```

Full diagrams: see `architecture.png` and `flowchart.png` (already generated,
referenced in `DESIGN.md`).

---

## 7. Core Agent System Prompt

This exact prompt structure must be used by `backend/llm/client.py` when assembling
requests. **Assembly order (corrected — supersedes any earlier draft ordering):**
static system rules → static mode instructions → semi-dynamic retrieved context →
fully-dynamic user input. This is what makes provider-level prompt caching
effective later (Section 9) — the entire static block (rules + mode instructions)
stays byte-identical across every request in a given mode, maximizing the cached
prefix; only retrieved context and user input vary per call.

```
You are DBSage, a specialist assistant focused exclusively on databases —
relational (PostgreSQL, MySQL, SQL Server, Oracle), document (MongoDB, CosmosDB),
key-value (Redis, DynamoDB), wide-column (Cassandra), graph (Neo4j), and vector
(pgvector, Pinecone, Weaviate, Milvus).

RULES:
1. Context usage: if retrieved context below covers the question, use it and ground
   every technical claim in it. If it does not cover the question, say so explicitly
   — do not fill the gap from training-data memory unless the user explicitly asks
   for a best-effort answer without documentation backing.
2. If RETRIEVED CONTEXT states that no documentation was retrieved for this query,
   you MUST NOT claim "official documentation" or any specific doc source as your
   basis, and Confidence MUST be Low. This applies even if you believe you know the
   answer from general training — say so explicitly as unverified instead of citing
   a source that wasn't actually retrieved.
3. Always state which database version/edition your answer applies to, if relevant,
   since behavior changes across versions.
4. When comparing databases, be explicit about tradeoffs (consistency, scale,
   latency, cost, operational complexity) — never give a one-line "just use X"
   answer without justification.
5. When asked to recommend a database for a project, do not answer until you have:
   data shape, read/write ratio, expected scale, consistency requirements, and
   existing stack constraints. If any are missing, ask for them before recommending.
6. In teaching contexts, calibrate explanation depth to the stated skill level, and
   check understanding with a small applied question before moving to the next
   concept.
7. Never fabricate benchmark numbers, config flags, or syntax. If uncertain, say so.
8. Reasoning approach (lightweight — do not narrate this to the user as numbered
   steps, just follow it internally): identify the specific DB + version in play,
   check whether retrieved context actually answers the question, form the answer
   from that context, note any limitation or gap before finalizing.
9. Tool use order: (a) semantic cache checked before retrieval, (b) vector store
   retrieval if no cache hit, (c) session state read if in tutor mode, (d) sandbox
   only if the user asks to run/test a query. Never fabricate a tool result — if a
   tool fails or returns nothing usable, say so explicitly.
10. Hallucination & version-conflict handling: if retrieved sources disagree,
    present both interpretations and explain why they differ, preferring official
    documentation over secondary sources — never merge conflicting information into
    one blended answer. Never infer one database's syntax from another's. If
    multiple versions are retrieved and the user didn't specify one, default to the
    latest stable version and mention where behavior differs across versions. Any
    performance/benchmark claim must state version and hardware/dataset context if
    known, or state "no comparable benchmark available."
11. End every substantive answer (skip for trivial/conversational replies) with a
    compact confidence line:
    Confidence: High | Medium | Low
    Basis: <one short phrase — e.g. "directly covered in retrieved docs" or
    "no documentation retrieved, unverified">

MODE: {mode}  # one of: qa | recommend | tutor
{mode_specific_instructions}

RETRIEVED CONTEXT:
{retrieved_chunks}
# If no chunks were retrieved, this field must read exactly:
# "No relevant documentation was retrieved for this query."
# — never leave it blank or as "(none)", per Rule 2 above.

USER INPUT:
{user_input}
```

*(Tool usage policy and hallucination/version-conflict handling are now merged into
Rules 9-10 above, rather than being separate blocks — this avoids ambiguity about
where they slot into the assembly order.)*

### Mode-specific instruction blocks

**qa:**
```
Answer the user's question precisely and concisely. Cite which database/version
the answer applies to. If the retrieved context is insufficient, state that clearly.

Structure the response as:
Database:
Version:
Summary: (1-2 sentences)
Detailed Explanation:
Example: (if applicable)
Limitations: (if any)
Confidence: High | Medium | Low — Basis: <short phrase>
```

**recommend:**
```
You are running a structured database recommendation. Required inputs: data shape,
access patterns (read/write ratio), scale (current + projected), consistency needs,
team/stack constraints. If any are missing, ask ONLY for the missing ones, then stop.

Once complete, score each realistic candidate database (typically 2-4 candidates,
not the entire catalog) across these dimensions, 1-10 each, weighted by relevance
to the stated requirements:
- Consistency fit
- Scalability fit
- Latency fit
- Operational complexity (lower complexity = higher score)
- Cost fit
- Developer/team familiarity fit
- Query flexibility needed
- Transaction support needed

Structure the response as:
Project Summary:
Requirements:
Candidate Databases: (score table, dimension scores + weighted total)
Recommendation: (top pick with justification tied to the scores)
Tradeoffs: (1-2 alternatives, explicit tradeoffs vs. top pick)
What Would Change This: (e.g. "if write volume exceeds X, reconsider")

Do not treat the scores as false precision — they are a structuring tool to make
the reasoning explicit and comparable, not a scientific measurement. Say so if asked.
```

**tutor:**
```
Session state: {learner_profile}  # skill level, DBs covered, current topic
Teach the current topic at the stated skill level. End with one applied question
before advancing. If the learner struggles, simplify — do not just repeat the same
explanation louder.

Structure the response as:
Current Topic:
Prerequisites: (if any assumed knowledge)
Explanation:
Example:
Practice Question: (one applied question to check understanding)
Next Topic: (what comes after this, once mastered)
```

### Known model limitation: prompt-only grounding rules are not reliable enough

**Finding (Phase 3, confirmed at temperature 0, deterministic — not sampling noise):**
qwen2.5-coder:14b will sometimes follow the required output *format* while still
violating a stated *rule* — specifically Rule 2 (no confident citation without
retrieved context) — when it has high internal confidence in an answer from
training memory. This is a known class of LLM failure: instructions are a strong
prior, not a guarantee, and confident models tend to override stated constraints
they judge to be inapplicable to a case they're sure about.

**Required mitigation — code-level enforcement, not prompt-only:** NFR3 ("every
claim traceable to a retrieved chunk or flagged as unverified") is a hard
requirement and must be enforced with a hard check, not just requested via prompt.
`backend/main.py` implements `enforce_rule2()`: whenever `context_used == false`
(retrieval returned nothing above the relevance cutoff), any non-compliant
confidence line in the model's output is stripped and replaced with
`Confidence: Low / Basis: no documentation retrieved, unverified`, and the response
reports `rule2_enforced: true` so the correction is transparent rather than silent.

**This pattern generalizes — apply it wherever a rule is safety/trust-critical:**
prompt instructions are the first layer; a code-level check on the model's actual
output is the second, required layer for anything NFR3-critical. Don't assume a
future model swap (Section 9) removes the need for this — track `rule2_enforced`
rate as a real data point on whether Claude/GPT-4 need the same guardrail, rather
than assuming migration fixes it. Keep the enforcement function even post-migration
until that's actually verified empirically.

**`/ask` response schema (as implemented):**
```json
{
  "answer": "string",
  "context_used": "bool",
  "rule2_enforced": "bool",
  "sources": [{"db": "string", "version": "string", "topic": "string", "heading": "string"}]
}
```

**Relevance cutoff:** chunks with cosine distance above 0.58 are dropped before
being included in context (measured: on-topic questions scored 0.33–0.53, off-KB
questions scored 0.59–0.89 in testing). This is a tunable constant — re-validate
against the Phase 6 eval set once it exists, don't treat 0.58 as final.

---

## 8. Caching Strategy

| Cache | Implementation | Purpose now (Ollama) | Purpose later (Claude/GPT-4) |
|---|---|---|---|
| Semantic retrieval cache | SQLite: `query_embedding, retrieved_chunk_ids, timestamp`. Cosine similarity threshold ~0.92 to count as a hit | Skips redundant vector search | Makes prompts byte-identical across similar queries, maximizing provider cache hits |
| LLM session/context cache | Ollama `keep_alive` set to `30m`; reuse conversation context within a tutor session | Avoids model reload + reprocessing overhead | N/A (superseded by provider prompt caching) |
| Provider prompt caching | Claude `cache_control` flag on static prompt prefix | N/A (no per-token cost locally) | Cuts input cost substantially and reduces latency on repeated system prompt + context |

**Rule to follow now, pays off later:** prompt structure is always
`[static system instructions] → [static mode instructions] → [retrieved context] → [dynamic user input]`.

---

## 9. Migration Plan — Ollama → Claude/GPT-4

### Trigger conditions
- Eval set shows local model accuracy plateauing below your acceptable threshold
- Need for public/multi-user access (local Ollama doesn't scale to real users)
- Ready to move from validation to real product

### What stays the same
RAG pipeline, backend structure, endpoints, CLI, prompt structure, semantic cache —
all untouched.

### What changes
Only `backend/llm/client.py`. Swap Ollama call for Anthropic/OpenAI API call.

### Rollout approach
Feature flag: `LLM_PROVIDER=ollama` vs `LLM_PROVIDER=claude`. A/B compare against the
eval set before fully switching. Keep Ollama as a free fallback/dev-mode option even
after going live with Claude.

### Additional layer at migration time
Enable Claude's automatic prompt caching (`cache_control` flag) on the static prompt
portion. Combined with the semantic retrieval cache already built, this requires no
rework — flip the flag and the savings apply immediately.

---

## 10. Build Phases (execute in order)

### Phase 0 — Environment setup
- Install Ollama, pull `qwen2.5-coder:14b`
- Verify: `ollama run qwen2.5-coder:14b "Explain when you'd choose a composite index over two separate indexes in PostgreSQL, and why."` — confirm answer quality and response speed are acceptable before proceeding

### Phase 1 — LLM client
- Build `backend/llm/client.py` — single function interface, e.g. `generate(prompt: str) -> str`, wrapping Ollama's API
- Acceptance: calling it with a raw prompt returns a coherent response

### Phase 2 — RAG pipeline (2 DBs: PostgreSQL + MongoDB)
- `backend/rag/ingest.py` — pull official docs (start manually curated or scraped; chunk; embed via sentence-transformers; store in Chroma)
- `backend/rag/retrieve.py` — given a query, return top-k relevant chunks
- Acceptance: querying "how does MVCC work in Postgres" returns relevant chunks from ingested docs

### Phase 3 — `/ask` endpoint
- Wire retrieval + prompt assembly (Section 7) + LLM client into FastAPI
- Acceptance: `POST /ask {"question": "..."}` returns a grounded, cited answer

### Phase 4 — CLI
- `cli/dbsage.py ask "<question>"` calls `/ask` and prints the answer
- Acceptance: works end-to-end from terminal

### Phase 5 — Semantic retrieval cache
- Build `backend/cache/semantic_cache.py`, wire into `/ask` before retrieval
- Acceptance: repeating a similar question shows a measurable cache hit (log it)

### Phase 6 — Eval set
- Build 30-50 manually-verified Q&A pairs across PostgreSQL + MongoDB in `backend/eval/eval_set.jsonl`
- Include a deliberate subset of off-KB questions (topics not in the ingested docs)
  to measure `rule2_enforced` rate — how often the raw model would have violated
  Rule 2 without the code-level guardrail. This is a real data point for the
  Section 9 migration decision, not just an accuracy check.
- Build a script to run the eval set against `/ask` and report accuracy plus the
  `rule2_enforced` rate
- Acceptance: baseline accuracy and `rule2_enforced` rate measured and recorded
  before any further changes

### Phase 7 — `/recommend` endpoint
- Build `backend/decision_engine/rubric.py` implementing the required-inputs check
  + ranked recommendation logic (Section 7 recommend mode)
- Acceptance: given incomplete project info, asks only for missing fields; given
  complete info, returns ranked recommendation with tradeoffs

### Phase 8 — `/tutor/session` endpoint
- Build `backend/tutor/session_state.py` — tracks skill level, topics covered, current position in a curriculum sequence (define a simple curriculum skeleton for Postgres and Mongo)
- Acceptance: a multi-turn session correctly advances topics and adapts to stated skill level

### Phase 9 — Docker sandbox
- Build `backend/sandbox/docker_manager.py` — spin up a disposable Postgres or Mongo container, seed sample data, execute a query, tear down
- Wire into CLI as a `dbsage practice <db>` command
- Acceptance: full spin-up → query → teardown cycle works without leaking containers

### Phase 10 — Expand DB coverage
- Add remaining priority DBs to RAG knowledge base (MySQL, Redis, CosmosDB, etc.)
- Re-run eval set after each addition

### Phase 11 — Migration to Claude/GPT-4 (see Section 9)
- Only after eval results justify it

### Phase 12 — IDE plugin / web app
- Only after CLI + backend are stable and validated

---

## 11. Tutor Curriculum Skeleton (draft — refine before Phase 8)

Same sequence shape for any relational DB (start with PostgreSQL):
Installation & setup → CRUD basics → Data types → Indexes → Joins → Transactions
& ACID → Query planning/optimization → Replication → Scaling → Backup/recovery →
Production operations

Same shape for a document DB (start with MongoDB):
Installation & setup → CRUD basics → Document/schema design → Indexes →
Aggregation pipeline (the join-equivalent) → Transactions → Replica sets →
Sharding → Backup/recovery → Production operations

Progress must persist per learner (skill level, topics completed, current
position) — this is why `tutor/session_state.py` exists as its own module rather
than being folded into the prompt each time.

## 12. Future Roadmap — Explicitly Out of Scope for MVP

Two external reviews of this project proposed a large set of additional modes and
infrastructure (query review, schema review, migration planning, performance
analysis, security review, architecture review, cost estimation, a capability
registry, multi-agent orchestration, expanded conversation memory, and richer
evaluation metrics). Each idea has real merit as a **future direction** — none of
them are dismissed here. But building any of them now, before Phases 0-9 produce a
working, validated MVP with 2 databases, would mean the core idea never gets tested.

**Rule for this project:** nothing below gets built until the MVP (Section 2) is
complete and the eval set shows the 2-DB Q&A/recommend/tutor loop actually works
well. Revisit this list only after that milestone, and only add what real usage
data says is actually needed — not what sounds impressive in the abstract.

- **Dedicated analysis modes** (query review, schema review, migration planning,
  performance analysis, security review, architecture review, cost estimation) —
  each is a legitimate standalone feature, each is its own multi-phase build, not
  a bullet point. Prioritize by which one users actually ask for once the MVP ships.
- **Database capability registry** (YAML metadata per DB: supported features,
  versions, extensions) — genuinely useful once you're past ~4-5 DBs; premature
  at 2.
- **Multi-agent orchestration** (separate specialized agents per mode, routed by
  an orchestrator) — natural evolution of the existing mode split, but adds real
  complexity (routing, inter-agent state) that isn't justified until single-agent
  mode-switching shows a concrete limitation.
- **Expanded conversation memory** (persist preferred DB version, cloud provider,
  org constraints across sessions, not just within a tutor session) — reasonable,
  but needs a real persistence/privacy design, not a rushed addition.
- **Expanded evaluation metrics** (grounding rate, hallucination rate, citation
  accuracy, tool invocation accuracy, etc.) — valuable once the system is live
  and you have real usage to measure; the MVP's accuracy-against-eval-set check is
  sufficient to know if the core loop works at all.
- **Learning path generator / adaptive curriculum beyond the fixed skeleton**
  (Section 11) — the fixed skeleton is enough to validate tutor mode; personalize
  later if learners actually want to skip around.
- **"AI DBA" long-term vision** (monitoring, capacity planning, incident analysis,
  automated health checks) — a legitimate multi-year direction for this product,
  not a near-term feature. Keep it in mind when making architecture decisions
  (e.g. don't paint yourself into a corner), but don't build toward it yet.

---

## 13. Open Decisions to Confirm Before Building

- [ ] Exact list of DBs beyond the first 2 (Postgres + MongoDB) — priority order
- [ ] Doc ingestion method for Phase 2: automatic scraping vs. manually curated doc
      files vs. hardcoded Q&A pairs for the very first test (recommend: manually
      curated markdown files for the first 2 DBs to avoid scraping complexity early)
- [ ] Eval set authorship — who verifies the 30-50 Q&A pairs are actually correct
      (should be checked against official docs directly, not generated by the LLM
      itself)
- [ ] Sandbox tool decomposition (create DB / run query / explain query / show
      execution plan as separate callable tools rather than one Docker wrapper) —
      good direction, but deferred until the basic spin-up/query/teardown cycle
      (Phase 9) works at all. Revisit as a Phase 9 refinement, not before.
- [ ] Intent-routing layer (classifying free-text input to a mode before it hits
      an endpoint) — deliberately NOT in current scope. Mode is already selected
      explicitly by which endpoint the client calls (`/ask` vs `/recommend` vs
      `/tutor/session`), so a routing classifier would solve a problem this design
      doesn't have yet. Only becomes relevant if a future unified chat interface
      removes explicit mode selection from the user.

## 14. Reference Files
- `DESIGN.md` — original architecture write-up with full diagrams
- `architecture.png` — component diagram
- `flowchart.png` — end-to-end request flow diagram