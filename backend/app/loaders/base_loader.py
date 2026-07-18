"""
base_loader.py

Single Responsibility: define the common "shape" every loader must follow.

Why this file exists:
The dispatcher (dispatcher.py) calls loaders without caring which file type
they handle. For that to work, every loader (pdf_loader, docx_loader, ...)
must return data in exactly the same format. This file documents that
contract in one place instead of repeating it in every loader's docstring.

Contract:
    Every loader exposes a single function `load(file_path: str) -> list[Document]`

    Each Document (from langchain_core.documents) looks like:
        Document(
            page_content="... extracted text ...",
            metadata={
                "source": "original_filename.pdf",
                "file_type": "pdf",
                "page": 1,          # only set when the format has pages (pdf)
            }
        )

We reuse LangChain's Document class instead of inventing our own, since the
chunker, vector store and retriever all speak that same format natively.
"""

from langchain_core.documents import Document

# Type alias purely for readability in function signatures across loaders.
LoadedDocuments = list[Document]
