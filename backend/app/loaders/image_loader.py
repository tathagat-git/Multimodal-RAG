"""
image_loader.py

Single Responsibility: extract text from an image (.png, .jpg, .jpeg) using OCR.

Input:  path to an image file on disk
Output: list[Document] - a single Document holding the OCR'd text.

This is what makes the pipeline "multimodal": images are converted to text
via OCR (Optical Character Recognition) so they can flow through the exact
same chunking -> embedding -> retrieval pipeline as PDFs, DOCX and TXT files.

Requires the Tesseract OCR engine to be installed on the machine
(see README.md "Installation" section) - pytesseract is just a Python
wrapper around that engine, it does not bundle it.
"""

import os

import pytesseract
from langchain_core.documents import Document
from PIL import Image

from app.loaders.base_loader import LoadedDocuments
from app.utils.exceptions import EmptyDocumentError
from app.utils.logger import get_logger

logger = get_logger(__name__)


def load(file_path: str) -> LoadedDocuments:
    """Run OCR on an image and wrap the extracted text in a Document."""
    filename = os.path.basename(file_path)

    image = Image.open(file_path)
    text = pytesseract.image_to_string(image).strip()

    if not text:
        raise EmptyDocumentError(
            f"OCR could not find any readable text in '{filename}'. "
            f"Try a clearer image with visible text."
        )

    document = Document(
        page_content=text,
        metadata={
            "source": filename,
            "file_type": "image",
        },
    )

    logger.info(f"OCR extracted {len(text)} characters from image '{filename}'")
    return [document]
