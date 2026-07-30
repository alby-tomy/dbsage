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
- [x] Local Docker sandbox can spin up a disposable Postgres or Mongo container,
      run a query, and tear it down — **Phase 9: leak-free on happy path, on
      error, and on hard-interrupt (label-sweep recovery on next session start)**
- [x] Eval set shows the model's answers are correct on ≥90% of the verified set
      — **93.7% human-adjusted (87.3% raw) achieved as of `baseline_v6.md` (now
      5 DBs: Postgres/Mongo/MySQL/Redis/CosmosDB), see Section 7 for details**
      (adjust threshold as needed, but this must be measured, not assumed)

**MVP status: complete (Phases 0-9).** Every item above is checked against
measured evidence, not assumption. Remaining work (Section 10, Phase 10 onward)
is knowledge-base expansion and the ongoing Section 9 migration decision, not
MVP-blocking.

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
│   │                              #   knowledge_base/mysql/8.4/ (Phase 10)
│   │                              #   knowledge_base/redis/8.0/ (Phase 10)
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
   for a best-effort answer without documentation backing. If the retrieved context
   spans more than one database (the user's question did not name a specific one),
   address each database's behavior separately and explicitly under its own
   heading — do not silently answer for only one database while ignoring retrieved
   context for the others, and never blend two databases' syntax together.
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
any single occurrence as something to patch.

**Pre-identified Category A risk (Phase 9, not yet triggered):** sandbox
(`dbsage practice`) explanations currently run ungrounded by structural default —
the composed question is dominated by literal query text and result rows, which
pushes cosine distance past the 0.58 cutoff, so relevant KB chunks (e.g. `crud.md`)
don't reach the explanation even when directly applicable. The honest-fallback
behavior (Low confidence, unverified) has correctly masked this so far — no wrong
explanation has occurred — but if one does, it is near-certain Category A, not
Category B. Fix (not yet applied, no bug to justify it yet): retrieval-query
composition for the practice flow needs to separate "what is this query/result
about, topically" from the raw literal text, the same class of fix as the tutor's
message-aware retrieval change in Phase 8. **Same class, minor severity
(baseline v2):** `pg-crud-002`'s corrected answer separately stated `RETURNING`
was introduced in PostgreSQL "9.1" — actually 8.2, an ungrounded specific claim
with no basis in retrieved context. Same failure shape as the two material
errors above (confident, specific, unsupported) but lower stakes since it's
incidental trivia rather than core guidance. Logged, not chased.

**Baseline v4 remains the canonical reference** (`backend/eval/baseline_v4.md`,
superseding v3; v1-v3 preserved as historical A/B references, not deleted).
Entry-level correctness: 96.1% human-adjusted (92.2% raw) — both corrected from
the automated report's inflated 98.0%/94.1% after human review caught a scoring
false-positive (see Eval Methodology Lessons below). Both corrected numbers are
at or above v3, and the regression check on all 45 pre-existing entries is clean.

**v5 (CosmosDB) is NOT promoted to canonical — first hard mid-phase gate in this
project.** v5 regressed even on its 51 pre-existing entries with zero content
changes to them (90.2% raw / 94.1% human-adjusted, down from v4's 92.2%/96.1%),
which is structurally different from every prior addition — MySQL and Redis both
held or improved on pre-existing entries. Three new structural findings (below)
must be fixed and confirmed via a `baseline_v6.md` re-run before a 6th DB is
added or v5/v6 is considered for canonical status. This is the same discipline
as the Phase 6→7 gate, applied mid-phase for the first time.

### Two distinct failure categories — treat them differently (established across Phases 3-10)

By Phase 10, enough incidents have accumulated to draw a real distinction that
should guide triage on any future fabrication/error found in this system:

**Category A — incomplete retrieved context → confident fabrication. Fixable.**
Every confirmed instance of this category was resolved (or has a clear fix path)
via engineering, not prompt tuning alone:
1. Rule 2 violations (Phase 3) — fixed by code-level `enforce_rule2()`
2. `pg-crud-002`'s fabricated MERGE syntax (Phase 6) — fixed by the same-document
   min-2 retrieval supplement
3. Tutor's false "PostgreSQL does not have MERGE" claim (Phase 8) — fixed by
   making tutor retrieval message-aware instead of topic-only, so a learner
   naming a specific feature actually pulls the relevant chunk into context
4. `my-innodb-001`'s false "InnoDB does not support full-text indexes natively"
   claim (Phase 10) — the FULLTEXT-bearing chunk didn't make the top-4 for that
   question's phrasing, so the model filled the gap from incorrect training
   memory (backwards from the KB's own content). Reproduced byte-identical
   across v3, v4, AND v5 (confirmed via the mandatory-four-entry manual re-read
   in v5) — **three straight runs of stable reproduction promotes this from
   "flagged, tracked" to "confirmed bug requiring an actual fix,"** not
   indefinite deferral. Required before a 6th DB addition (v6 gate).

**When a new fabrication is found, check Category A first:** was the right
documentation chunk actually retrieved and in context? If not, the fix is a
retrieval/engineering problem with a real solution, as demonstrated four times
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
at the current model size. **Update (v4): `mg-txn-002` was not observed in the
v4 run.** Logged as "not observed," not "fixed" — nothing was deliberately
changed that would explain its absence, so recurrence should still be expected
and actively checked for in future runs, not assumed resolved.

### Eval methodology lessons (Phase 10, Redis / v4)

**Prompt/rule changes invalidate byte-identical regression checking, even at
temperature 0.** Any permanent change to `client.py`'s prompt content (e.g. the
Rule 1 multi-DB clause added between v3 and v4) changes the literal input to the
model, which regenerates every answer's exact text — including for questions
completely unrelated to the change. This is expected LLM behavior, not
instability, but it means byte-identical diffing is only a valid regression check
when the *only* thing that changed is KB content. **Standing rule: when a phase
modifies both the prompt/rules AND the knowledge base, fall back to
coverage-stability plus expanded manual re-reads — do not rely on byte-identical
diffing that run.**

**Automated keyword scoring has two symmetric failure modes, both now
confirmed.** It can under-count a correct answer (right content, different
wording — the "correct-but-reworded" false negative). It can also, as newly
confirmed in v4, over-count a wrong one: `my-innodb-001`'s fabrication was still
present verbatim but stopped being flagged only because an unrelated regenerated
sentence happened to contain a keyword the checker was matching on — a
coincidental false positive masking a real, unfixed error. **Standing process
rule: every previously-identified error entry (currently `my-innodb-001`,
`mg-txn-002`, `pg-mvcc-001`, `pg-crud-002`'s trivia) must be manually re-read
every future eval run regardless of what the automated scorer reports for it.**
"No longer flagged" has been proven to not reliably mean "fixed."

**Tooling gotcha (minor, contained):** offline cache-threshold validation using
batch-encoded embeddings is not guaranteed equivalent to the live single-query
encoding path for `all-MiniLM-L6-v2` — a paraphrase pair validated offline at
0.9920 similarity scored 0.9154 live, missing the 0.92 cache threshold. Not a
cache defect; a validation-script bug. Offline validation should single-encode
to match production behavior.

### Phase 10, Redis addition — findings

**Version chosen: Redis 8.0**, not the newer 8.8.0, for the same reason as MySQL
8.4 over 9.7 — 8.0 (notable as the release that added the AGPLv3 licensing
option, a well-documented milestone) is within verifiable knowledge; 8.8-specific
behavior would be guesswork. This version-conservatism pattern is now established
for every DB addition, not just MySQL's.

**Cross-contamination — the one plausible overlap point (Redis TTL vs MongoDB
TTL indexes) tested clean in both directions**, empirically confirmed rather than
assumed: a bare no-DB "what happens when a key expires" query surfaced zero
MongoDB chunks even at k=6 — genuinely low overlap, unlike the MySQL/Postgres
upsert case that needed `detect_db_filter()`. `redis-syn-001` is now a permanent
eval entry stress-testing this exact pair, the same role `my-syn-001`/`002` play
for MySQL/Postgres.

**A different multi-DB risk surfaced from Redis's own content, not from
retrieval ranking:** `persistence.md` deliberately contrasts Redis's in-memory-
first model against PG/MySQL/Mongo's disk-first model *within a Redis-tagged
document* — meaning a chunk retrieved for a pure Redis question can itself
mention other DBs by name. This is architecturally different from the MySQL
upsert case (a ranking/retrieval accident) — here the multi-DB content is
intentional and correct, so the risk is purely about attribution discipline
(Rule 10) staying correct when explaining the contrast, not about `detect_db_filter()`
misfiring. Confirmed clean in this round; worth a specific check on any future
DB addition whose documentation similarly contrasts itself against existing KB
content by design.

**Regression discipline held:** all 45 pre-existing entries showed zero coverage
regressions (though see Eval Methodology Lessons — byte-identical diffing wasn't
valid this round due to the concurrent Rule 1 change, so this was confirmed via
coverage-stability and manual re-reads instead).



### Phase 10, MySQL addition — findings

**Version chosen: MySQL 8.4 LTS**, not the newer 9.7 release, because source
content can be verified against the official 8.4 manual while 9.7-specific
changes post-date available knowledge — labeling 8.4-era facts as 9.7 would
violate the KB's own version-attribution discipline (Rule 3). Same reasoning
should apply to every future DB addition: verifiable-and-slightly-behind beats
current-but-unverifiable.

**Cross-DB contamination fix — `detect_db_filter()` in `main.py`:** MySQL's own
docs deliberately contrast PostgreSQL syntax (to help people migrating between
them), which made MySQL's upsert-comparison content semantically close enough to
outrank the correct PG chunk for a pure-Postgres question (0.4873 distance —
closer than some legitimate matches). Fix: when a question names exactly one
known database, retrieval filters to that database only; naming two databases
(comparison questions) or none leaves retrieval unfiltered. This is a permanent
piece of the retrieval pipeline now, not a one-off patch — expect it to matter
again for any future DB whose docs explicitly contrast against an existing one.

**Multi-DB blending, caught and fixed the same phase it was introduced:** with
3 DBs in the KB, an unfiltered ambiguous query (no DB named) can retrieve chunks
spanning multiple databases. Initial behavior silently answered for one database
only, discarding retrieved context for the others — a Rule 10 violation, distinct
from Category A/B above (correct chunks were retrieved; the failure was in
attribution discipline, not retrieval or grounding). Fixed via the Rule 1
multi-DB clause above (verified: `my-syn-001`, `my-syn-002` — AUTO_INCREMENT vs
IDENTITY/SERIAL and upsert syntax comparisons — now produce clearly separated,
correctly-attributed per-database sections with no syntax inference across DBs).
**Re-check this specifically for every future DB addition that has any
syntax/vocabulary overlap with an existing one** — it only surfaces once a
second or third similar DB exists to blend with, so it won't show up in a
single-DB or low-overlap addition's testing.

**Regression discipline held:** all 27 original Postgres/Mongo eval entries
carried into v3 byte-identical (0 source-list changes, 0 coverage regressions) —
confirms adding a third, syntactically-close DB did not degrade the first two.
Entry-level correctness on the original subset stayed exactly 92.6%, matching v2.

### Phase 10, CosmosDB addition — findings (v5, first mid-phase gate)

**Version/surface decision:** CosmosDB has no customer-facing server version to
pin. Documented the API surface (Azure Cosmos DB for NoSQL, the native API) as
the meaningful axis instead — the right generalization of the version-
conservatism principle for a DB that doesn't version the way the others do.

**This addition regressed pre-existing entries for the first time in the
project.** MySQL and Redis both held or improved on prior entries; CosmosDB's
addition dropped the pre-existing-51-only subset from 92.2%/96.1% (v4) to
90.2%/94.1% (v5, CosmosDB's own new entries excluded from that count). Three
distinct structural causes, not model unreliability:

**1. Rule 2 enforcement gap — a deeper version of the Phase 3 problem, not a new
category.** `enforce_rule2()` only ever checked *whether* context was retrieved,
never *whether the retrieved context matches the database asked about*. With
only 2-4 DBs, an off-KB question mostly retrieved nothing, correctly triggering
Low/unverified. At 5 DBs, an off-KB question (DynamoDB, Cassandra) can now
retrieve real content from the *wrong* database — passing the "was anything
retrieved" check while completely failing actual grounding. Confirmed: 3 off-KB
leaks in v5 (CosmosDB RU content into a DynamoDB question, CosmosDB partitioning
into two Cassandra questions); 2 of 3 self-disclosed the mismatch, 1 answered
entirely about the wrong database at High confidence with no disclosure.
**Fix required:** extend the enforcement check to compare retrieved-chunk `db`
metadata against the database named in the question (reuse `detect_db_filter()`'s
name-detection), forcing Low/unverified on any mismatch regardless of whether
`context_used` is technically true.

**2. Comparison-query retrieval does not scale with KB size — the most
structurally important finding of Phase 10.** `redis-syn-001` (stable, unchanged
content, passing since v2) dropped from 100% to 67% coverage in v5 purely
because CosmosDB's new TTL content became semantically dense enough to crowd
MongoDB's chunks out of the unfiltered top-4 for that 2-DB comparison query.
`detect_db_filter()` only filters single-DB-named questions to that DB; 2-DB
comparison questions are deliberately left unfiltered so both sides can surface
— which implicitly assumed the KB would stay small enough for both to naturally
rank in a global top-4. That assumption is now proven false, and will degrade
further with every future DB added. **Fix required:** for queries naming exactly
2 known databases, retrieve top-k separately per named DB and combine, instead
of one global top-k across the whole KB. This is a permanent retrieval-pipeline
requirement going forward, not a one-off patch — the same status as
`detect_db_filter()` itself.

**3. `cosmos-ru-002` — a new fabrication requiring the standing Category A check
before classification.** A 100%-keyword-scored, previously-unflagged entry
illustrates Cosmos throughput modes with an invented `CREATE CONTAINER ... WITH (...)`
SQL DDL statement — Cosmos DB has no data-plane DDL for container creation at
all. Must confirm whether `request-units.md`'s real throughput-mode content was
actually retrieved and in context before this is classified Category A
(fixable, same as `pg-crud-002`) or Category B (new confirmed instance).

**`my-innodb-001` reproduced a third straight run (v3, v4, v5) via the mandatory
four-entry re-read — promoted from "flagged, tracked" to "confirmed bug requiring
an actual fix,"** required before this gate clears (see updated Category A entry
above).

**Gate status: v5 is not canonical.** All of the above must be fixed and
confirmed via `baseline_v6.md` before a 6th database is added. This is the
project's first mid-phase gate (previously gates only occurred between phases,
e.g. Phase 6→7) — warranted here because the regression traces to structural
retrieval-pipeline limits that would compound with every subsequent DB addition
if left unaddressed, not to this addition's content quality.

**Gate cleared — v6 is canonical** (`backend/eval/baseline_v6.md`, superseding
v4; v5 preserved as the diagnostic run that exposed the three structural issues,
not deleted). All four required fixes confirmed working live and across the full
71-entry run:

1. **Rule 2 mismatch enforcement** (`needs_rule2_enforcement()` + a broadened
   `detect_named_db`, covering DBs the persona claims expertise in but hasn't
   ingested — DynamoDB, Cassandra, Neo4j, Oracle, SQL Server, Pinecone, Weaviate,
   Milvus, pgvector) — all 3 v5 leaks now correctly land at Low confidence.
2. **Balanced two-DB retrieval** (`select_chunks_multi_db()` +
   `retrieve_and_select()`) — when exactly 2 known DBs are named, each gets its
   own filtered retrieval and equal context-budget share instead of one global
   unfiltered ranking. `redis-syn-001`: 67% → 100%. Single-DB queries and
   cache-hit paths confirmed unaffected.
3. `cosmos-ru-002` — Category A checked first (chunk ranks #1 at distance 0.24,
   fully in context), confirmed **Category B**, same tier as `mg-txn-002`/
   `pg-mvcc-001`/`pg-crud-002`.
4. `my-innodb-001` — **resolved.** Root cause was a new failure mechanism, not a
   repeat of the cutoff/message-awareness pattern: the two top-ranked chunks
   were near-empty `(intro)` stubs (title/source metadata only) that scored well
   on lexical match while providing no substantive content, displacing the
   actually-useful chunk and causing a training-memory fallback. **New standing
   lesson: any chunk that's just a title/metadata stub is a latent trap for this
   exact bug, wherever it exists in the KB — worth an occasional audit for
   near-empty chunks across all DBs, the same "check the mechanism, not just the
   outcome" discipline the `detect_db_filter()` gap already taught.** Fixed by
   adding substantive content to both affected intro sections.

**A secondary finding, surfaced by fix 2, not caused by it:** re-routing
`cosmos-ttl-001` through the new balanced path revealed v5's "100%" score on
that entry was itself ungrounded on the MongoDB side (zero Mongo chunks,
accurate-but-unverified recalled facts happened to be correct) — another
instance of the automated scorer's blind spots, this time hidden inside a
passing score rather than a regression. **Open refinement, not yet implemented:**
a rigid 50/50 split can cost depth on a DB with richer content than its
comparison partner; minimum-1-per-DB instead of equal-split is the proposed next
iteration — logged as a decision point for a future pass, not urgent.

**Numbers:** 93.7% human-adjusted / 87.3% raw overall (71 entries, up from v5's
92.1%/84.1%). Pre-existing 51-entry subset: 98.0%/94.1% — **higher than v4's own
baseline on those same 51 entries (96.1%/92.2%)**, meaning the four fixes
net-improved quality rather than merely stopping the v5 regression.

**Operational note (unrelated to the fixes, logged in case it recurs):** the v6
run took 9.5 hours vs. the normal ~140 minutes — two entries individually stalled
at 5.6 hours and 88 minutes for reasons not investigated, possibly a local
Ollama serving hiccup. Not diagnosed further since it didn't affect correctness,
but worth a closer look if it happens again on a future run.

**Clear to add a 6th database whenever ready** — no open gate conditions remain.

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

### Phase 12 design direction — web dashboard (planning now, build later)

**Inspiration source:** a reference screenshot of an unrelated eval-testing
dashboard (dark theme, sidebar nav, stat cards, trend charts, pass/fail donut).
DBSage's web app should share that *genre* — dark analytics dashboard — and
that general layout grammar (sidebar + stat card row + trend chart + breakdown
charts), but must NOT copy that product's exact branding, color palette, card
wording, or metric set. This is a distinct application built around what DBSage
actually tracks, not a reskin.

**Superseded during Phase 12 build (explicit user instruction, not a drift):**
the "don't copy the palette" line above was the plan going in; once the
sidebar + Dashboard overview existed, the user pointed at the actual reference
screenshot again and asked directly to match its visual theme (palette, card/
icon treatment, gradient trend fill, pass/fail donut), keeping only the
DBSage naming and DBSage's own real metrics — not the reference app's card
wording or metric set, and not fabricating the two lower charts (activity-
over-time, evaluation-type distribution) that would need usage-tracking data
DBSage doesn't collect. Recorded here so this isn't read as scope drift: the
palette-matching restriction above was deliberately relaxed by the person who
set it, on this specific point, at this specific point in the build.

**Why a dashboard is genuinely the right shape for DBSage, not just aesthetic
borrowing:** by the time Phase 12 starts, the project will have 5+ eval
baselines, a running Category A/B incident log, per-DB chunk counts, cache
stats, and active tutor/sandbox sessions — all of which currently only exist as
markdown files someone has to open and read. A dashboard turns accumulated
project history into something glanceable, which is a real capability gap right
now, not a nice-to-have.

**Sidebar navigation (DBSage-specific, not the reference app's structure):**
- Dashboard (overview, see below)
- Ask (Q&A interface — chat-style, shows sources/confidence per Section 7's
  qa-mode structure)
- Recommend (the rubric-based flow — form or conversational, shows the score
  table with the `(recomputed)`/`(unverified — model-stated)` labeling from
  Section 7)
- Tutor Sessions (list of active/past learner sessions, current topic/skill
  level per session, matches `session_state.py`)
- Sandbox (launch/monitor practice sessions, matches `docker_manager.py`)
- Knowledge Base (per-DB chunk counts, versions covered, last ingestion date)
- Eval Reports (baseline history — see trend chart below)
- Settings (LLM provider toggle — Ollama vs Claude/GPT-4 per Section 9's
  feature-flag rollout, model selection, cache threshold tuning)

**Dashboard overview — stat cards (DBSage's own metrics; card/icon visual
treatment matches the reference per the later "Superseded" note, wording and
underlying data do not):**
- DBs Covered (count + list, e.g. "5 — Postgres, MySQL, MongoDB, Redis, CosmosDB")
- Latest Eval Correctness (human-adjusted %, with raw % as secondary, pulled
  from the current canonical baseline file)
- Category A / Category B Open Incidents (two separate counts — this is
  DBSage-specific and has no equivalent in a generic eval dashboard, since it's
  the project's own established fixable-vs-not-fixable distinction from Section 7)
- Cache Hit Rate (current, from the semantic cache)
- Active Tutor Sessions / Active Sandbox Sessions

**Trend chart — eval correctness over baseline versions (v1→v2→v3→v4→v5...),**
not "weeks" like the reference — DBSage's real cadence is per-KB-addition, not
calendar time, so the x-axis should be baseline version, annotated with what
changed at each point (e.g. "v3: +MySQL", "v4: +Redis"). This is more
informative than a generic weekly trend line, since each point corresponds to
a real, documented event in Section 7's findings.

**Category A/B distribution chart** — replaces the reference app's generic
"evaluation type distribution" with something DBSage-specific: incidents by
category and by DB, since that's the project's actual recurring theme
(Section 7) and worth surfacing visually, not just as prose in `baseline_vN.md`.
*(Superseded — not what got built. See "Phase 12 frontend re-theme — findings"
below: the second lower-chart slot went to a real `/ask`-activity chart
instead, once `cache_events`' existing timestamps made that option available;
this Category A/B-by-DB chart is still a reasonable future addition but
wasn't built in this pass.)*

**Tech stack note:** when this phase actually starts, consult the
`frontend-design` skill for styling/design-token guidance before writing any
UI code — don't default to generic component styling. React is the natural
choice given the rest of the stack's Python/TypeScript-adjacent tooling, but
this decision should be revisited at Phase 12 start, not locked in now.

### Phase 12 architecture — three required layers (locked in before build starts)

**1. Streaming is not optional — it's the central architectural requirement.**
Local generation takes 60-140s per response (measured across 6 eval baselines).
A non-streaming chat UI at this latency is effectively unusable. Required:
- Backend: pipe Ollama's native `stream: true` support through FastAPI via
  Server-Sent Events (SSE) — one-directional server→client token stream, no
  WebSocket complexity needed for this use case.
- Sequencing: retrieved sources must render before the first answer token
  arrives (retrieval is milliseconds; generation is minutes) — this alone turns
  a silent multi-minute wait into a wait where something has visibly already
  happened.
- A live elapsed-time indicator during generation, using DBSage's own measured
  60-135s range as a realistic estimate — not a generic spinner with no
  information content.

**2. Trust visualization is the actual product differentiator, not a styling
afterthought.** DBSage's core value proposition is honest uncertainty
(confidence levels, the `[unverified]` flag, Category A/B tracking, the
`(recomputed)`/`(unverified — model-stated)` score-table distinction) — these
must be first-class, high-visual-weight UI elements, not text buried in a
paragraph:
- Confidence badge (High/Medium/Low), color-coded, always visible
- The unverified/no-context flag needs the same visual prominence it has in the
  CLI (bold, high-contrast) — this is the single most important trust signal
  in the app
- Source chips (expandable: DB/version/heading), not a citation text wall
- Recommend mode's score table: visually distinct styling for `(recomputed)`
  vs `(unverified — model-stated)` columns — the whole point of that
  distinction (Section 7) is preventing trust in unverified math, so the UI
  must not flatten it back into looking like clean data
- Category A/B badges on the Eval Reports page (e.g. distinct icon/color per
  category) so six-plus phases of findings are scannable

**3. Backend API surface — new endpoints, kept minimal and purpose-built:**
- `POST /ask/stream` — SSE variant of `/ask`
- `GET /dashboard/summary` — **one aggregated endpoint**, assembled server-side;
  the dashboard must not make 6+ separate calls for DB count, latest eval,
  cache rate, etc. Cache this endpoint's response short-TTL (~60s) since it's
  read far more often than the underlying data changes.
- `GET /eval/history` — baseline version list with annotated deltas (e.g. "v3:
  +MySQL", "v5: CosmosDB regression, gated", "v6: gate cleared") pulled from
  the findings already documented in Section 7
- `GET /knowledge-base/stats` — per-DB chunk counts, versions, last ingestion
- `GET /tutor/sessions`, `GET /sandbox/sessions` — list views
- Pagination on `/eval/history` and session lists — cheap to build in now,
  expensive to retrofit once these lists grow past a screenful

### Phase 12 backend — findings (endpoints built and live-verified)

**Streaming + Rule 2 enforcement contract (the most important finding of this
sub-phase):** `enforce_rule2()` requires the complete answer text, which
structurally cannot be evaluated mid-stream — tokens are already delivered
before "the complete answer" exists to check. Resolved by streaming raw tokens
live for responsiveness, while the closing SSE `done` event always carries the
authoritative, potentially-corrected answer. **Binding client contract: display
streamed tokens live, but replace the displayed answer with `done.answer` if
`done.rule2_enforced` is true.** Verified end-to-end on a live wrong-DB-content
leak case (same class as the v5 CosmosDB findings) — the raw stream showed the
model's own incorrect `Confidence: High`, and `done.answer` correctly overrode
it to `Confidence: Low`. Any future streaming endpoint (tutor, recommend) must
follow this same pattern if it carries a code-level enforcement guardrail.

**Live-verified timing (`/ask/stream`):** sources rendered at 7.48s, first
answer token at 81.74s — empirically confirms the "sources before generation"
sequencing requirement above actually holds, not just in design. 400 tokens
delivered over 113s with distinct per-token timestamps, confirming genuine
incremental SSE delivery rather than a buffered response dressed up as
streaming.

**Sandbox session listing — resolved a real spec/architecture conflict:** the
dashboard design assumed sandbox sessions are listable like tutor sessions, but
Phase 9's `docker_manager.py` deliberately persists nothing (NFR4 isolation).
Rather than add persistence that would undermine that already-settled design,
"Active Sandbox Sessions" reads live `docker ps` state instead — accurate,
respects NFR4, and degrades cleanly to `docker_available: false` when Docker
Desktop isn't running (confirmed during testing).

**Supporting infrastructure built (not explicitly spec'd, required to make the
above real rather than hardcoded):** `backend/eval/incidents.json` (structured
Category A/B log matching Section 7 exactly — 6 fixed, 4 open-tracked) and live
cache-hit-rate tracking added to `semantic_cache.py` (the existing table only
ever recorded misses — no data source for a "current hit rate" existed until
now). `backend/knowledge_base_meta.json` added similarly for last-ingestion
timestamps, since Chroma has no collection-level timestamp of its own.

### Phase 12 frontend — sidebar shell + Dashboard overview + Ask page (built and browser-verified)

**Stack:** React + Vite + TypeScript, `frontend/` at the repo root, per the
"React is the natural choice" note above — locked in at this phase's start as
planned. No component library; hand-built design tokens (dark-only, per
Section 10's "dark analytics dashboard" genre — a deliberate single-theme
commitment, not an oversight) continuing the cobalt-accent identity from
`api_curl_reference_interactive.html`. `frontend-design` was referenced in
this spec but doesn't exist as an available skill in this environment — user
chose to proceed on design judgment rather than substitute a different skill,
confirmed via `AskUserQuestion` rather than assumed.

**A real routing/proxy bug, found and fixed before any page worked:** Vite's
dev-server proxy was initially configured to forward bare path prefixes
(`/ask`, `/recommend`, …) straight to the backend. Every one of those is also
a React Router client-side page name — the browser's plain GET navigation to
the SPA route `/ask` matched the proxy rule and got sent to the backend's
POST-only `/ask`, which correctly 405'd, taking the whole page down before it
ever rendered. Fixed by proxying only `/api/*` (rewritten to strip the
prefix) and calling the backend as `/api/ask/stream`, `/api/dashboard/summary`,
etc. from the frontend — API and page-route namespaces no longer collide, so
this can't recur as more pages are added that share a name with a backend
route (`Recommend`, `Tutor Sessions`, …).

**`dataviz` skill used for the eval-correctness trend chart** (available in
this environment, unlike `frontend-design`) — a genuine two-series line chart
(Adjusted % / Raw %, one shared y-axis; two measures of the same unit is not
a dual-axis violation), not a generic chart-library default. Categorical pair
(slot 1 blue `#3987e5` / slot 2 orange `#d95926`, the skill's fixed reference
order) validated with `scripts/validate_palette.js` against this app's actual
dark chart surface (`#121a1f`), not eyeballed — all checks passed. Marker
rings carry a second, genuinely informative encoding (canonical=good/
gated=critical/historical=neutral, from the status palette, never reused from
the series colors) and the hover tooltip surfaces each baseline's real
annotation text from `baseline_index.json` — confirmed live via a screenshot
of the v5 point mid-hover, showing the actual "regressed even the 51
pre-existing entries… first mid-phase gate, NOT promoted to canonical" text.
A dashed reference line at the 90% DoD gate (Section 2) is a DBSage-specific
addition beyond the skill's generic guidance, since that threshold is real,
load-bearing information for this exact dataset.

**`POST /ask/stream` binding contract verified with actual before/after text
capture, not just a final-state assertion.** Drove the page with Playwright
against a question already known (from backend-checkpoint testing) to trigger
the Rule 2 DB-mismatch guardrail. Captured the answer body's text via polling
*while the submit button was still disabled* (i.e. before the `done` event
lands) and again after: the raw streamed text ended `Confidence: High |
Basis: directly covered in retrieved docs` (the model's own uncorrected
claim, visibly on screen during generation); the final displayed text
correctly ended `Confidence: Low / Basis: no documentation retrieved,
unverified`. The UI's two distinct trust signals fired correctly and
distinctly for their actual conditions — the standalone high-contrast
unverified-flag chip (for `context_used: false`, nothing retrieved at all)
did **not** render in this case, since chunks *were* retrieved, just from the
wrong database; the separate amber "Confidence corrected" banner (for
`rule2_enforced: true`) did render, correctly describing what actually
happened rather than conflating the two failure modes.

**Sources-before-first-token, reconfirmed through the browser, not just the
backend.** Sources rendered at t+0.24s (this run hit an exact-match cache
entry from earlier backend testing, sim 1.00 — retrieval was reduced to a
cache lookup, essentially free); the answer body was still empty at t+15.4s;
generation finished at t+188.7s. The live elapsed-time indicator was
confirmed actually live, not static, by reading its displayed value at both
checkpoints (0.2s, then 15.2s) — a real tick, not a fixed "generating…"
string. Screenshotted and read the image at each stage, per the project's own
"look at it, don't just assert on it" verification standard.

**Not yet built:** the six remaining sidebar pages (Recommend, Tutor
Sessions, Sandbox, Knowledge Base, Eval Reports, Settings) are `ComingSoon`
placeholders so the sidebar has no dead links; `GET /tutor/sessions` and
`GET /sandbox/sessions` (listed in the backend API surface above) are still
unbuilt, deferred to whichever future pass builds those two pages.

### Phase 12 frontend re-theme — findings (explicit user override, see "Superseded" note above)

**Palette:** `tokens.css` moved from the original charcoal/cobalt ground to a
navy/indigo one matching the reference screenshot's genre — `--bg #0a0e1a`,
`--surface #111827`, accent `--accent #3987e5` (deliberately reused, not
re-picked: this is the same dataviz-validated categorical slot-1 blue already
driving the trend chart's "Adjusted %" series, so the brand accent and the
chart's headline series are one color, not two near-duplicates). A second
brand hue, `--accent-2 #d55181` (categorical slot 5, magenta), was picked over
an initially-tried indigo/violet second hue specifically because violet sat
too close to the blue accent — `validate_palette.js` failed both CVD
separation (ΔE 9.8 normal-vision, below the 15 floor) and the categorical
check even using the *documented* palette's own blue+violet slots (1 and 7)
at this app's surface, confirming the failure was about adjacency, not a bad
hand-picked hex. Slot 1 + slot 5 passed every check cleanly (ΔE 26.5
normal-vision) and is what shipped. Status colors (`good`/`warn`/`critical`)
were re-stepped to sit correctly on the new surface and re-validated for
contrast; they're intentionally *not* run through the categorical CVD check
since they're a status pairing (pass/fail), not series identity — the
skill's own scope note says as much.

**Pass/fail chart — a real disagreement between the reference screenshot and
the loaded `dataviz` skill, surfaced to the user rather than picked silently.**
The reference app's "Pass vs fail" chart is a 2-slice donut. `dataviz`'s
`references/anti-patterns.md` names that exact shape as an anti-pattern ("A
one-bar bar chart, or a 2-slice pie" → "A stat tile / meter — the number is
the chart"), since two slices don't need a color-encoded legend to compare.
Asked the user directly rather than deciding either way unilaterally; they
picked the skill's recommended form. Shipped as `PassRateMeter.tsx` — a
progress ring (real pass % as the arc, dim track behind it, percentage as the
hero number in the center) with real passed/failed counts derived from the
current canonical baseline (`passed = round(adjusted_pct/100 * on_kb_entries)`,
`failed = on_kb_entries - passed`) as direct labels below, not a legend.

**Second lower chart — built with real data instead of the DB/category
breakdown originally sketched above, because a better real-data option
existed.** The "Superseded" note above already committed to not fabricating
an evaluation-type distribution (DBSage doesn't tag baseline entries by
question type). Rather than build the "Category A/B by DB" chart floated
earlier in this doc, checked whether *any* genuinely real time-series data
existed for the reference's other lower chart (activity-over-time) — it did:
`cache_events` (added earlier this phase for the Cache Hit Rate stat) has
been logging a timestamped row on every real `/ask` and `/ask/stream` call
all along, just never aggregated or exposed. Added `daily_activity()` to
`semantic_cache.py` (groups by UTC day, zero-fills gaps so "no calls" and
"no data" aren't visually ambiguous) and a new `GET /dashboard/activity`
endpoint, then built `ActivityChart.tsx` — a real bar chart of daily `/ask`
volume, verified against live traffic (4 real calls landed on 2026-07-30 from
this session's own Ask-page testing, 0 on every prior day in the 14-day
window — the chart showed exactly that, not a smoothed or invented curve).
The evaluation-type-distribution slot itself stays an explicit, honestly-
worded placeholder card (dashed border, states plainly what's missing and
why) rather than being dropped silently or filled with invented numbers.

**Also added:** an icon set (`icons.tsx`, six hand-rolled inline SVGs — no
new dependency) and an icon tile per stat card; a gradient area fill under
the trend chart's "Adjusted %" line only (not both series, so the fill
doesn't compete with a second overlapping area); a small two-letter logo
mark in the sidebar brand block (accent→accent-2 gradient tile) alongside
the "DBSage" wordmark. Re-verified the full dashboard and the Ask page via
Playwright screenshots after the retheme — no console/page errors, and the
Ask page's existing components (which reference tokens by variable, not
hardcoded hex) picked up the new palette with no per-component changes needed.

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