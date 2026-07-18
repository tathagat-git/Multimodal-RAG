"""
exceptions.py

Single Responsibility: define custom exception types for this project.

Why this file exists:
"Fail Fast" is one of our core principles. Instead of letting a generic
Exception bubble up (which gives the user a confusing 500 error with no
useful message), we raise specific, named exceptions. api/upload.py and
api/chat.py catch these and turn them into clean, predictable JSON error
responses with the right HTTP status code.
"""


class RAGAppException(Exception):
    """Base class for every custom exception in this project."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class UnsupportedFileTypeError(RAGAppException):
    """Raised when a user uploads a file type we don't have a loader for."""
    pass


class FileTooLargeError(RAGAppException):
    """Raised when an uploaded file exceeds MAX_FILE_SIZE_MB."""
    pass


class EmptyDocumentError(RAGAppException):
    """Raised when a file was loaded but no text could be extracted from it."""
    pass


class VectorStoreNotReadyError(RAGAppException):
    """Raised when a search/chat request comes in before any documents are indexed."""
    pass


class LLMGenerationError(RAGAppException):
    """Raised when the call to the LLM (via OpenRouter) fails."""
    pass


class InvalidEvalDatasetError(RAGAppException):
    """Raised when an uploaded evaluation dataset JSON is missing or malformed."""
    pass
