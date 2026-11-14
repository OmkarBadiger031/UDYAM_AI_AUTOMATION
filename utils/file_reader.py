"""File reading utilities with encoding handling and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from utils.logger import get_logger

logger = get_logger("file_reader")

# Common encodings to try when reading a text file
ENCODINGS = ("utf-8", "utf-8-sig", "cp1252", "latin-1")


def read_text_file(file_path: str | Path) -> str:
    """Read a text file trying multiple encodings.

    Returns the file content as a string. Raises FileNotFoundError if the
    file does not exist, and UnicodeDecodeError if no encoding works.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError("Input file not found.")

    last_error: Optional[Exception] = None
    for encoding in ENCODINGS:
        try:
            content = path.read_text(encoding=encoding)
            logger.info("Input file read successfully using encoding %s (%d chars)", encoding, len(content))
            return content
        except UnicodeDecodeError as exc:
            last_error = exc
            logger.debug("File decoding attempt failed using encoding %s", encoding)
            continue

    raise last_error or UnicodeDecodeError("unknown", b"", 0, 0, "no working encoding")


def read_text_file_safe(file_path: str | Path) -> tuple[str, bool]:
    """Read a text file safely, returning (content, success).

    Never raises. Returns empty string and False on any error.
    """
    try:
        return read_text_file(file_path), True
    except Exception as exc:  # noqa: BLE001 - we want to capture all errors
        logger.warning("File read failed (%s)", type(exc).__name__)
        return "", False


def normalize_whitespace(text: str) -> str:
    """Collapse extra spaces and normalize line endings."""
    if not text:
        return text
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def detect_missing_values(text: str) -> list[str]:
    """Return a list of placeholder tokens indicating missing information."""
    if not text:
        return ["FILE_EMPTY"]
    placeholders = re_placeholder_tokens()
    found = [tok for tok in placeholders if tok.lower() in text.lower()]
    return list(dict.fromkeys(found))  # preserve order, dedupe


import re  # noqa: E402


def re_placeholder_tokens() -> list[str]:
    """Common placeholder tokens that indicate missing/unknown data."""
    return [
        "N/A",
        "NA",
        "Not available",
        "Not Available",
        "Unknown",
        "TBD",
        "To be decided",
        "None",
        "Nil",
        "-",
        "—",
        "",
        "Fill here",
        "Enter details",
    ]


def detect_duplicates(lines: list[str]) -> list[str]:
    """Return duplicate non-empty lines from a list of text lines."""
    seen: set[str] = set()
    dupes: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped in seen:
            dupes.append(stripped)
        else:
            seen.add(stripped)
    return dupes


def detect_conflicts(text: str) -> list[str]:
    """Heuristic detection of potentially conflicting information.

    Looks for repeated field-like labels with different values.
    Returns a list of suspected conflict descriptions.
    """
    conflicts: list[str] = []
    # Simple heuristic: lines containing a colon with differing values for same key
    seen_values: dict[str, list[str]] = {}
    for line in text.splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip().lower()
            value = value.strip()
            if not key or not value:
                continue
            seen_values.setdefault(key, [])
            if value not in seen_values[key]:
                seen_values[key].append(value)
    for key, values in seen_values.items():
        if len(values) > 1:
            conflicts.append(f"Conflicting values for '{key}': {values}")
    return conflicts


def is_file_empty_or_whitespace(file_path: str | Path) -> bool:
    """Return True if the file is empty or contains only whitespace."""
    path = Path(file_path)
    if not path.exists():
        return True
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return True
    return not content.strip()
