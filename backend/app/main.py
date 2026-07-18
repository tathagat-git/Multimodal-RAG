"""
main.py

Single Responsibility: create the FastAPI app, wire up middleware and routers.

This file should stay short. It does NOT contain any business logic - it
just assembles pieces that live in api/, vectorstore/, etc. Run it with:

    uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, evaluation, health, upload
from app.config import settings
from app.utils.logger import get_logger
from app.vectorstore import faiss_store

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once when the server starts up (and once when it shuts down).

    On startup we load any FAISS index that was already saved to disk from
    a previous run, so previously uploaded documents are searchable right
    away without re-uploading them.
    """
    logger.info("Starting up Multimodal RAG backend...")
    faiss_store.load_existing_index()
    yield
    logger.info("Shutting down Multimodal RAG backend...")


app = FastAPI(
    title="Multimodal RAG API",
    description="A production-style RAG backend supporting PDF, DOCX, TXT and image files.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the React frontend (running on a different port/domain) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Every route file exposes an APIRouter - we just include them here under /api.
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(chat.router, prefix="/api", tags=["Chat"])
app.include_router(evaluation.router, prefix="/api", tags=["Evaluation"])


@app.get("/")
async def root() -> dict:
    """Root endpoint - just points people to the interactive API docs."""
    return {"message": "Multimodal RAG API is running. Visit /docs for the interactive API documentation."}
