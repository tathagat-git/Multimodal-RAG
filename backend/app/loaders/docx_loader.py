"""
docx_loader.py

Single Responsibility: extract text from a Word (.docx) file.

Input:  path to a .docx file on disk
Output: list[Document] - a single Document holding the whole file's text.

Why a single Document here (unlike pdf_loader, which splits per page):
.docx files don't have a reliable concept of "pages" at the file-format
level (page breaks depend on rendering/fonts), so we treat the whole
document as one block of text and let the chunker split it later.
"""

import os

import docx
from langchain_core.documents import Document

from app.loaders.base_loader import LoadedDocuments
from app.utils.exceptions import EmptyDocumentError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def load(file_path: str) -> LoadedDocuments:
    """Read all paragraphs from a .docx file and join them into one text block."""
    filename = os.path.basename(file_path)
    doc = docx.Document(file_path)

    # Join non-empty paragraphs with newlines to roughly preserve structure.
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    text = "\n".join(paragraphs)

    if not text:
        raise EmptyDocumentError(f"No readable text found in '{filename}'")

    document = Document(
        page_content=text,
        metadata={
            "source": filename,
            "file_type": "docx",
        },
    )

    logger.info(f"Loaded DOCX '{filename}' ({len(text)} characters)")
    return [document]
