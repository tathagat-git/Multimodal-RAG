"""
txt_loader.py

Single Responsibility: read a plain text (.txt) file.

Input:  path to a .txt file on disk
Output: list[Document] - a single Document holding the file's text.

This is the simplest loader in the project - there's no parsing involved,
just reading the file with the right encoding.
"""

import os

from langchain_core.documents import Document

from app.loaders.base_loader import LoadedDocuments
from app.utils.exceptions import EmptyDocumentError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def load(file_path: str) -> LoadedDocuments:
    """Read a .txt file as UTF-8 text (falls back gracefully on bad bytes)."""
    filename = os.path.basename(file_path)

    # errors="ignore" prevents a crash if the file has a stray non-UTF-8 byte,
    # which is common with text files exported from older tools.
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read().strip()

    if not text:
        raise EmptyDocumentError(f"No readable text found in '{filename}'")

    document = Document(
        page_content=text,
        metadata={
            "source": filename,
            "file_type": "txt",
        },
    )

    logger.info(f"Loaded TXT '{filename}' ({len(text)} characters)")
    return [document]
