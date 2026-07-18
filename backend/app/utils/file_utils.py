"""
file_utils.py

Single Responsibility: validate and save uploaded files to disk.

Why this file exists:
The API layer (api/upload.py) should not know HOW a file is validated or
WHERE it is stored - it just calls these helper functions. This keeps
upload.py thin and makes it easy to change storage logic later (e.g. move
to S3) without touching the API route.
"""

import os
import uuid

from fastapi import UploadFile

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, UPLOAD_DIR
from app.utils.exceptions import FileTooLargeError, UnsupportedFileTypeError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def validate_file(file: UploadFile, file_size_bytes: int) -> None:
    """
    Check that the uploaded file has an allowed extension and is not too big.

    Inputs:
        file            - the FastAPI UploadFile object (used to read the filename)
        file_size_bytes - size of the uploaded file in bytes

    Output: None. Raises UnsupportedFileTypeError or FileTooLargeError if invalid.

    Why fail fast here: it's much cheaper to reject a bad file before we save
    it to disk and try to run OCR/parsing on it.
    """
    extension = get_file_extension(file.filename)

    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"'{extension}' files are not supported. "
            f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size_bytes > max_bytes:
        raise FileTooLargeError(
            f"File is too large ({file_size_bytes / (1024 * 1024):.2f} MB). "
            f"Max allowed size is {MAX_FILE_SIZE_MB} MB."
        )


def get_file_extension(filename: str) -> str:
    """Return the lowercase extension of a filename, e.g. 'report.PDF' -> '.pdf'."""
    return os.path.splitext(filename)[1].lower()


def save_upload_file(file: UploadFile, file_bytes: bytes) -> str:
    """
    Save raw file bytes to the uploads directory with a unique name.

    Inputs:
        file       - the FastAPI UploadFile object (used for original filename/extension)
        file_bytes - the raw bytes already read from the upload

    Output: full path to the saved file on disk.

    Why we add a UUID prefix: two users could upload files with the same name
    (e.g. "report.pdf"). The UUID prevents one file from silently overwriting
    another on disk.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    extension = get_file_extension(file.filename)
    unique_name = f"{uuid.uuid4().hex}{extension}"
    save_path = os.path.join(UPLOAD_DIR, unique_name)

    with open(save_path, "wb") as f:
        f.write(file_bytes)

    logger.info(f"Saved uploaded file '{file.filename}' as '{save_path}'")
    return save_path
