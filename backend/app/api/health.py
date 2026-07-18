"""
health.py

Single Responsibility: a simple endpoint to confirm the API is running.

Useful for Render's health checks after deployment, and for the frontend
to show a "backend unreachable" error early instead of failing confusingly
on the first chat request.
"""

from fastapi import APIRouter

from app.vectorstore import faiss_store

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Return a simple status payload, including whether documents are indexed."""
    return {
        "status": "ok",
        "vector_store_ready": faiss_store.is_ready(),
    }
