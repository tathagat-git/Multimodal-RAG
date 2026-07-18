"""
embedder.py

Single Responsibility: provide one shared embedding model instance.

Why this file exists:
Loading an embedding model from HuggingFace takes a few seconds and uses
memory. We do NOT want to reload it every time a request comes in. Instead,
this module loads it once (on first import) and every other module
(vectorstore, retriever) reuses the same `embedding_model` object.

These models are open-source and run locally on CPU, so no external API key
is needed just to turn text into vectors. EMBEDDING_MODEL in .env can be any
sentence-transformers model id - e.g. BAAI/bge-small-en-v1.5 (BGE) or
sentence-transformers/all-MiniLM-L6-v2 (MiniLM), which is smaller/faster and
very commonly used in RAG projects.
"""

from langchain_huggingface import HuggingFaceEmbeddings

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# BGE models specifically recommend prefixing QUERY text (not document text)
# with this instruction before embedding - it measurably improves search
# relevance for BGE, because it tells the model "this text is a search
# query". Other model families (e.g. MiniLM) were never trained with this
# convention, so we only apply it when a BGE model is configured - see
# _is_bge_model() below.
BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


def _is_bge_model() -> bool:
    """Whether the configured EMBEDDING_MODEL is a BGE model (case-insensitive check on the name)."""
    return "bge" in settings.EMBEDDING_MODEL.lower()


class InstructionAwareEmbeddings(HuggingFaceEmbeddings):
    """
    Thin wrapper around HuggingFaceEmbeddings that adds the BGE query
    instruction ONLY when a BGE model is configured, and ONLY when embedding
    a search query (not when embedding documents that get stored in FAISS).

    Why a wrapper instead of just always prefixing: applying BGE's
    instruction to a non-BGE model (like MiniLM) would hurt retrieval
    quality, since that model was never trained to expect it.
    """

    def embed_query(self, text: str) -> list[float]:
        if _is_bge_model():
            text = BGE_QUERY_INSTRUCTION + text
        return super().embed_query(text)


def _load_embedding_model() -> InstructionAwareEmbeddings:
    """Load the configured embedding model once at import time."""
    logger.info(f"Loading embedding model '{settings.EMBEDDING_MODEL}' (first load can take a moment)...")

    model = InstructionAwareEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        # normalize_embeddings=True makes cosine similarity search behave
        # correctly - recommended for both BGE and MiniLM style models.
        encode_kwargs={"normalize_embeddings": True},
    )

    logger.info("Embedding model loaded successfully")
    return model


# Shared instance - imported by vectorstore/faiss_store.py.
# This line runs once, the first time this module is imported anywhere.
embedding_model = _load_embedding_model()
