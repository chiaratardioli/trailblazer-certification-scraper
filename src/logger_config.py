
import logging
from pathlib import Path
from datetime import datetime


def setup_logger():
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    log_filename = datetime.now().strftime("scraper_%Y-%m-%d_%H-%M-%S.log")
    log_path = log_dir / log_filename

    logger = logging.getLogger("trailblazer_scraper")
    logger.setLevel(logging.INFO)

    # Avoid adding duplicate handlers if setup_logger is called again.
    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger
