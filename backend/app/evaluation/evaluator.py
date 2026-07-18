"""
evaluator.py

Single Responsibility: run the evaluation dataset through retrieval and
compute Hit Rate, Recall@K, MRR and Latency.

Why "expected_keyword" instead of exact document IDs:
This is a portfolio/demo project - we don't know in advance which files a
user will upload. So instead of hardcoding "chunk_id 42 is the correct
answer", each eval question defines a keyword that SHOULD show up in a
relevant chunk. A retrieved chunk counts as "relevant" if that keyword
appears in its text or its source filename. This is a simple but honest way
to measure retrieval quality without needing a fixed, pre-indexed corpus.
"""

import json
import time

from app.evaluation.dataset_manager import get_active_dataset_path
from app.evaluation.metrics import average, hit_rate, mean_reciprocal_rank, recall_at_k
from app.retrieval.retriever import retrieve
from app.utils.exceptions import VectorStoreNotReadyError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _load_eval_queries() -> list[dict]:
    """
    Read the currently active eval dataset and return its list of question items.

    "Active" means: the user's uploaded dataset if one exists, otherwise the
    sample eval_dataset.json shipped with the repo. See dataset_manager.py.
    """
    dataset_path = get_active_dataset_path()
    with open(dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["queries"]


def _is_chunk_relevant(chunk_text: str, source_name: str, expected_keyword: str) -> bool:
    """A chunk counts as relevant if the expected keyword appears in its text or filename."""
    keyword = expected_keyword.lower()
    return keyword in chunk_text.lower() or keyword in source_name.lower()


def run_evaluation(top_k: int = 4) -> dict:
    """
    Run every question in the eval dataset through retrieval and score it.

    Input:  top_k - how many chunks to retrieve per question during evaluation
    Output: a dict with aggregated metrics and a per-question breakdown:
        {
            "hit_rate": float,
            "recall_at_k": float,
            "mrr": float,
            "avg_latency_ms": float,
            "results": [ {question, hit, recall, reciprocal_rank, latency_ms}, ... ]
        }
    """
    eval_queries = _load_eval_queries()

    per_query_hit_rates = []
    per_query_recalls = []
    per_query_mrrs = []
    per_query_latencies = []
    detailed_results = []

    for item in eval_queries:
        question = item["question"]
        expected_keyword = item["expected_keyword"]

        start = time.perf_counter()
        try:
            retrieved_chunks = retrieve(question, top_k=top_k)
        except VectorStoreNotReadyError:
            # No documents uploaded yet - every question is a miss, but we
            # still report a full (empty) result instead of crashing the endpoint.
            retrieved_chunks = []
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        relevant_flags = [
            _is_chunk_relevant(doc.page_content, doc.metadata.get("source", ""), expected_keyword)
            for doc, _score in retrieved_chunks
        ]

        # For this simple demo setup we assume exactly one relevant chunk
        # "exists" per question (the one matching the keyword), which keeps
        # Recall@K easy to interpret: did we find it, or not.
        total_relevant_for_query = 1

        q_hit = hit_rate(relevant_flags)
        q_recall = recall_at_k(relevant_flags, total_relevant_for_query)
        q_mrr = mean_reciprocal_rank(relevant_flags)

        per_query_hit_rates.append(q_hit)
        per_query_recalls.append(q_recall)
        per_query_mrrs.append(q_mrr)
        per_query_latencies.append(latency_ms)

        detailed_results.append(
            {
                "question": question,
                "hit": q_hit,
                "recall": q_recall,
                "reciprocal_rank": q_mrr,
                "latency_ms": latency_ms,
                "retrieved_sources": [doc.metadata.get("source") for doc, _ in retrieved_chunks],
            }
        )

    summary = {
        "hit_rate": average(per_query_hit_rates),
        "recall_at_k": average(per_query_recalls),
        "mrr": average(per_query_mrrs),
        "avg_latency_ms": average(per_query_latencies),
        "num_queries": len(eval_queries),
        "results": detailed_results,
    }

    logger.info(
        f"Evaluation complete - Hit Rate: {summary['hit_rate']}, "
        f"Recall@K: {summary['recall_at_k']}, MRR: {summary['mrr']}, "
        f"Avg Latency: {summary['avg_latency_ms']}ms"
    )

    return summary
