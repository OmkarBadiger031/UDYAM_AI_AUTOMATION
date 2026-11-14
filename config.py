"""Configuration loader for Udyam AI Automation.

Reads settings from environment variables (.env file) with sensible defaults.
Never hardcodes secrets. All secrets must come from the environment.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator


# Root project directory
ROOT_DIR = Path(__file__).resolve().parent

# Load .env if present
load_dotenv(ROOT_DIR / ".env", override=False)


class AppConfig(BaseModel):
    """Application configuration loaded from environment."""

    # Gemini AI
    gemini_api_key: str | None = Field(
        default=None,
        alias="GEMINI_API_KEY",
    )

    gemini_model: str = Field(
        default="gemini-2.0-flash-exp",
        alias="GEMINI_MODEL",
    )

    # Portal
    udyam_portal_url: str = Field(
        default="https://udyamregistration.gov.in/UdyamRegistration.aspx",
        alias="UDYAM_PORTAL_URL",
    )

    @field_validator("udyam_portal_url")
    @classmethod
    def validate_udyam_portal_url(cls, value: str) -> str:
        """Allow navigation only to the official Udyam HTTPS endpoint."""

        if not value or value != value.strip():
            raise ValueError("Udyam portal URL is empty or contains whitespace.")

        try:
            parsed = urlsplit(value)
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Invalid Udyam portal URL.") from exc

        if parsed.scheme.lower() != "https":
            raise ValueError("Udyam portal must use HTTPS.")

        if parsed.hostname != "udyamregistration.gov.in":
            raise ValueError(
                "Blocked: URL is not the official Udyam portal domain."
            )

        if parsed.username is not None or parsed.password is not None:
            raise ValueError("Credentials are not allowed in the portal URL.")

        if port not in (None, 443):
            raise ValueError("Unexpected port in portal URL.")

        if parsed.path != "/UdyamRegistration.aspx":
            raise ValueError("Unexpected Udyam portal URL path.")

        if parsed.query or parsed.fragment:
            raise ValueError(
                "Query parameters and fragments are not allowed in portal URL."
            )

        return value

    # Automation
    headless: bool = Field(default=False, alias="HEADLESS")
    slow_mo: int = Field(default=200, alias="SLOW_MO")
    timeout_ms: int = Field(default=30000, alias="TIMEOUT_MS")
    navigation_timeout_ms: int = Field(
        default=60000,
        alias="NAVIGATION_TIMEOUT_MS",
    )

    # Safety guard
    block_final_submit: bool = Field(
        default=True,
        alias="BLOCK_FINAL_SUBMIT",
    )

    # Directories
    log_dir: str = Field(default="logs", alias="LOG_DIR")
    screenshot_dir: str = Field(default="screenshots", alias="SCREENSHOT_DIR")
    output_dir: str = Field(default="output", alias="OUTPUT_DIR")
    input_dir: str = Field(default="input", alias="INPUT_DIR")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Sensitive fields
    sensitive_fields: list[str] = Field(
        default_factory=lambda: [
            "aadhaar_number",
            "pan_number",
            "bank_account_number",
            "otp",
            "ifsc_code",
        ]
    )


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    """Return the cached application configuration."""
    return AppConfig(**os.environ)


def get_project_path(*parts: str) -> Path:
    """Return an absolute path under the project root."""
    return ROOT_DIR.joinpath(*parts)


def is_configured() -> bool:
    """Return True if the Gemini API key is present."""
    cfg = get_config()
    return bool(
        cfg.gemini_api_key
        and cfg.gemini_api_key != "your_api_key_here"
    )


def mask_value(value: str | None) -> str:
    """Mask a sensitive value for safe logging."""
    if not value:
        return "[EMPTY]"

    if len(value) <= 4:
        return "****"

    return f"****{value[-4:]}"