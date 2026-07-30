"""DBSage LLM client — the single LLM interface and provider swap point (NFR2).

Phase 1: wraps Ollama's local HTTP API (model: qwen2.5-coder:14b).
Migration (PROJECT.md Section 9) must touch only this file: swap the body of
``generate()`` for an Anthropic/OpenAI call and everything else stays untouched.

Prompt assembly follows the exact structure in PROJECT.md Section 7:
static system rules -> static mode instructions -> semi-dynamic retrieved
context -> fully-dynamic user input, keeping the static prefix byte-identical
per mode so provider prompt caching pays off after migration (Section 8).
"""

import json
import os
import sys
from collections.abc import Iterator
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

OLLAMA_URL = os.environ.get("DBSAGE_OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("DBSAGE_LLM_MODEL", "qwen2.5-coder:14b")
KEEP_ALIVE = "30m"  # Section 8: keep the model loaded between calls
TIMEOUT_SECONDS = 600  # CPU-only inference; first call also pays model-load time
TEMPERATURE = 0.0  # deterministic output: better rule adherence, reproducible evals

# Section 7: the RETRIEVED CONTEXT slot must read exactly this when no chunks
# were retrieved — never blank, never "(none)" — so Rule 2 can key off it.
NO_CONTEXT_MESSAGE = "No relevant documentation was retrieved for this query."

BASE_SYSTEM_PROMPT = """\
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
"""

MODE_INSTRUCTIONS = {
    "qa": """\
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
""",
    "recommend": """\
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
""",
    "tutor": """\
Session state: {learner_profile}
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
""",
}

PROMPT_TEMPLATE = """\
{base_system_prompt}
MODE: {mode}
{mode_specific_instructions}
RETRIEVED CONTEXT:
{retrieved_chunks}

USER INPUT:
{user_input}
"""


def build_prompt(
    user_input: str,
    retrieved_chunks: str = "",
    mode: str = "qa",
    learner_profile: str = "(no session state yet)",
    known_signals: str = "(none)",
) -> str:
    """Assemble the full Section 7 prompt around the dynamic user input."""
    if mode not in MODE_INSTRUCTIONS:
        raise ValueError(
            f"Unknown mode {mode!r} — expected one of: {', '.join(MODE_INSTRUCTIONS)}"
        )
    mode_instructions = MODE_INSTRUCTIONS[mode]
    if mode == "tutor":
        mode_instructions = mode_instructions.format(learner_profile=learner_profile)
    elif mode == "recommend":
        mode_instructions = mode_instructions.format(known_signals=known_signals)
    return PROMPT_TEMPLATE.format(
        base_system_prompt=BASE_SYSTEM_PROMPT,
        mode=mode,
        mode_specific_instructions=mode_instructions,
        retrieved_chunks=retrieved_chunks.strip() or NO_CONTEXT_MESSAGE,
        user_input=user_input,
    )


def generate(prompt: str, temperature: float | None = None) -> str:
    """Send a raw prompt to the LLM and return its text response.

    This is the single-function interface everything else calls. Migrating to
    Claude/GPT-4 means replacing only this function's body (Section 9).
    `temperature` overrides the deterministic default only where a caller
    explicitly needs variation (e.g. re-requesting a malformed score table).
    """
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {
            "temperature": TEMPERATURE if temperature is None else temperature
        },
    }
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate", json=payload, timeout=TIMEOUT_SECONDS
        )
    except requests.ConnectionError as exc:
        raise RuntimeError(
            f"Cannot reach Ollama at {OLLAMA_URL} — is the Ollama server running?"
        ) from exc
    response.raise_for_status()
    return response.json()["response"].strip()


def generate_stream(prompt: str, temperature: float | None = None) -> Iterator[str]:
    """Streaming counterpart to generate() (Phase 12): yields response text
    incrementally as Ollama produces it, instead of blocking for the full
    60-140s generation. Used by POST /ask/stream; generate() is untouched and
    still the interface every non-streaming caller (and the Section 9
    migration point) uses.

    Ollama's streaming response is newline-delimited JSON objects, each
    carrying one incremental `response` fragment until a final object with
    `"done": true`.
    """
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": True,
        "keep_alive": KEEP_ALIVE,
        "options": {
            "temperature": TEMPERATURE if temperature is None else temperature
        },
    }
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=TIMEOUT_SECONDS,
            stream=True,
        )
    except requests.ConnectionError as exc:
        raise RuntimeError(
            f"Cannot reach Ollama at {OLLAMA_URL} — is the Ollama server running?"
        ) from exc
    response.raise_for_status()
    for line in response.iter_lines():
        if not line:
            continue
        chunk = json.loads(line)
        if chunk.get("response"):
            yield chunk["response"]
        if chunk.get("done"):
            break


if __name__ == "__main__":
    test_prompt = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "In two sentences, when would you choose a composite index over two "
        "separate indexes in PostgreSQL?"
    )
    print(generate(test_prompt))
