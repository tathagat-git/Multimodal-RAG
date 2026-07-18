"""
upload.py

Single Responsibility: receive an uploaded file, validate it, save it, and
run it through loader -> chunker -> vector store.

Why this file stays "thin":
Notice there is no if/elif on file extensions here, and no FAISS or OCR
code. Those details live in the dispatcher, chunker and vector store
modules. This file's only job is to coordinate the pipeline steps and
translate results/errors into an HTTP response - exactly what an API layer
should do (Single Responsibility).
"""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.api.schemas import UploadResponse
from app.chunkers.text_chunker import chunk_documents
from app.loaders.dispatcher import load_document
from app.utils.exceptions import RAGAppException
from app.utils.file_utils import get_file_extension, save_upload_file, validate_file
from app.utils.logger import get_logger
from app.vectorstore import faiss_store

logger = get_logger(__name__)
router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)) -> UploadResponse:
    """
    Upload a document (PDF, DOCX, TXT, PNG, JPG, JPEG) and index it for search.

    Pipeline: Validate -> Save -> Load -> Chunk -> Embed & Store in FAISS
    """
    try:
        file_bytes = await file.read()
        validate_file(file, len(file_bytes))

        saved_path = save_upload_file(file, file_bytes)

        # Loader dispatcher picks the right loader (pdf/docx/txt/image) for us.
        documents = load_document(saved_path)

        # Chunk the loaded documents while preserving their metadata.
        chunks = chunk_documents(documents)

        # Embed + add to the FAISS index (embedding happens inside faiss_store).
        num_chunks_added = faiss_store.add_documents(chunks)

        return UploadResponse(
            filename=file.filename,
            file_type=get_file_extension(file.filename).lstrip("."),
            num_chunks=num_chunks_added,
        )

    except RAGAppException as error:
        # Our own known, expected errors (bad file type, empty file, etc.)
        # -> 400 Bad Request, with a clear message for the frontend to show.
        logger.warning(f"Upload rejected: {error.message}")
        raise HTTPException(status_code=400, detail=error.message)

    except Exception as error:
        # Anything unexpected -> 500, but still logged and returned cleanly
        # instead of leaking a raw stack trace to the client.
        logger.error(f"Unexpected error during upload: {error}")
        raise HTTPException(status_code=500, detail="Something went wrong while processing the file.")
