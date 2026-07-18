"""
chat.py

Single Responsibility: receive a question, run the RAG pipeline, return the answer.

Why this file stays thin: the actual retrieve -> prompt -> LLM sequence
lives in llm/rag_pipeline.py. This route just validates the request and
converts pipeline output/errors into an HTTP response.
"""

from fastapi import APIRouter, HTTPException

from app.api.schemas import ChatRequest, ChatResponse
from app.llm.rag_pipeline import run_rag_query
from app.utils.exceptions import LLMGenerationError, VectorStoreNotReadyError
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Answer a question using the currently indexed documents (RAG).

    Pipeline: Retrieve top-K chunks -> Build grounded prompt -> Call LLM
    """
    try:
        result = run_rag_query(request.question, top_k=request.top_k)
        return ChatResponse(**result)

    except VectorStoreNotReadyError as error:
        # No documents uploaded yet - this is an expected state, not a bug.
        logger.warning(f"Chat rejected: {error.message}")
        raise HTTPException(status_code=400, detail=error.message)

    except LLMGenerationError as error:
        # Usually a bad/missing OPENROUTER_API_KEY or network issue.
        logger.error(f"Chat failed at LLM step: {error.message}")
        raise HTTPException(status_code=502, detail=error.message)

    except Exception as error:
        logger.error(f"Unexpected error during chat: {error}")
        raise HTTPException(status_code=500, detail="Something went wrong while generating the answer.")
