"""Builds/refreshes the local vector index over Knowledge_base/*.md so the
chat agent can retrieve grounded reference material instead of relying on
the model's own (possibly stale, possibly wrong) memory of tax rules.

Uses sentence-transformers for embeddings (runs locally, no API key) and
Chroma as the vector store, persisted under
<KNOWLEDGE_BASE_DIR>/.chroma_index so it survives restarts.

Run manually after adding/editing knowledge base docs:
    python -m app.rag.ingest
"""

from __future__ import annotations

import glob
import os

from app.config import settings

COLLECTION_NAME = "ca_knowledge_base"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"  # small, fast, good enough for short reference docs
CHUNK_SIZE_CHARS = 1200
CHUNK_OVERLAP_CHARS = 150


def _chunk_text(text: str, size: int = CHUNK_SIZE_CHARS, overlap: int = CHUNK_OVERLAP_CHARS) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap if end - overlap > start else end
    return [c.strip() for c in chunks if c.strip()]


def _get_chroma_collection():
    try:
        import chromadb
    except ImportError as e:
        raise ImportError(
            "chromadb is not installed. Run `pip install -r requirements.txt`."
        ) from e

    persist_dir = os.path.join(settings.KNOWLEDGE_BASE_DIR, ".chroma_index")
    os.makedirs(persist_dir, exist_ok=True)
    client = chromadb.PersistentClient(path=persist_dir)
    return client.get_or_create_collection(COLLECTION_NAME)


def _get_embedder():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        raise ImportError(
            "sentence-transformers is not installed. Run `pip install -r requirements.txt`."
        ) from e
    return SentenceTransformer(EMBEDDING_MODEL_NAME)


def build_or_update_index() -> int:
    """Re-reads every .md/.txt file in KNOWLEDGE_BASE_DIR, chunks it, embeds
    each chunk, and (re)populates the Chroma collection. Returns the number
    of chunks indexed."""
    collection = _get_chroma_collection()
    embedder = _get_embedder()

    doc_paths = sorted(
        glob.glob(os.path.join(settings.KNOWLEDGE_BASE_DIR, "*.md"))
        + glob.glob(os.path.join(settings.KNOWLEDGE_BASE_DIR, "*.txt"))
    )
    if not doc_paths:
        return 0

    # Clear and rebuild — simplest correct behaviour for a knowledge base
    # this size; swap for incremental upserts if it grows large.
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    ids, documents, metadatas = [], [], []
    for path in doc_paths:
        source = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        for i, chunk in enumerate(_chunk_text(text)):
            ids.append(f"{source}::{i}")
            documents.append(chunk)
            metadatas.append({"source": source, "chunk_index": i})

    embeddings = embedder.encode(documents).tolist()
    collection.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)
    return len(ids)


if __name__ == "__main__":
    n = build_or_update_index()
    print(f"Indexed {n} chunks from {settings.KNOWLEDGE_BASE_DIR}")
