
"""Google Gemini API client with privacy protection,
bounded retries and error handling.
"""

from __future__ import annotations

import json
import time
from typing import Any

from google import genai
from google.genai import types as genai_types

from config import get_config
from utils.logger import get_logger
from utils.privacy import redact_for_ai, redact_text

logger = get_logger("gemini_client")


# Permanent errors that should not be retried.
PERMANENT_ERROR_MESSAGES = (
    "api_key",
    "authentication",
    "invalid_api_key",
    "permission",
    "quota_exceeded",
    "billing",
    "disabled",
)


class GeminiClient:
    """Wrapper around Google Gen AI with privacy protection."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ):
        cfg = get_config()

        self.api_key = api_key or cfg.gemini_api_key
        self.model = model or cfg.gemini_model

        self._client: Any = None
        self._initialized = False

    def _ensure_client(self) -> None:
        """Initialize the Gemini client when required."""

        if self._initialized:
            return

        if not self.api_key or self.api_key == "your_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY is not configured. Set it in .env."
            )

        try:
            self._client = genai.Client(
                api_key=self.api_key,
                http_options=genai_types.HttpOptions(timeout=30000),
            )
            self._initialized = True

            logger.info(
                "Gemini client initialized (model=%s)",
                self.model,
            )

        except Exception:
            logger.error("Failed to initialize Gemini client.")
            raise

    def is_available(self) -> bool:
        """Check whether the Gemini client can be initialized."""

        try:
            self._ensure_client()
            return True

        except Exception:
            return False

    def generate_text(
        self,
        prompt: str,
        data: dict[str, Any] | None = None,
        max_retries: int = 3,
        retry_delay: float = 2.0,
    ) -> str:
        """Generate text using Gemini after redacting sensitive data."""

        self._ensure_client()

        # First layer: redact sensitive dictionary fields.
        safe_data = redact_for_ai(data or {})

        # Second layer: redact sensitive patterns in the prompt.
        safe_prompt = redact_text(prompt)

        # Add separately supplied context only after redaction.
        if safe_data:
            safe_context = redact_text(
                json.dumps(
                    safe_data,
                    indent=2,
                    ensure_ascii=False,
                )
            )

            safe_prompt += (
                "\n\nCONTEXT (sensitive information redacted):\n"
                + safe_context
            )

        last_error: Exception | None = None

        for attempt in range(1, max_retries + 1):

            try:
                logger.info(
                    "Calling Gemini (attempt %d/%d)",
                    attempt,
                    max_retries,
                )

                response = self._client.models.generate_content(
                    model=self.model,
                    contents=safe_prompt,
                    config=genai_types.GenerateContentConfig(
                        temperature=0.2,
                        max_output_tokens=4096,
                    ),
                )

                response_text = response.text or ""

                logger.info(
                    "Gemini response received (%d characters)",
                    len(response_text),
                )

                return response_text

            except Exception as exc:
                last_error = exc

                error_message = str(exc).lower()

                is_permanent = any(
                    permanent_error in error_message
                    for permanent_error in PERMANENT_ERROR_MESSAGES
                )

                if is_permanent:
                    logger.error(
                        "Permanent Gemini API error. Not retrying."
                    )
                    break

                if attempt < max_retries:

                    logger.warning(
                        "Gemini attempt %d failed. Retrying in %s seconds.",
                        attempt,
                        retry_delay,
                    )

                    time.sleep(retry_delay * attempt)

                else:
                    logger.error(
                        "Gemini exhausted %d retries.",
                        max_retries,
                    )

        raise RuntimeError(
            f"Gemini API failed after {max_retries} retries: "
            f"{type(last_error).__name__ if last_error else 'Unknown error'}"
        )

    def generate_json(
        self,
        prompt: str,
        data: dict[str, Any] | None = None,
        max_retries: int = 3,
    ) -> dict[str, Any] | None:
        """Generate and parse a JSON response from Gemini."""

        for attempt in range(1, max_retries + 1):

            try:
                response_text = self.generate_text(
                    prompt,
                    data,
                    max_retries=1,
                )

                parsed = _parse_json_response(response_text)

                if parsed is not None:
                    return parsed

                logger.warning(
                    "Gemini returned invalid JSON (attempt %d/%d)",
                    attempt,
                    max_retries,
                )

            except Exception as exc:

                logger.warning(
                    "Gemini JSON attempt %d failed (%s)",
                    attempt,
                    type(exc).__name__,
                )

                if attempt >= max_retries:
                    break

        return None


def _parse_json_response(
    text: str,
) -> dict[str, Any] | None:
    """Parse JSON from Gemini output."""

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

        candidate = text[start:end + 1]

        try:
            parsed = json.loads(candidate)

            if isinstance(parsed, dict):
                return parsed

        except json.JSONDecodeError:
            return None

    return None
