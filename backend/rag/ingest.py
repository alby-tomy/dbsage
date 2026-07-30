"""Load curated markdown docs, chunk, embed, and store in Chroma (Phase 2).

Knowledge base layout is version-aware (PROJECT.md Section 5):
knowledge_base/<db>/<version>/<topic>.md, plus knowledge_base/patterns/ for
cross-cutting concepts. Chunking is heading-aware: one chunk per `##` section,
split further by paragraphs if a section exceeds MAX_CHUNK_CHARS. Each chunk is
prefixed with the document title so it stays self-identifying after retrieval.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

BACKEND_DIR = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE_DIR = BACKEND_DIR / "knowledge_base"
CHROMA_DIR = str(BACKEND_DIR / "chroma_db")
COLLECTION_NAME = "dbsage_docs"
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
MAX_CHUNK_CHARS = 1800
# Phase 12: Chroma itself has no collection-level "last updated" timestamp,
# and GET /knowledge-base/stats needs one — written here, read there.
INGEST_META_PATH = BACKEND_DIR / "knowledge_base_meta.json"

_embedder = None


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBED_MODEL_NAME)
    return _embedder


def get_collection(reset: bool = False):
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass  # collection didn't exist yet
    return client.get_or_create_collection(
        COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )


def _split_long(text: str, max_chars: int) -> list[str]:
    """Split an oversized section on paragraph boundaries."""
    parts, current = [], ""
    for para in text.split("\n\n"):
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) > max_chars and current:
            parts.append(current)
            current = para
        else:
            current = candidate
    if current.strip():
        parts.append(current)
    return parts


def chunk_markdown(text: str, max_chars: int = MAX_CHUNK_CHARS) -> list[dict]:
    """Split markdown into per-`##`-section chunks: [{heading, text}, ...]."""
    lines = text.splitlines()
    title = next(
        (ln.lstrip("# ").strip() for ln in lines if ln.startswith("# ")), ""
    )

    sections: list[tuple[str, list[str]]] = []  # (heading, lines)
    heading, body = "(intro)", []
    for line in lines:
        if line.startswith("## "):
            sections.append((heading, body))
            heading, body = line[3:].strip(), []
        elif not line.startswith("# "):  # title already prefixes every chunk
            body.append(line)
    sections.append((heading, body))

    chunks = []
    for heading, body in sections:
        section_text = "\n".join(body).strip()
        if not section_text:
            continue
        for piece in _split_long(section_text, max_chars):
            chunks.append(
                {"heading": heading, "text": f"{title}\n## {heading}\n\n{piece}"}
            )
    return chunks


def load_documents() -> list[dict]:
    """Walk the knowledge base; return [{db, version, topic, source, chunks}]."""
    docs = []
    for path in sorted(KNOWLEDGE_BASE_DIR.rglob("*.md")):
        rel = path.relative_to(KNOWLEDGE_BASE_DIR)
        parts = rel.parts  # (db, version, file.md) or (patterns, file.md)
        db = parts[0]
        version = parts[1] if len(parts) >= 3 else ""
        docs.append(
            {
                "db": db,
                "version": version,
                "topic": path.stem,
                "source": rel.as_posix(),
                "chunks": chunk_markdown(path.read_text(encoding="utf-8")),
            }
        )
    return docs


def ingest(reset: bool = True) -> dict[str, int]:
    """Embed all knowledge base docs into Chroma; return chunk counts per DB."""
    collection = get_collection(reset=reset)
    embedder = get_embedder()

    ids, texts, metadatas = [], [], []
    for doc in load_documents():
        for i, chunk in enumerate(doc["chunks"]):
            ids.append(f"{doc['db']}/{doc['version']}/{doc['topic']}#{i:03d}")
            texts.append(chunk["text"])
            metadatas.append(
                {
                    "db": doc["db"],
                    "version": doc["version"],
                    "topic": doc["topic"],
                    "source": doc["source"],
                    "heading": chunk["heading"],
                }
            )

    if not ids:
        raise RuntimeError(f"No markdown docs found under {KNOWLEDGE_BASE_DIR}")

    embeddings = embedder.encode(texts, show_progress_bar=False).tolist()
    collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)

    counts: dict[str, int] = {}
    versions: dict[str, set[str]] = {}
    topics: dict[str, set[str]] = {}
    for meta in metadatas:
        counts[meta["db"]] = counts.get(meta["db"], 0) + 1
        versions.setdefault(meta["db"], set()).add(meta["version"])
        topics.setdefault(meta["db"], set()).add(meta["topic"])

    INGEST_META_PATH.write_text(
        json.dumps(
            {
                "last_ingested_at": datetime.now(timezone.utc).isoformat(),
                "total_chunks": sum(counts.values()),
                "per_db": {
                    db: {
                        "chunks": counts[db],
                        "versions": sorted(versions[db]),
                        "topics": sorted(topics[db]),
                    }
                    for db in counts
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return counts


if __name__ == "__main__":
    counts = ingest(reset=True)
    total = sum(counts.values())
    print(f"Ingested {total} chunks into '{COLLECTION_NAME}' at {CHROMA_DIR}")
    for db, n in sorted(counts.items()):
        print(f"  {db}: {n} chunks")
