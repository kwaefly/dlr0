import logging
import sys
from pathlib import Path

def setup_logging(log_dir: Path = None):
    """
    Configure comprehensive logging for the video downloader
    Logs will be written to both file and console with detailed formatting
    """
    if log_dir is None:
        # Use the dlr0 directory for logs
        log_dir = Path(__file__).parent.parent / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)

    # Single log file for everything
    log_file = log_dir / "video_downloader.log"

    # Create formatter with detailed information
    file_formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s [%(name)s:%(funcName)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    console_formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s - %(message)s',
        datefmt='%H:%M:%S'
    )

    # File handler - detailed logs, append mode
    file_handler = logging.FileHandler(log_file, mode='a')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    # Console handler - important logs only
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Clear existing handlers
    root_logger.handlers.clear()

    # Add handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    # Create app-specific logger
    app_logger = logging.getLogger('dlr0')
    app_logger.info(f"Logging initialized. Log file: {log_file}")

    return app_logger
