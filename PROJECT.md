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

- [x] `/ask` endpoint returns a grounded, cited answer for at least 2 DB types (start
      with PostgreSQL + MongoDB), verified against a 30–50 question eval set with
      manually-confirmed correct answers — **Phases 2-3, 6**
- [x] `/recommend` endpoint asks for missing required inputs (data shape, access
      pattern, scale, consistency needs, stack constraints) before answering, and
      returns a ranked recommendation with explicit tradeoffs — **Phase 7**
- [x] `/tutor/session` endpoint tracks a learner's progress across at least one topic
      sequence for one DB, and adapts explanation depth based on stated skill level
      — **verified Phase 8: multi-turn session, skill-level adaptation, survives
      server restart (SQLite-persisted)**
- [x] CLI can call all three endpoints
- [x] Semantic retrieval cache is functioning (measurable cache hit rate on repeated/
      similar queries) — **Phase 5, 8.1% hit rate on eval set, 3/3 paraphrase hits**
- [ ] Local Docker sandbox can spin up a disposable Postgres or Mongo container,
      run a query, and tear it down
- [x] Eval set shows the model's answers are correct on ≥90% of the verified set
      — **92.6% (25/27) achieved, `baseline_v2.md`, see Section 7 for details**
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
│   │   └── retrieve.py           # Query Chroma, return relevant chunks.
│   │                              #   Phase 8: tutor mode retrieval must be
│   │                              #   message-aware (query on the learner's
│   │                              #   actual message), not topic-only — topic-only
│   │                              #   retrieval caused a confirmed fabrication
│   │                              #   (Category A, see Section 7)
│   ├── cache/
│   │   └── semantic_cache.py     # SQLite-backed semantic retrieval cache
│   ├── decision_engine/
│   │   ├── rubric.py             # Structured recommendation logic
│   │   └── repo_scanner.py       # Optional local/git repo analysis, pre-fills
│   │                              #   known_signals before the conversational
│   │                              #   fill-the-gaps flow (Section 7 recommend mode)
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

If KNOWN SIGNALS from a repo scan are provided below, you MUST explicitly address
any existing database/infrastructure they reveal in your reasoning — state clearly
whether you're recommending to keep it, replace it, or supplement it, and factor
migration cost into the Operational Complexity score. Do not silently recommend
past an existing dependency without addressing it.

KNOWN SIGNALS (from repo scan, if any):
{known_signals}

Once complete, score each realistic candidate database (typically 2-4 candidates,
not the entire catalog) across these dimensions, 1-10 each (numeric only — do not
use words like "High"/"Low" in score cells), weighted by relevance to the stated
requirements:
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
Known Infrastructure: (explicitly address any known_signals findings, or state "none detected")
Candidate Databases: (score table, dimension scores + weighted total)
Recommendation: (top pick with justification tied to the scores)
Tradeoffs: (1-2 alternatives, explicit tradeoffs vs. top pick)
What Would Change This: (e.g. "if write volume exceeds X, reconsider")

