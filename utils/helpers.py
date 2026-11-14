"""Small helper utilities used across the project."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def safe_json_dump(data: Any, indent: int = 2) -> str:
    """Serialize data to JSON, handling non-serializable types gracefully."""
    return json.dumps(data, indent=indent, ensure_ascii=False, default=str)


def safe_json_load(text: str) -> Any:
    """Parse JSON text, returning None on failure."""
    import json as _json

    try:
        return _json.loads(text)
    except (_json.JSONDecodeError, TypeError):
        return None


def extract_json_from_text(text: str) -> Any:
    """Attempt to extract a JSON object from text that may contain extra prose."""
    import json as _json
    import re

    # Try to find a JSON object between the first { and last }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            return _json.loads(candidate)
        except _json.JSONDecodeError:
            pass
    # Fallback: try parsing the whole text
    try:
        return _json.loads(text)
    except _json.JSONDecodeError:
        return None


def timestamp() -> str:
    """Return an ISO-8601 timestamp string."""
    return datetime.now().isoformat()


def ensure_dir(path: str | Path) -> Path:
    """Ensure a directory exists, returning the Path object."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(file_path: str | Path, data: Any) -> None:
    """Write data as JSON to a file, creating parent directories."""
    p = Path(file_path)
    ensure_dir(p.parent)
    p.write_text(safe_json_dump(data), encoding="utf-8")


def read_json(file_path: str | Path) -> Any:
    """Read and parse a JSON file, returning None on failure."""
    p = Path(file_path)
    if not p.exists():
        return None
    try:
        import json as _json

        return _json.loads(p.read_text(encoding="utf-8"))
    except (_json.JSONDecodeError, OSError):
        return None


def slugify(text: str) -> str:
    """Convert text to a safe filename slug."""
    import re

    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")
