"""
dataset_manager.py

Single Responsibility: manage WHICH evaluation dataset is currently active,
and validate/save a user-uploaded one.

Why this file exists:
The project ships with a small sample eval_dataset.json so /api/evaluate
works out of the box. But a sample dataset with generic questions like
"What is this document about?" isn't very useful once you've uploaded your
OWN documents. This module lets the user upload their own test questions
(a JSON file) through the API, and evaluator.py automatically uses that
one instead - falling back to the shipped sample if no custom dataset has
been uploaded yet.

Expected JSON shape (same as the shipped eval_dataset.json):
{
  "queries": [
    { "question": "What is the refund policy?", "expected_keyword": "refund" },
    ...
  ]
}
"""

import json
import os

from app.utils.exceptions import InvalidEvalDatasetError
from app.utils.logger import get_logger

logger = get_logger(__name__)

_EVAL_DIR = os.path.dirname(__file__)

# The dataset that ships with the repo - always present, used as a fallback.
DEFAULT_DATASET_PATH = os.path.join(_EVAL_DIR, "eval_dataset.json")

# Where an uploaded dataset gets saved. Kept as a SEPARATE file (not an
# overwrite of eval_dataset.json) so the shipped sample is never lost -
# the user can always reset back to it.
CUSTOM_DATASET_PATH = os.path.join(_EVAL_DIR, "eval_dataset_custom.json")


def validate_dataset(data: dict) -> list[dict]:
    """
    Check that an uploaded eval dataset has the shape evaluator.py expects.

    Input:  data - parsed JSON (already loaded with json.loads)
    Output: the list of query items, if valid.

    Raises InvalidEvalDatasetError with a clear message if the structure is
    wrong, so the API can return a helpful 400 instead of crashing later
    mid-evaluation.
    """
    if not isinstance(data, dict) or "queries" not in data:
        raise InvalidEvalDatasetError('JSON must be an object with a "queries" list, e.g. {"queries": [...]}')

    queries = data["queries"]
    if not isinstance(queries, list) or len(queries) == 0:
        raise InvalidEvalDatasetError('"queries" must be a non-empty list.')

    for i, item in enumerate(queries):
        if not isinstance(item, dict):
            raise InvalidEvalDatasetError(f"Item {i} must be an object.")
        if "question" not in item or not str(item["question"]).strip():
            raise InvalidEvalDatasetError(f"Item {i} is missing a non-empty 'question' field.")
        if "expected_keyword" not in item or not str(item["expected_keyword"]).strip():
            raise InvalidEvalDatasetError(f"Item {i} is missing a non-empty 'expected_keyword' field.")

    return queries


def save_uploaded_dataset(file_bytes: bytes) -> int:
    """
    Parse, validate, and save an uploaded eval dataset JSON.

    Input:  file_bytes - raw bytes of the uploaded .json file
    Output: number of queries saved

    Raises InvalidEvalDatasetError if the file isn't valid JSON or doesn't
    match the expected shape.
    """
    try:
        data = json.loads(file_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InvalidEvalDatasetError(f"File is not valid JSON: {error}")

    queries = validate_dataset(data)

    with open(CUSTOM_DATASET_PATH, "w", encoding="utf-8") as f:
        json.dump({"queries": queries}, f, indent=2)

    logger.info(f"Saved custom eval dataset with {len(queries)} question(s)")
    return len(queries)


def reset_to_default() -> None:
    """Delete the custom dataset so evaluation falls back to the shipped sample."""
    if os.path.exists(CUSTOM_DATASET_PATH):
        os.remove(CUSTOM_DATASET_PATH)
        logger.info("Reset evaluation dataset back to the default sample")


def get_active_dataset_path() -> str:
    """Return the custom dataset path if one was uploaded, otherwise the default sample."""
    if os.path.exists(CUSTOM_DATASET_PATH):
        return CUSTOM_DATASET_PATH
    return DEFAULT_DATASET_PATH


def get_dataset_info() -> dict:
    """
    Small status summary for the frontend: which dataset is active and how
    many questions it has, so the UI can show "Using your uploaded dataset
    (12 questions)" vs "Using the default sample dataset (3 questions)".
    """
    is_custom = os.path.exists(CUSTOM_DATASET_PATH)
    path = get_active_dataset_path()

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return {
        "is_custom": is_custom,
        "num_queries": len(data["queries"]),
    }
