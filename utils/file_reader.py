
"""Utilities for reading and validating business information files."""

from __future__ import annotations

import re
from pathlib import Path


def read_text_file(file_path: str | Path) -> str:
    """Read a text file using supported encodings."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin-1"]

    for encoding in encodings:
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(f"Unable to decode file: {path}")


def read_text_file_safe(file_path: str | Path) -> tuple[str, bool]:
    """Read a text file safely without raising an exception."""

    try:
        content = read_text_file(file_path)
        return content, True

    except (OSError, ValueError):
        return "", False


def is_file_empty_or_whitespace(file_path: str | Path) -> bool:
    """Check whether a file is empty or contains only whitespace."""

    try:
        content = read_text_file(file_path)
        return not content.strip()

    except (OSError, ValueError):
        return True


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace while preserving line separation."""

    if not text:
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n")

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in text.split("\n")
    ]

    lines = [line for line in lines if line]

    return "\n".join(lines)


def detect_missing_values(text: str) -> list[str]:
    """Detect standalone placeholder tokens in text."""

    if not text or not text.strip():
        return ["FILE_EMPTY"]

    found = []

    for token in re_placeholder_tokens():
        pattern = rf"(?<!\S){re.escape(token)}(?!\S)"

        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(token)

    return found


def re_placeholder_tokens() -> list[str]:
    """Return common missing-information placeholder tokens."""

    return [
        "N/A",
        "NA",
        "Not available",
        "Unknown",
        "TBD",
        "To be decided",
        "None",
        "Nil",
        "-",
        "—",
        "Fill here",
        "Enter details",
    ]


def detect_duplicates(lines: list[str]) -> list[str]:
    """Detect duplicate non-empty lines."""

    seen: set[str] = set()
    duplicates: list[str] = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        normalized = stripped.lower()

        if normalized in seen:
            duplicates.append(stripped)
        else:
            seen.add(normalized)

    return duplicates


def detect_conflicts(text: str) -> list[str]:
    """Detect fields that have multiple different values."""

    if not text:
        return []

    fields: dict[str, set[str]] = {}

    for line in text.splitlines():

        if ":" not in line:
            continue

        key, value = line.split(":", 1)

        key = key.strip().lower()
        value = value.strip()

        if not key or not value:
            continue

        fields.setdefault(key, set()).add(value)

    conflicts = []

    for key, values in fields.items():

        if len(values) > 1:
            conflicts.append(
                f"Conflicting values for field '{key}'"
            )

    return conflicts
