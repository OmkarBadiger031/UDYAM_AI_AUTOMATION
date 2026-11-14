"""Privacy-safe logging helpers.

Sensitive information is redacted before being written
to console logs or application log files.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from config import get_config
from utils.privacy import is_sensitive_key, redact_text


class PrivacyFilter(logging.Filter):
    """Redact sensitive information from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()

            # Redact the complete log message.
            record.msg = redact_text(message)
            record.args = ()

            # Sanitize exception information.
            if record.exc_info:
                exception_text = logging.Formatter().formatException(
                    record.exc_info
                )

                record.exc_text = redact_text(exception_text)
                record.exc_info = None

        except Exception:
            # Fail closed if sanitization fails.
            record.msg = "[LOG_MESSAGE_REDACTED]"
            record.args = ()
            record.exc_info = None
            record.exc_text = None

        return True


def mask_dict(data: dict[str, Any] | None) -> dict[str, Any]:
    """Return a recursively sanitized copy of a dictionary."""

    if data is None:
        return {}

    masked: dict[str, Any] = {}

    for key, value in data.items():

        if is_sensitive_key(str(key)):
            masked[key] = "[REDACTED]"

        elif isinstance(value, bool):
            masked[key] = value

        elif isinstance(value, dict):
            masked[key] = mask_dict(value)

        elif isinstance(value, list):
            masked[key] = [
                mask_dict(item)
                if isinstance(item, dict)
                else redact_text(item)
                if isinstance(item, str)
                else item
                for item in value
            ]

        elif isinstance(value, tuple):
            masked[key] = tuple(
                mask_dict(item)
                if isinstance(item, dict)
                else redact_text(item)
                if isinstance(item, str)
                else item
                for item in value
            )

        elif isinstance(value, str):
            masked[key] = redact_text(value)

        else:
            masked[key] = value

    return masked


def mask_text(text: str | None) -> str:
    """Backward-compatible text masking function."""

    return redact_text(text or "")


def setup_logging(
    log_dir: str | None = None,
    level: str = "INFO",
) -> logging.Logger:
    """Configure privacy-filtered console and file logging."""

    cfg = get_config()

    log_dir_path = Path(log_dir or cfg.log_dir)
    log_dir_path.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("udyam_ai")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Remove and close existing handlers safely.
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

        try:
            handler.flush()
        except Exception:
            pass

        try:
            handler.close()
        except Exception:
            pass

    # Prevent duplicate propagation to the root logger.
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    privacy_filter = PrivacyFilter()

    # Console handler.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(privacy_filter)

    # File handler.
    file_handler = logging.FileHandler(
        log_dir_path / "app.log",
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(privacy_filter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger for the given module name."""

    return logging.getLogger(f"udyam_ai.{name}")