Do not treat the scores as false precision — they are a structuring tool to make
the reasoning explicit and comparable, not a scientific measurement. Say so if asked.
```

**Code-level enforcement required (same pattern as `enforce_rule2`):** LLMs are
unreliable at arithmetic — do not trust the model's stated weighted total. Parse
the individual dimension scores from the response and recompute the weighted total
in code before returning it to the user, overriding whatever the model stated.

**Outcome (Phase 7, confirmed at temperature 0 and 0.3):** the model is
incorrigible on this specific instruction — it persists in returning qualitative
words ("High"/"Medium"/"Limited") for the last 3 dimensions (developer
familiarity, query flexibility, transaction support) regardless of retry or
temperature. A retry-once-at-0.3 fallback does not fix it and is not worth
repeating further. The correct behavior, now implemented: when all cells are
numeric, recompute the total and label the column `(recomputed)`; when any cell
is non-numeric, do NOT attempt to force/guess a number — label the total column
`(unverified — model-stated)` and surface a CLI warning. A total the code hasn't
verified must never display as if it were clean data. This is the same principle
as Rule 2's guardrail (visible honesty over silent failure) applied to a case
where the underlying fix only partially succeeded.

**Known Infrastructure field — partial fix (Phase 7 re-test):** forcing the field
into the output did stop the model from silently ignoring scanned signals (it
correctly added a relevant candidate — e.g. a vector DB — it previously omitted),
but it still tends to just *list* the known infrastructure rather than deliver
the spec's required explicit keep/replace/supplement verdict on it. Signal-
blindness is fixed; verdict quality is the familiar 14B reasoning ceiling. Logged
as a tracked limitation, not chased further at this model size.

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
questions scored 0.59–0.89 in testing). **Update (Phase 6 baseline):** this cutoff
was too aggressive on at least one real question (`pg-crud-002`) — only 1 chunk
survived, the model wasn't given the context it needed, and fabricated invalid
syntax to fill the gap. Cutoff is being raised toward 0.65 (or a min-2-chunks
guarantee added) and re-measured against a fresh full eval run before Phase 7
proceeds. Treat `baseline_v1.md` as the pre-fix reference point, not the final word.

**Rule 2 compliance is phrasing-sensitive — now measured, not just suspected
(Phase 6 baseline, n=10 off-KB questions, temperature 0):** raw-model compliance
was 100% (5/5) on declarative phrasing ("what is X") and 40% (2/5) on imperative
phrasing ("how do I X") — the same underlying knowledge gap, same model, same
temperature, different verb form. API-level compliance stayed 100% because
`enforce_rule2()` caught every fabrication, but this confirms the guardrail is
doing real work, not just covering a rare edge case. The imperative-phrasing
subset of the eval set should be treated as a permanent Rule 2 regression test,
re-run after any prompt or model change.

**A second, distinct limitation class found in Phase 6: correct context, incorrect
generation.** Two entries (`mg-txn-002`, `pg-mvcc-001`) had fully relevant context
retrieved — confirmed by a paraphrase twin (`para-001`) answering correctly from
the identical cached chunks — yet the model still produced a wrong or
over-generalized claim (e.g. asserting MongoDB transactions can't span databases,
which is false; over-generalizing Postgres's default isolation-level snapshot
behavior). This is **not** a retrieval or prompt-structure bug — it's generation
variance in the 14B local model, and it's the class of error keyword-based
coverage scoring will not catch (`mg-txn-002` scored 100% key-fact coverage
despite the factual error). No cheap fix exists for this class; it is a direct,
measured data point for the Section 9 migration trigger ("eval set shows local
model accuracy plateauing"), not something to chase with more prompt engineering
at this model size. Track its rate across future eval runs rather than treating
any single occurrence as something to patch. **Same class, minor severity
(baseline v2):** `pg-crud-002`'s corrected answer separately stated `RETURNING`
was introduced in PostgreSQL "9.1" — actually 8.2, an ungrounded specific claim
with no basis in retrieved context. Same failure shape as the two material
errors above (confident, specific, unsupported) but lower stakes since it's
incidental trivia rather than core guidance. Logged, not chased.

**Baseline v2 is the canonical reference going forward** (`backend/eval/baseline_v2.md`).
Entry-level correctness: 92.6% (25/27), clearing the 90% DoD threshold. The
retrieval-cutoff fix (same-document min-2 supplement, Section on caching/retrieval
above) is confirmed to affect only its target entry — a clean, verified A/B against
`baseline_v1.md`, which is preserved as the pre-fix reference, not deleted.

### Two distinct failure categories — treat them differently (established across Phases 3-8)

By Phase 8, enough incidents have accumulated to draw a real distinction that
should guide triage on any future fabrication/error found in this system:

**Category A — incomplete retrieved context → confident fabrication. Fixable.**
Every confirmed instance of this category was resolved by an engineering fix, not
prompt tuning alone:
1. Rule 2 violations (Phase 3) — fixed by code-level `enforce_rule2()`
2. `pg-crud-002`'s fabricated MERGE syntax (Phase 6) — fixed by the same-document
   min-2 retrieval supplement
3. Tutor's false "PostgreSQL does not have MERGE" claim (Phase 8) — fixed by
   making tutor retrieval message-aware instead of topic-only, so a learner
   naming a specific feature actually pulls the relevant chunk into context

**When a new fabrication is found, check Category A first:** was the right
documentation chunk actually retrieved and in context? If not, the fix is a
retrieval/engineering problem with a real solution, as demonstrated three times
now — don't default to logging it as an unfixable model limitation before ruling
this out.

**Category B — complete, correct retrieved context → still generates a wrong
claim. Not fixable at this model size.** Confirmed instances: `mg-txn-002`
(false claim about MongoDB transaction scope), `pg-mvcc-001` (over-generalized
isolation-level behavior), `pg-crud-002`'s ungrounded "RETURNING since 9.1" trivia
— all had correct context present (proven via identical-context paraphrase twins
answering correctly), yet still erred. No retrieval or prompt fix available; this
is genuine generation-reliability variance in qwen2.5-coder:14b. Track occurrence
rate across future phases as ongoing evidence for the Section 9 migration
decision — do not spend engineering effort trying to eliminate Category B errors
at the current model size.

---

## 8. Caching Strategy

| Cache | Implementation | Purpose now (Ollama) | Purpose later (Claude/GPT-4) |
|---|---|---|---|
| Semantic retrieval cache | SQLite: `query_embedding, retrieved_chunk_ids, timestamp`. Cosine similarity threshold ~0.92 to count as a hit | Skips redundant vector search | Makes prompts byte-identical across similar queries, maximizing provider cache hits |
| LLM session/context cache | Ollama `keep_alive` set to `30m`; reuse conversation context within a tutor session | Avoids model reload + reprocessing overhead | N/A (superseded by provider prompt caching) |
| Provider prompt caching | Claude `cache_control` flag on static prompt prefix | N/A (no per-token cost locally) | Cuts input cost substantially and reduces latency on repeated system prompt + context |

**Rule to follow now, pays off later:** prompt structure is always
`[static system instructions] → [static mode instructions] → [retrieved context] → [dynamic user input]`.

**Finding (Phase 5):** the 0.92 semantic cache threshold is intentionally
conservative. `all-MiniLM-L6-v2` embeddings catch surface paraphrases well (e.g.
"explain postgres MVCC" vs "how does MVCC work in Postgres" → 0.93) but score
vocabulary-level paraphrases much lower (e.g. spelling out "multi-version
concurrency control" instead of "MVCC" → 0.44, a clean miss). Do not lower the
threshold to catch these — a miss only costs a redundant ~77ms vector search,
while a false-positive hit risks serving chunks for a different topic. If
vocabulary-level paraphrase matching becomes valuable later, address it with a
better embedding model, not a lower threshold.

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
- **Gate (added after first baseline run):** entry-level correctness — not just
  key-fact coverage — must clear the 90% DoD threshold (Section 2) via human
  review, not the automated score alone, since keyword coverage can mask real
  errors (see the known-limitations findings above). If the first run identifies
  a fixable cause (e.g. a retrieval-cutoff gap), apply the fix and re-run the full
  eval before proceeding to Phase 7 — don't carry a sub-90%, not-yet-understood
  number forward. Errors traced to model generation variance rather than a fixable
  bug are logged as a tracked limitation and do not block progress on their own.

### Phase 7 — `/recommend` endpoint + repo scanner
- Build `backend/decision_engine/rubric.py` implementing the required-inputs check
  + ranked recommendation logic (Section 7 recommend mode)
- Build `backend/decision_engine/repo_scanner.py`: given a local folder path,
  extract structured signals only — dependency manifests (`package.json`,
  `requirements.txt`, `go.mod`) for existing DB drivers/ORMs, ORM model files or
  `.sql`/migration files for entity/relationship shape, `docker-compose.yml` for
  existing DB infra. Return a `known_signals` dict (see example shape below);
  never send raw file contents or full file text to the LLM — extracted structured
  facts only.
- **Explicitly out of scope for this scanner:** read/write ratio, expected scale,
  consistency requirements, growth projections — none of these are visible in
  static code, so the conversational fill-the-gaps flow still asks for them
  regardless of what the scanner finds. The scanner narrows the question list; it
  never eliminates it.
- **Safety requirement:** skip `.env` files, anything matching common secret/
  credential filename patterns, and any file the manifest doesn't need to open.
- CLI shape: `dbsage recommend` (pure conversational), `dbsage recommend --repo <path>`
  (scan local folder, pre-fill `known_signals`, then continue conversationally for
  what's missing). Remote git URL scanning (`--git <url>`, shallow clone + same
  scanner) can wait for a later phase — local-only is sufficient for Phase 7.
- Example `known_signals` shape:
  ```python
  {
    "existing_db_deps": ["mongoose", "pg"],
    "orm_detected": "Prisma",
    "entity_count": 12,
    "relationship_hints": ["User -> Post (1:many)", "Post -> Tag (many:many)"],
    "existing_infra": ["docker-compose: postgres:15, redis:7"],
  }
  ```
- Acceptance: given incomplete project info (conversational only), asks only for
  missing fields; given complete info, returns ranked recommendation with
  tradeoffs. Given `--repo <path>` against a real local project, confirm scanned
  signals are correctly extracted and the model only asks for the genuinely
  unscanned fields (scale, consistency, growth) rather than re-asking about
  anything the scanner already found.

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