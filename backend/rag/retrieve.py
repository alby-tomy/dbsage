"""Query Chroma and return the top-k most relevant doc chunks (Phase 2)."""

import sys
from pathlib import Path

if __package__ in (None, ""):  # allow running as a plain script
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.rag.ingest import get_collection, get_embedder

DEFAULT_K = 4


def np_to_list(embedding) -> list:
    """Normalize a (1, dim) or (dim,) array-like into Chroma's [[floats]] shape."""
    as_list = embedding.tolist() if hasattr(embedding, "tolist") else list(embedding)
    return as_list if isinstance(as_list[0], list) else [as_list]


def get_chunks_by_ids(chunk_ids: list[str]) -> list[dict]:
    """Fetch chunks directly by ID (cache-hit path — no vector search).

    Preserves the order of `chunk_ids`; distance is None since no similarity
    was computed for this query.
    """
    if not chunk_ids:
        return []
    result = get_collection().get(ids=chunk_ids, include=["documents", "metadatas"])
    by_id = {
        id_: {"id": id_, "text": text, "distance": None, **meta}
        for id_, text, meta in zip(
            result["ids"], result["documents"], result["metadatas"]
        )
    }
    return [by_id[cid] for cid in chunk_ids if cid in by_id]


def retrieve(
    query: str,
    k: int = DEFAULT_K,
    db: str | None = None,
    embedding=None,
) -> list[dict]:
    """Return the top-k chunks most relevant to `query`.

    Optional `db` filters to one database's docs (e.g. "postgres", "mongo").
    Pass a precomputed query `embedding` to skip re-encoding (the /ask flow
    embeds once for the semantic cache and reuses it here on a miss).
    Each result: {id, text, db, version, topic, source, heading, distance} —
    distance is cosine distance (lower = more similar).
    """
    if embedding is None:
        embedding = get_embedder().encode([query])
    result = get_collection().query(
        query_embeddings=np_to_list(embedding),
        n_results=k,
        where={"db": db} if db else None,
        include=["documents", "metadatas", "distances"],
    )
    return [
        {"id": id_, "text": text, "distance": round(dist, 4), **meta}
        for id_, text, meta, dist in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        )
    ]


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "how does MVCC work in Postgres"
    for rank, chunk in enumerate(retrieve(query), start=1):
        print(
            f"{rank}. [{chunk['id']}] (distance {chunk['distance']}) "
            f"— {chunk['source']} :: {chunk['heading']}"
        )
