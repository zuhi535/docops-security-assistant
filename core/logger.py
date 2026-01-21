# core/logger.py
from __future__ import annotations

import logging
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler


def get_app_data_dir(app_name: str = "DocOpsAssistant") -> Path:
    """
    Windows: %LOCALAPPDATA%\\DocOpsAssistant
    Felülbírálható: DOCOPS_DATA_DIR env var
    """
    override = os.getenv("DOCOPS_DATA_DIR")
    if override:
        p = Path(override).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    localapp = os.getenv("LOCALAPPDATA")
    if localapp:
        p = Path(localapp) / app_name
        p.mkdir(parents=True, exist_ok=True)
        return p

    p = Path.home() / ".local" / "share" / app_name
    p.mkdir(parents=True, exist_ok=True)
    return p


def setup_logger() -> logging.Logger:
    """
    Log helye:
      %LOCALAPPDATA%\\DocOpsAssistant\\logs\\app.log
    Rotating log: 1MB * 3 fájl
    """
    base = get_app_data_dir()
    log_dir = base / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "app.log"

    logger = logging.getLogger("docops")
    logger.propagate = False  # ne duplázzon konzolra/streamlitre
    logger.setLevel(logging.INFO)

    # ne adjunk hozzá többször handler-t (Streamlit rerun miatt fontos!)
    if any(isinstance(h, (logging.FileHandler, RotatingFileHandler)) for h in logger.handlers):
        return logger

    handler = RotatingFileHandler(
        log_path,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    handler.setFormatter(fmt)
    logger.addHandler(handler)

    return logger
