"""
text_chunker.py

Single Responsibility: split loaded Documents into smaller chunks for embedding.

Why we chunk at all:
Embedding models and LLMs work best on small, focused pieces of text. A
50-page PDF loaded as one giant Document would produce a single embedding
that is too "blurry" to match specific questions well. Splitting into
smaller overlapping chunks lets retrieval find the exact paragraph that
answers a question.

Why RecursiveCharacterTextSplitter specifically:
It tries to split on natural boundaries first (paragraphs, then sentences,
then words) before falling back to a hard character cut. This keeps chunks
readable instead of cutting words in half, which is why the architecture
document specifies it.
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import CHUNK_OVERLAP, CHUNK_SIZE
from app.utils.logger import get_logger

logger = get_logger(__name__)


def chunk_documents(documents: list[Document]) -> list[Document]:
    """
    Split a list of Documents into smaller chunked Documents.

    Input:  documents - list of Document objects straight from a loader
                         (one per PDF page, or one per DOCX/TXT/image file)
    Output: list of Document objects, each a smaller chunk, with metadata
            preserved from the original document PLUS a chunk_index added.

    Why metadata preservation matters: every chunk still knows which file
    (and which PDF page) it came from. That's what lets the Source Viewer
    in the frontend show "answer came from report.pdf, page 3".
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        # Try to split on paragraph breaks first, then lines, then words,
        # then finally hard-cut on characters as a last resort.
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks: list[Document] = []

    for doc in documents:
        # split_text keeps just the raw text; we re-attach metadata ourselves
        # below so every chunk gets its own chunk_index on top of the
        # original metadata (source, file_type, page).
        text_pieces = splitter.split_text(doc.page_content)

        for index, piece in enumerate(text_pieces):
            chunk_metadata = dict(doc.metadata)  # copy, don't mutate the original
            chunk_metadata["chunk_index"] = index

            all_chunks.append(Document(page_content=piece, metadata=chunk_metadata))

    logger.info(f"Split {len(documents)} document(s) into {len(all_chunks)} chunk(s)")
    return all_chunks
