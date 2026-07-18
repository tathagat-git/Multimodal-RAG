"""
metrics.py

Single Responsibility: pure metric calculation functions for RAG evaluation.

Why these functions take simple lists/booleans instead of Document objects:
Keeping these functions "pure" (no dependency on FAISS, LangChain, etc.)
makes them trivial to unit test and reuse. evaluator.py is responsible for
turning real retrieval results into the simple inputs these functions expect.

All three metrics answer a version of the same question: "did we retrieve
something relevant, and how good was the ranking?"
"""


def hit_rate(relevant_flags: list[bool]) -> float:
    """
    Hit Rate = 1 if ANY retrieved chunk was relevant, else 0, for one query.

    Input:  relevant_flags - list of booleans, one per retrieved chunk,
                              True if that chunk was relevant to the query.
    Output: 1.0 if at least one True is present, otherwise 0.0.
    """
    return 1.0 if any(relevant_flags) else 0.0


def recall_at_k(relevant_flags: list[bool], total_relevant: int) -> float:
    """
    Recall@K = (relevant chunks retrieved) / (total relevant chunks that exist).

    Input:  relevant_flags - list of booleans for the top-K retrieved chunks
            total_relevant - how many relevant chunks exist in total for this query
    Output: a value between 0 and 1. Returns 0.0 if total_relevant is 0
            (avoids a division by zero for a badly configured eval item).
    """
    if total_relevant == 0:
        return 0.0
    retrieved_relevant_count = sum(1 for flag in relevant_flags if flag)
    return retrieved_relevant_count / total_relevant


def mean_reciprocal_rank(relevant_flags: list[bool]) -> float:
    """
    MRR (for one query) = 1 / (rank of the first relevant chunk).

    Input:  relevant_flags - list of booleans, ordered best-match-first
    Output: 1/rank of the first True (e.g. first relevant chunk at position 2
            gives 0.5). Returns 0.0 if no relevant chunk was retrieved at all.
    """
    for rank, is_relevant in enumerate(relevant_flags, start=1):
        if is_relevant:
            return 1.0 / rank
    return 0.0


def average(values: list[float]) -> float:
    """Simple average helper, used to aggregate per-query metrics across the eval set."""
    if not values:
        return 0.0
    return round(sum(values) / len(values), 4)
