"""Query-time retrieval over the knowledge base index built by ingest.py."""

from __future__ import annotations

from dataclasses import dataclass

from app.rag.ingest import _get_chroma_collection, _get_embedder


@dataclass
class RetrievedChunk:
    text: str
    source: str
    distance: float


def retrieve(query: str, k: int = 4) -> list[RetrievedChunk]:
    collection = _get_chroma_collection()
    if collection.count() == 0:
        return []

    embedder = _get_embedder()
    query_embedding = embedder.encode([query]).tolist()

    results = collection.query(query_embeddings=query_embedding, n_results=min(k, collection.count()))

    chunks: list[RetrievedChunk] = []
    for doc, meta, dist in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        chunks.append(RetrievedChunk(text=doc, source=meta.get("source", "unknown"), distance=dist))
    return chunks


def format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(No relevant knowledge base entries found.)"
    parts = []
    for c in chunks:
        parts.append(f"[Source: {c.source}]\n{c.text}")
    return "\n\n---\n\n".join(parts)
