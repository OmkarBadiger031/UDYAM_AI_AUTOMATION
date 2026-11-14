
"""Information extraction using Gemini AI.

Reads unstructured business text, extracts structured JSON, identifies
missing/invalid/conflicting fields, and provides confidence scores.

Sensitive information is redacted before transmission to Gemini.
"""

from __future__ import annotations

import json
from typing import Any

from ai.gemini_client import GeminiClient
from ai.prompts import EXTRACTION_PROMPT_TEMPLATE, SYSTEM_PROMPT
from config import get_config
from utils.logger import get_logger
from utils.privacy import redact_text

logger = get_logger("extractor")


class ExtractionResult:
    """Container for extraction results."""

    def __init__(self) -> None:
        self.raw_text: str | None = None
        self.structured_data: dict[str, Any] | None = None
        self.missing_fields: list[str] = []
        self.invalid_fields: list[str] = []
        self.conflicting_fields: list[str] = []
        self.ambiguous_fields: list[str] = []
        self.warnings: list[str] = []
        self.confidence: dict[str, float] = {}
        self.success: bool = False
        self.error: str | None = None


class Extractor:
    """Extracts structured business information from TXT input using Gemini."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()
        self.cfg = get_config()

    def extract(self, text: str) -> ExtractionResult:
        """Extract structured information from raw business text."""

        result = ExtractionResult()

        if not text or not text.strip():
            result.error = "Input text is empty"
            result.success = False
            return result

        if not self.client.is_available():
            result.error = "Gemini client not available (check API key)"
            result.success = False
            return result

        try:
            # IMPORTANT:
            # Redact sensitive information before creating the AI prompt.
            safe_text = redact_text(text)

            # Build the prompt using only redacted business information.
            prompt = f"""{SYSTEM_PROMPT}

{EXTRACTION_PROMPT_TEMPLATE.format(text=safe_text)}

Return ONLY valid JSON.
"""

            # Send only the redacted prompt to Gemini.
            raw = self.client.generate_text(prompt)

            result.raw_text = raw

            # Parse Gemini response.
            parsed = _safe_parse_json(raw)

            if parsed is None:
                result.error = "Gemini returned invalid JSON"
                result.success = False
                return result

            result.structured_data = parsed

            result.missing_fields = (
                parsed.get("missing_fields", []) or []
            )

            result.invalid_fields = (
                parsed.get("invalid_fields", []) or []
            )

            result.conflicting_fields = (
                parsed.get("conflicting_fields", []) or []
            )

            result.ambiguous_fields = (
                parsed.get("ambiguous_fields", []) or []
            )

            result.warnings = (
                parsed.get("warnings", []) or []
            )

            result.confidence = (
                parsed.get("confidence", {}) or {}
            )

            result.success = True

            logger.info(
                "Extraction complete: %d missing, %d invalid, %d conflicting",
                len(result.missing_fields),
                len(result.invalid_fields),
                len(result.conflicting_fields),
            )

        except Exception as exc:
            logger.error(
                "Extraction failed (%s)",
                type(exc).__name__,
            )
            result.error = "Extraction failed. Check application logs."
            result.success = False

        return result

    def extract_from_file(self, file_path: str) -> ExtractionResult:
        """Read a text file and extract information from it."""

        from utils.file_reader import read_text_file_safe

        text, ok = read_text_file_safe(file_path)

        if not ok or not text:
            result = ExtractionResult()
            result.error = f"Could not read file: {file_path}"
            result.success = False
            return result

        return self.extract(text)


def _safe_parse_json(text: str | None) -> dict[str, Any] | None:
    """Parse JSON from text, tolerating markdown fences and extra prose."""

    if not text:
        return None

    text = text.strip()

    # Remove Markdown code fences.
    if text.startswith("```"):
        parts = text.split("```", 2)

        if len(parts) >= 3:
            text = parts[1]

            if text.startswith("json"):
                text = text[4:]

    text = text.strip()

    # Try direct JSON parsing.
    try:
        parsed = json.loads(text)

        if isinstance(parsed, dict):
            return parsed

        return None

    except json.JSONDecodeError:
        pass

    # Try extracting JSON from additional text.
    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1 and end > start:
        try:
            parsed = json.loads(text[start:end + 1])

            if isinstance(parsed, dict):
                return parsed

        except json.JSONDecodeError:
            return None

    return None
