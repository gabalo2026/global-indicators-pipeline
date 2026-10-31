import logging
import sys
import os

from utils.file_utils import ensure_directory_exists
from config.settings import Settings


def setup_logger(name: str = "pipeline") -> logging.Logger:
    """Create a logger that writes to a UTF-8 log file and to the console"""

    # Get the logger by name (the same name always returns the same logger)
    logger = logging.getLogger(name)

    # If it already has handlers it was configured before: reuse it
    if logger.handlers:
        return logger

    # Minimum level to log (INFO, ERROR, ...) and don't pass messages to the root logger
    logger.setLevel(Settings.LOG_LEVEL)
    logger.propagate = False

    # Format of each line: date - level - message
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    # Make sure the log folder exists before opening the file
    ensure_directory_exists(os.path.dirname(Settings.LOG_FILE))

    # File handler: 
    file_handler = logging.FileHandler(Settings.LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    # Console handler: force UTF-8 on stdout (not available in Jupyter, so check first)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    # Attach both handlers: every message goes to the file and the console
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    return logger
