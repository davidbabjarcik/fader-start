"""Logovanie do súboru fader_start.log (s časom) a voliteľne do konzoly."""
from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .config import app_dir

LOGGER_NAME = "fader_start"
_log_path: Path | None = None


def log_path() -> Path:
    return _log_path or (app_dir() / "fader_start.log")


def setup(console: bool = False, debug: bool = False) -> logging.Logger:
    global _log_path
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    if logger.handlers:
        return logger
    fmt = logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")

    candidates = [app_dir() / "fader_start.log"]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "FaderStart" / "fader_start.log")
    for path in candidates:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fh = RotatingFileHandler(path, maxBytes=512_000, backupCount=3, encoding="utf-8")
            fh.setFormatter(fmt)
            logger.addHandler(fh)
            _log_path = path
            break
        except OSError:
            continue

    if console and sys.stdout is not None:
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))
        logger.addHandler(ch)
    return logger


def get() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)
