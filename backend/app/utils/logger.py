"""
logger.py

Single Responsibility: configure and provide one consistent logger for the
whole backend.

Why this file exists:
Without a central logger, every module would call print() or set up its own
logging.basicConfig(), which leads to duplicated/inconsistent log formats.
Instead, every module does:

    from app.utils.logger import get_logger
    logger = get_logger(__name__)

and gets a logger that already has the right format and log level.
"""

import logging
import sys

from app.config import LOG_LEVEL


def get_logger(name: str) -> logging.Logger:
    """
    Create (or reuse) a logger with a consistent format.

    Input:  name - usually __name__ of the calling module, so log lines show
                    exactly which file produced them.
    Output: a configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    # Guard against adding duplicate handlers if get_logger() is called
    # multiple times for the same module (e.g. during hot-reload in dev).
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(LOG_LEVEL.upper())

    return logger
