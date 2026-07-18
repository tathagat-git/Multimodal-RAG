"""
faiss_store.py

Single Responsibility: manage the FAISS vector index (create, save, load, search).

Why this file exists:
This is the ONLY module in the project that talks to FAISS directly. Every
other module (upload flow, retriever) goes through the functions here. That
keeps FAISS-specific details in one place - if we ever swapped FAISS for
another vector database, this would be the only file to change.

Persistence strategy:
We keep ONE global index on disk at VECTORSTORE_DIR. Every time a
new file is uploaded, we add its chunks to the in-memory index AND
immediately save it back to disk, so the index survives a server restart.
"""

import os

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from app.config import VECTORSTORE_DIR
from app.embeddings.embedder import embedding_model
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Holds the loaded FAISS index in memory. Starts as None until either
# a) an existing index is found on disk at startup, or
# b) the first document is uploaded.
_vector_store: FAISS | None = None


def _index_exists_on_disk() -> bool:
    """Check whether a previously saved FAISS index is present on disk."""
    index_file = os.path.join(VECTORSTORE_DIR, "index.faiss")
    return os.path.exists(index_file)


def load_existing_index() -> None:
    """
    Load a previously saved FAISS index from disk into memory, if one exists.

    Called once at application startup (see app/main.py) so uploaded
    documents from previous runs are searchable immediately, without
    needing to re-upload them.
    """
    global _vector_store

    if _index_exists_on_disk():
        logger.info(f"Loading existing FAISS index from '{VECTORSTORE_DIR}'")
        _vector_store = FAISS.load_local(
            VECTORSTORE_DIR,
            embedding_model,
            # We generated this index ourselves, so it's safe to allow
            # deserialization of the pickled docstore that FAISS.load_local needs.
            allow_dangerous_deserialization=True,
        )
        logger.info("FAISS index loaded successfully")
    else:
        logger.info("No existing FAISS index found on disk - starting empty")


def add_documents(chunks: list[Document]) -> int:
    """
    Add new chunks to the vector store and persist the index to disk.

    Input:  chunks - list of chunked Documents (from chunkers/text_chunker.py)
    Output: number of chunks added

    Why we build-or-add: FAISS.from_documents() creates a brand new index,
    while an existing FAISS object has an add_documents() method. We check
    which case we're in so the first upload and every later upload both work.
    """
    global _vector_store

    if not chunks:
        return 0

    if _vector_store is None:
        logger.info(f"Creating new FAISS index with {len(chunks)} chunk(s)")
        _vector_store = FAISS.from_documents(chunks, embedding_model)
    else:
        logger.info(f"Adding {len(chunks)} chunk(s) to existing FAISS index")
        _vector_store.add_documents(chunks)

    _save_index()
    return len(chunks)


def _save_index() -> None:
    """Persist the current in-memory index to disk so it survives restarts."""
    os.makedirs(VECTORSTORE_DIR, exist_ok=True)
    _vector_store.save_local(VECTORSTORE_DIR)
    logger.info(f"FAISS index saved to '{VECTORSTORE_DIR}'")


def similarity_search(query: str, k: int) -> list[tuple[Document, float]]:
    """
    Search the vector store for the top-k chunks most similar to a query.

    Input:  query - the user's natural language question
            k     - how many chunks to return
    Output: list of (Document, similarity_score) tuples, best match first.
            Returns an empty list if nothing has been indexed yet.
    """
    if _vector_store is None:
        return []

    # similarity_search_with_relevance_scores returns a score between 0-1
    # (higher = more similar), which is easier to reason about in the
    # frontend and in evaluation metrics than a raw distance value.
    return _vector_store.similarity_search_with_relevance_scores(query, k=k)


def is_ready() -> bool:
    """Whether the vector store has at least one document indexed."""
    return _vector_store is not None
