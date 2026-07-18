"""
pdf_loader.py

Single Responsibility: extract text from a PDF file, one Document per page.

Input:  path to a .pdf file on disk
Output: list[Document], one Document per page with metadata (source, file_type, page)
"""

import os

from langchain_core.documents import Document
from pypdf import PdfReader

from app.loaders.base_loader import LoadedDocuments
from app.utils.logger import get_logger

logger = get_logger(__name__)


def load(file_path: str) -> LoadedDocuments:
    """
    Read a PDF and turn every page into a separate Document.

    We keep one Document per page (instead of joining the whole PDF into one
    giant string) because it lets us store the page number in metadata. That
    metadata survives all the way to the Source Viewer in the frontend, so
    the user can see exactly which page an answer came from.
    """
    filename = os.path.basename(file_path)
    reader = PdfReader(file_path)

    documents: LoadedDocuments = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = text.strip()

        # Skip pages that are genuinely empty (e.g. a blank page in the PDF).
        # We still keep going through the rest of the document.
        if not text:
            continue

        documents.append(
            Document(
                page_content=text,
                metadata={
                    "source": filename,
                    "file_type": "pdf",
                    "page": page_number,
                },
            )
        )

    logger.info(f"Loaded {len(documents)} non-empty pages from PDF '{filename}'")
    return documents
