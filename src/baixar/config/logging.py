"""Cross-platform rotating file logger for Hoard."""

from __future__ import annotations

import logging
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QStandardPaths

_LOGGER_NAME = "hoard"


def log_file_path() -> Path:
    """Return OS-agnostic rotating log file path."""
    loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    base = Path(loc) if loc else Path(tempfile.gettempdir()) / "Hoard"
    return base / "logs" / "hoard.log"


def get_logger() -> logging.Logger:
    """Return the shared application logger."""
    return logging.getLogger(_LOGGER_NAME)


def setup_logging() -> logging.Logger:
    """Configure rotating file logging and uncaught-exception hook once."""
    logger = get_logger()
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    target = log_file_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            target,
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
        )
        logger.addHandler(handler)
    except OSError:
        logger.addHandler(logging.NullHandler())

    prev_hook = sys.excepthook

    def _excepthook(exc_type, exc_value, exc_tb) -> None:
        logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, exc_tb))
        prev_hook(exc_type, exc_value, exc_tb)

    sys.excepthook = _excepthook
    logger.info("Hoard logger initialized (%s)", target)
    return logger
