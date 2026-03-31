"""
Auto Deal Finder - Logging Configuration
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler

from auto_deal_finder.config import get_settings, LoggingConfig


def setup_logging():
    """Setup application logging"""
    settings = get_settings()
    config: LoggingConfig = settings.logging
    
    # Create logs directory
    log_path = Path(config.file_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, config.level.upper()))
    
    # Clear existing handlers
    logger.handlers = []
    
    # Create formatter
    formatter = logging.Formatter(config.format)
    
    # File handler with rotation
    if config.console_output:
        file_handler = RotatingFileHandler(
            config.file_path,
            maxBytes=config.max_file_size_mb * 1024 * 1024,
            backupCount=config.backup_count
        )
        file_handler.setLevel(getattr(logging, config.level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, config.level.upper()))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger for a specific module"""
    return logging.getLogger(name)


__all__ = ['setup_logging', 'get_logger']