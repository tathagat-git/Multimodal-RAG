"""
dispatcher.py

Single Responsibility: pick the correct loader for a given file extension.

Why this file exists:
Without this dispatcher, api/upload.py would need a big if/else or
if/elif chain checking file extensions and calling the right loader. That
would violate Single Responsibility (the API layer would know about file
parsing details) and would grow messy as we add more file types.

Instead, upload.py just calls:
    documents = dispatcher.load_document(file_path)

and this file handles routing to pdf_loader / docx_loader / txt_loader /
image_loader based on the extension. Adding a new file type later only
means adding ONE line to the LOADER_MAP below - no other file changes.
"""

from app.loaders import docx_loader, image_loader, pdf_loader, txt_loader
from app.loaders.base_loader import LoadedDocuments
from app.utils.exceptions import UnsupportedFileTypeError
from app.utils.file_utils import get_file_extension
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Maps a file extension to the loader module responsible for it.
# Each loader module must expose a `load(file_path: str) -> list[Document]` function.
LOADER_MAP = {
    ".pdf": pdf_loader,
    ".docx": docx_loader,
    ".txt": txt_loader,
    ".png": image_loader,
    ".jpg": image_loader,
    ".jpeg": image_loader,
}


def load_document(file_path: str) -> LoadedDocuments:
    """
    Route a file to the correct loader based on its extension.

    Input:  file_path - path to a file already saved on disk
    Output: list[Document] as produced by the matching loader

    Raises UnsupportedFileTypeError if no loader is registered for the
    extension (this should rarely happen since file_utils.validate_file
    already checks this before the file is even saved).
    """
    extension = get_file_extension(file_path)
    loader_module = LOADER_MAP.get(extension)

    if loader_module is None:
        raise UnsupportedFileTypeError(f"No loader registered for '{extension}' files")

    logger.info(f"Dispatching '{file_path}' to {loader_module.__name__}")
    return loader_module.load(file_path)
