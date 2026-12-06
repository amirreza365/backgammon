"""Application bootstrap."""

from __future__ import annotations

import argparse
import logging

from backgammon import __version__
from backgammon.errors import BackgammonError
from backgammon.utils.config import AppConfig
from backgammon.utils.logger import configure_logging


def run(config: AppConfig | None = None) -> int:
    """Start the application foundation and return a process exit code."""
    try:
        app_config = config or AppConfig.from_environment()
        logger = configure_logging(app_config)
    except (BackgammonError, OSError) as exc:
        logging.getLogger("backgammon").error("Application startup failed: %s", exc)
        return 1

    logger.info("Backgammon %s startup complete.", __version__)
    logger.info("The core rules engine and baseline offline agents are ready.")
    return 0


def main() -> int:
    """Console-script entry point and frozen-package diagnostic check."""
    parser = argparse.ArgumentParser(description="Offline backgammon")
    parser.add_argument("--self-check", action="store_true", help="check bundled runtime and local model")
    parser.add_argument("--version", action="version", version=f"Backgammon {__version__}")
    arguments = parser.parse_args()
    if arguments.self_check:
        try:
            logger = configure_logging(AppConfig.from_environment())
            import numpy
            import pygame

            from backgammon.intelligence.model_manager import ModelManager
            from backgammon.interface.localization import make_font, render_text

            model = ModelManager.load()
            pygame.font.init()
            persian_sample = render_text(
                make_font(18, "fa"), "آزمون فارسی ۱۲۳", True, (255, 255, 255), "fa",
            )
            if persian_sample.get_width() <= 0:
                raise RuntimeError("Bundled Persian font did not render text.")
            logger.info(
                "Self-check passed: pygame=%s numpy=%s model=%s",
                pygame.version.ver, numpy.__version__, model.metadata.get("name", "local"),
            )
            return 0
        except Exception:
            logging.getLogger("backgammon").exception("Application self-check failed.")
            return 1
    startup_code = run()
    if startup_code:
        return startup_code
    from backgammon.interface.window import BackgammonWindow

    logging.getLogger("backgammon").info("Starting the Pygame-CE desktop window.")
    return BackgammonWindow().run()
