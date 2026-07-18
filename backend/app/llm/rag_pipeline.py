"""
rag_pipeline.py

Single Responsibility: orchestrate the retrieve -> build prompt -> generate
answer steps into one function.

Why this file exists:
Both api/chat.py and evaluation/evaluator.py need to run the same sequence:
retrieve chunks, build a grounded prompt, call the LLM. Instead of
duplicating that sequence in two places, they both call `run_rag_query()`
here. This is the "glue" module that ties the individual pipeline stages
together without containing any logic of its own.
"""

import time

from app.llm.llm_client import generate_answer
from app.llm.prompt_builder import build_prompt
from app.retrieval.retriever import retrieve
from app.utils.logger import get_logger

logger = get_logger(__name__)


def run_rag_query(query: str, top_k: int | None = None) -> dict:
    """
    Run the full RAG pipeline for a single question.

    Input:  query  - the user's question
            top_k  - optional override for how many chunks to retrieve
    Output: a dict with the answer, the sources used, and how long it took:
        {
            "answer": str,
            "sources": [{"content": str, "metadata": dict, "score": float}, ...],
            "latency_ms": float,
        }
    """
    start_time = time.perf_counter()

    retrieved_chunks = retrieve(query, top_k=top_k)
    prompt = build_prompt(query, retrieved_chunks)
    answer = generate_answer(prompt)

    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    sources = [
        {
            "content": doc.page_content,
            "metadata": doc.metadata,
            "score": round(float(score), 4),
        }
        for doc, score in retrieved_chunks
    ]

    logger.info(f"RAG query completed in {latency_ms}ms")

    return {
        "answer": answer,
        "sources": sources,
        "latency_ms": latency_ms,
    }
