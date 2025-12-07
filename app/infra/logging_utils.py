"""Logging utilities"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


class LogManager:
    """Manages application logging"""

    _instance = None
    _logger = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize logging"""
        if self._logger is None:
            self._setup_logging()

    def _setup_logging(self, log_dir: Optional[Path] = None):
        """
        Setup logging configuration

        Args:
            log_dir: Directory for log files
        """
        # Create logger
        self._logger = logging.getLogger("kindle_converter")
        self._logger.setLevel(logging.DEBUG)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s", datefmt="%H:%M:%S"
        )
        console_handler.setFormatter(console_format)
        self._logger.addHandler(console_handler)

        # File handler (optional)
        if log_dir:
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.log"

            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(logging.DEBUG)
            file_format = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            file_handler.setFormatter(file_format)
            self._logger.addHandler(file_handler)

    def get_logger(self) -> logging.Logger:
        """Get logger instance"""
        return self._logger

    def log_conversion_start(self, source_file: Path, target_format: str):
        """Log conversion start"""
        self._logger.info(f"Starting conversion: {source_file.name} -> {target_format}")

    def log_conversion_end(self, source_file: Path, output_file: Path, success: bool):
        """Log conversion end"""
        if success:
            self._logger.info(f"Conversion successful: {output_file}")
        else:
            self._logger.error(f"Conversion failed: {source_file.name}")

    def log_repair_start(self, epub_file: Path):
        """Log repair start"""
        self._logger.info(f"Starting EPUB repair: {epub_file.name}")

    def log_repair_end(self, epub_file: Path, output_file: Path, success: bool):
        """Log repair end"""
        if success:
            self._logger.info(f"Repair successful: {output_file}")
        else:
            self._logger.error(f"Repair failed: {epub_file.name}")

    def log_error(self, message: str, exception: Optional[Exception] = None):
        """Log error with optional exception"""
        if exception:
            self._logger.error(f"{message}: {str(exception)}", exc_info=True)
        else:
            self._logger.error(message)

    def log_warning(self, message: str):
        """Log warning"""
        self._logger.warning(message)

    def log_info(self, message: str):
        """Log info"""
        self._logger.info(message)

    def log_debug(self, message: str):
        """Log debug"""
        self._logger.debug(message)


# Convenience function
def get_logger() -> logging.Logger:
    """Get application logger"""
    return LogManager().get_logger()
