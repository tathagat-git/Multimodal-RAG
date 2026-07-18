"""
prompt_builder.py

Single Responsibility: build the final prompt sent to the LLM from retrieved chunks.

Why this file exists (this is the "Context Builder" from the architecture doc):
The retriever gives us raw chunks with scores and metadata. The LLM just
needs clean text with clear instructions. This module is the bridge between
those two - it formats retrieved chunks into a numbered context block and
wraps it with instructions that force the LLM to stay "grounded" (i.e. only
answer from the provided context, not from its own general knowledge).
"""

from langchain_core.documents import Document

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions using ONLY the "
    "context provided below. If the answer cannot be found in the context, "
    "say clearly that you don't have enough information - do not make up an answer. "
    "Keep answers concise and cite which source number(s) you used, like [Source 1]."
)


def build_prompt(query: str, retrieved_chunks: list[tuple[Document, float]]) -> str:
    """
    Build the final prompt string sent to the LLM.

    Input:  query            - the user's question
            retrieved_chunks - list of (Document, score) from the retriever

    Output: a single prompt string containing the system instructions,
            a numbered context section, and the user's question.

    Why numbered sources: it lets the LLM reference "[Source 2]" in its
    answer, and the frontend can then highlight which retrieved chunk
    that corresponds to in the Source Viewer.
    """
    context_blocks = []
    for i, (doc, _score) in enumerate(retrieved_chunks, start=1):
        source_name = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        location = f"{source_name}" + (f", page {page}" if page else "")
        context_blocks.append(f"[Source {i} - {location}]\n{doc.page_content}")

    context_text = "\n\n".join(context_blocks)

    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Context:\n{context_text}\n\n"
        f"Question: {query}\n\n"
        f"Answer:"
    )
    return prompt
