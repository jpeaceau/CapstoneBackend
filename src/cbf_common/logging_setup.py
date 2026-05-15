"""Centralised logging configuration."""

from __future__ import annotations

import logging
import sys

from cbf_common.config import settings


def setup_logging(name: str | None = None) -> logging.Logger:
    """Initialise root logging with the configured level and a sensible format.

    Returns the named logger (or the root logger if ``name`` is omitted).
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s :: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(settings.log_level.upper())

    return logging.getLogger(name) if name else root
