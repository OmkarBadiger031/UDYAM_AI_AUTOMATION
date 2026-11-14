"""Privacy utilities.

Redacts sensitive information before it is sent to AI,
written to logs, or included in reports.
"""

from __future__ import annotations

import re
from typing import Any


SENSITIVE_FIELDS = (
    "aadhaar_number",
    "aadhaar",
    "aadhar",
    "pan_number",
    "pan",
    "bank_account_number",
    "account_number",
    "account",
    "ifsc_code",
    "ifsc",
    "otp",
    "mobile_number",
    "phone_number",
    "mobile",
    "phone",
    "password",
    "token",
    "secret",
)


def is_sensitive_key(key: str) -> bool:
    """Check whether a dictionary key identifies sensitive information."""

    key_text = str(key).strip()

    # Convert camelCase and PascalCase into separate words.
    key_text = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        key_text,
    )

    key_lower = key_text.lower()

    # Split the key into individual words.
    words = {
        word
        for word in re.split(r"[^a-z0-9]+", key_lower)
        if word
    }

    # Match complete words instead of arbitrary substrings.
    sensitive_words = set()

    for field in SENSITIVE_FIELDS:
        sensitive_words.update(
            word
            for word in re.split(r"[^a-z0-9]+", field.lower())
            if word
        )

    return bool(words.intersection(sensitive_words))


def redact_text(text: str) -> str:
    """Redact recognised sensitive patterns from arbitrary text."""

    if not text:
        return ""

    # GSTIN
    text = re.sub(
        r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b",
        "[GSTIN_REDACTED]",
        text,
        flags=re.IGNORECASE,
    )

    # PAN
    text = re.sub(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        "[PAN_REDACTED]",
        text,
        flags=re.IGNORECASE,
    )

    # IFSC
    text = re.sub(
        r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
        "[IFSC_REDACTED]",
        text,
        flags=re.IGNORECASE,
    )

    # Bank account numbers when explicitly labelled.
    text = re.sub(
        r"(?i)(bank\s+account(?:\s+number)?|account\s+number|"
        r"account\s+no\.?|a/c\s+no\.?)\s*[:#-]?\s*[A-Z0-9-]{6,20}",
        r"\1: [BANK_ACCOUNT_REDACTED]",
        text,
    )

    # OTP values when explicitly labelled.
    text = re.sub(
        r"(?i)(otp|one[- ]time password)\s*[:#-]?\s*\d{4,8}\b",
        r"\1: [OTP_REDACTED]",
        text,
    )

    # Aadhaar
    text = re.sub(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
        "[AADHAAR_REDACTED]",
        text,
    )

    # Indian mobile numbers.
    text = re.sub(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        "[MOBILE_REDACTED]",
        text,
    )

    # Other long numeric identifiers.
    text = re.sub(
        r"(?<!\d)\d{11,18}(?!\d)",
        "[IDENTIFIER_REDACTED]",
        text,
    )

    return text


def redact_for_ai(data: Any) -> Any:
    """Recursively redact sensitive information before AI processing."""

    if isinstance(data, dict):
        result = {}

        for key, value in data.items():
            if is_sensitive_key(str(key)):
                result[key] = "[REDACTED]"
            else:
                result[key] = redact_for_ai(value)

        return result

    if isinstance(data, list):
        return [redact_for_ai(item) for item in data]

    if isinstance(data, tuple):
        return tuple(redact_for_ai(item) for item in data)

    if isinstance(data, str):
        return redact_text(data)

    return data


def sanitize_for_log(data: Any) -> Any:
    """Recursively sanitize values before logging or reporting."""

    if isinstance(data, dict):
        return {
            key: (
                "[REDACTED]"
                if is_sensitive_key(str(key))
                else sanitize_for_log(value)
            )
            for key, value in data.items()
        }

    if isinstance(data, list):
        return [sanitize_for_log(item) for item in data]

    if isinstance(data, tuple):
        return tuple(sanitize_for_log(item) for item in data)

    if isinstance(data, str):
        return redact_text(data)

    return data


def mask_text(text: str | None) -> str:
    """Backward-compatible masking function."""

    return redact_text(text or "")


def mask_value(value: str | None) -> str:
    """Safely mask values before logging."""

    if value is None or value == "":
        return "[EMPTY]"

    value = str(value)
    redacted = redact_text(value)

    if redacted != value:
        return redacted

    if len(value) <= 4:
        return "****"

    return f"****{value[-4:]}"