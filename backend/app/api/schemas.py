"""
schemas.py

Single Responsibility: define the request/response shapes for every API endpoint.

Why this file exists:
Keeping all pydantic models in one place makes it easy to see the entire
public "contract" of the API at a glance, and keeps the route files
(upload.py, chat.py, evaluation.py) focused only on request handling logic.
"""

from pydantic import BaseModel, Field


# ---------- Upload ----------

class UploadResponse(BaseModel):
    filename: str
    file_type: str
    num_chunks: int
    status: str = "success"


# ---------- Chat ----------

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="The user's question")
    top_k: int | None = Field(default=None, description="Optional override for number of chunks retrieved")


class SourceItem(BaseModel):
    content: str
    metadata: dict
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]
    latency_ms: float


# ---------- Evaluation ----------

class EvalResultItem(BaseModel):
    question: str
    hit: float
    recall: float
    reciprocal_rank: float
    latency_ms: float
    retrieved_sources: list[str | None]


class EvalResponse(BaseModel):
    hit_rate: float
    recall_at_k: float
    mrr: float
    avg_latency_ms: float
    num_queries: int
    results: list[EvalResultItem]


class EvalDatasetUploadResponse(BaseModel):
    num_queries: int
    status: str = "success"


class EvalDatasetInfoResponse(BaseModel):
    is_custom: bool
    num_queries: int


# ---------- Generic error ----------

class ErrorResponse(BaseModel):
    detail: str
