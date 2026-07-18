"""
retriever.py

Single Responsibility: fetch the top-K most relevant chunks for a query.

Why this file exists separately from vectorstore/faiss_store.py:
faiss_store.py knows HOW to search FAISS. This file knows WHAT the retrieval
policy is for this app (e.g. how many results to return, what to do when
the store is empty). Keeping them separate means we could later add
re-ranking or filtering logic here without touching FAISS-specific code.
"""

from langchain_core.documents import Document

from app.config import TOP_K
from app.utils.exceptions import VectorStoreNotReadyError
from app.utils.logger import get_logger
from app.vectorstore import faiss_store

logger = get_logger(__name__)


def retrieve(query: str, top_k: int | None = None) -> list[tuple[Document, float]]:
    """
    Retrieve the top-K chunks most relevant to a user's query.

    Input:  query  - the user's natural language question
            top_k  - how many chunks to retrieve (defaults to TOP_K in config.py)
    Output: list of (Document, score) tuples, best match first.

    Raises VectorStoreNotReadyError if no documents have been uploaded yet,
    so the API layer can return a clear "please upload a document first"
    message instead of a confusing empty answer.
    """
    if not faiss_store.is_ready():
        raise VectorStoreNotReadyError(
            "No documents have been uploaded yet. Please upload a file before asking a question."
        )

    k = top_k or TOP_K
    results = faiss_store.similarity_search(query, k=k)

    logger.info(f"Retrieved {len(results)} chunk(s) for query: '{query[:60]}...'")
    return results
