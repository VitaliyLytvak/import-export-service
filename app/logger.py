import logging
import os
from logging.handlers import RotatingFileHandler
from app.config import settings

def setup_logger():
    logger = logging.getLogger("import_export")
    if logger.handlers:
        return logger
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(log_level)
    logger.propagate = False
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    log_directory = os.path.dirname(settings.LOG_FILE)
    if log_directory:
        os.makedirs(log_directory, exist_ok=True)
        
    file_handler = RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger

logger = setup_logger()
