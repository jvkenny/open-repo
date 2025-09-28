"""Logging helpers for the Auto ArcGIS project."""

from __future__ import annotations

import logging
from pathlib import Path

from rich.logging import RichHandler


def configure_logging(level: int = logging.INFO, log_file: Path | None = None) -> None:
    """Configure global logging with optional file output."""

    handlers: list[logging.Handler] = [
        RichHandler(markup=False, rich_tracebacks=True),
    ]
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
        handlers.append(file_handler)

    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="%H:%M:%S",
        handlers=handlers,
    )
