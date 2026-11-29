"""Structured JSON logging with request ID correlation and strict PII scrubbing."""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

# Sensitive keys that must never be emitted in log records
_FORBIDDEN_LOG_KEYS = frozenset(
    {
        "has_sensitive_member",
        "authorization",
        "token",
        "api_key",
        "gemini_api_key",
        "raw_lat",
        "raw_lon",
        "body",
    }
)


class StructuredJsonFormatter(logging.Formatter):
    """Format logs as Google Cloud Logging-compatible structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_ctx.get(),
        }
        if hasattr(record, "extra_fields") and isinstance(record.extra_fields, dict):
            for key, val in record.extra_fields.items():
                if key.lower() not in _FORBIDDEN_LOG_KEYS:
                    payload[key] = val
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON output."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(StructuredJsonFormatter())
    root.handlers = [handler]
