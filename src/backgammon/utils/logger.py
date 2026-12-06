"""Centralized console and rotating file logging setup."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from backgammon.utils.config import AppConfig


def configure_logging(config: AppConfig) -> logging.Logger:
    """Configure the application logger and return its named logger."""
    logger = logging.getLogger("backgammon")
    logger.setLevel(config.log_level)
    logger.propagate = False

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    config.log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        config.log_file,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger
