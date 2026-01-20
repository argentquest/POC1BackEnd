import logging
import sys
import os
from logging.handlers import TimedRotatingFileHandler

# Log file path - in the backend directory
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend.log")

def setup_logging():
    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler (rotate hourly)
    file_handler = TimedRotatingFileHandler(
        LOG_FILE,
        when="H",
        interval=1,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        handlers=[console_handler, file_handler]
    )

    # Reduce noise from apscheduler
    logging.getLogger("apscheduler").setLevel(logging.WARNING)

logger = logging.getLogger("archsync")
