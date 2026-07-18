"""
evaluation.py

Single Responsibility: expose evaluation as HTTP endpoints - running it,
uploading a custom test dataset, checking which dataset is active, and
resetting back to the default sample.

This stays thin on purpose - all real logic lives in evaluation/evaluator.py
(runs the eval) and evaluation/dataset_manager.py (owns which dataset file
is active). The routes just wire requests to those and shape the response.
"""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.api.schemas import EvalDatasetInfoResponse, EvalDatasetUploadResponse, EvalResponse
from app.config import TOP_K
from app.evaluation import dataset_manager
from app.evaluation.evaluator import run_evaluation
from app.utils.exceptions import InvalidEvalDatasetError
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/evaluate", response_model=EvalResponse)
async def evaluate() -> EvalResponse:
    """
    Run the currently active evaluation dataset through the retrieval
    pipeline and return Hit Rate, Recall@K, MRR and Latency.

    "Active" is your uploaded dataset if you've uploaded one via
    POST /api/evaluate/dataset, otherwise the sample dataset shipped
    with the repo.
    """
    try:
        summary = run_evaluation(top_k=TOP_K)
        return EvalResponse(**summary)

    except Exception as error:
        logger.error(f"Evaluation run failed: {error}")
        raise HTTPException(status_code=500, detail="Failed to run evaluation.")


@router.post("/evaluate/dataset", response_model=EvalDatasetUploadResponse)
async def upload_eval_dataset(file: UploadFile = File(...)) -> EvalDatasetUploadResponse:
    """
    Upload your own evaluation dataset (a .json file) to test retrieval
    quality against your own documents instead of the generic sample.

    Expected shape:
        { "queries": [ { "question": "...", "expected_keyword": "..." }, ... ] }
    """
    try:
        file_bytes = await file.read()
        num_queries = dataset_manager.save_uploaded_dataset(file_bytes)
        return EvalDatasetUploadResponse(num_queries=num_queries)

    except InvalidEvalDatasetError as error:
        logger.warning(f"Eval dataset upload rejected: {error.message}")
        raise HTTPException(status_code=400, detail=error.message)

    except Exception as error:
        logger.error(f"Unexpected error uploading eval dataset: {error}")
        raise HTTPException(status_code=500, detail="Something went wrong while saving the dataset.")


@router.get("/evaluate/dataset", response_model=EvalDatasetInfoResponse)
async def get_eval_dataset_info() -> EvalDatasetInfoResponse:
    """Tell the frontend which dataset is currently active and how big it is."""
    info = dataset_manager.get_dataset_info()
    return EvalDatasetInfoResponse(**info)


@router.delete("/evaluate/dataset", response_model=EvalDatasetInfoResponse)
async def reset_eval_dataset() -> EvalDatasetInfoResponse:
    """Discard the uploaded dataset and fall back to the shipped sample."""
    dataset_manager.reset_to_default()
    info = dataset_manager.get_dataset_info()
    return EvalDatasetInfoResponse(**info)
