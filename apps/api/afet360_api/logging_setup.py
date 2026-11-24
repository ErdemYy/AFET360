import json
import logging
from datetime import UTC, datetime
from logging.config import dictConfig
from pathlib import Path
from typing import Any


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        message = record.getMessage() if record.name.startswith("afet360.") else "server_event"
        event: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": message,
        }
        if record.name == "afet360.operational":
            event.update(getattr(record, "operational", {}))
        return json.dumps(event)


def configure_logging(level: str, log_file: Path | None = None) -> None:
    handler: dict[str, Any] = {"class": "logging.StreamHandler", "formatter": "json"}
    if log_file is not None:
        handler = {
            "class": "logging.handlers.RotatingFileHandler", "formatter": "json",
            "filename": str(log_file), "maxBytes": 1_000_000, "backupCount": 2,
            "encoding": "utf-8",
        }
    dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"json": {"()": JsonFormatter}},
        "handlers": {"output": handler},
        "root": {"level": level, "handlers": ["output"]},
    })
