"""Validation rules and status classification for Udyam registration data."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from validation.models import UdyamRegistrationData
from utils.logger import get_logger

logger = get_logger("validator")

# Validation statuses
VALID = "VALID"
MISSING = "MISSING"
INVALID = "INVALID"
CONFLICTING = "CONFLICTING"
REQUIRES_CONFIRMATION = "REQUIRES_CONFIRMATION"
OPTIONAL = "OPTIONAL"

# PAN regex: 5 letters, 4 digits, 1 letter (e.g. ABCDE1234F)
PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")

# IFSC regex: 4 chars, 0, 6 chars (e.g. SBIN0001234)
IFSC_REGEX = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

# PIN code: 6 digits
PIN_REGEX = re.compile(r"^[1-9][0-9]{5}$")

# Date formats accepted
DATE_FORMATS = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y")


class FieldValidation:
    """Result of validating a single field."""

    def __init__(
        self,
        field: str,
        status: str,
        value: Any = None,
        message: str = "",
        suggested_fix: str | None = None,
    ):
        self.field = field
        self.status = status
        self.value = value
        self.message = message
        self.suggested_fix = suggested_fix

    def to_dict(self) -> dict[str, Any]:
        return {
            "field": self.field,
            "status": self.status,
            "value": self.value,
            "message": self.message,
            "suggested_fix": self.suggested_fix,
        }


class ValidationReport:
    """Container for all validation results."""

    def __init__(self) -> None:
        self.fields: list[FieldValidation] = []
        self.missing_mandatory: list[str] = []
        self.has_errors: bool = False
        self.has_missing_mandatory: bool = False
        self.summary: dict[str, int] = {}

    def add(self, field_validation: FieldValidation) -> None:
        self.fields.append(field_validation)
        if field_validation.status in (INVALID, MISSING):
            self.has_errors = True
        if field_validation.status == MISSING:
            self.missing_mandatory.append(field_validation.field)

    def to_dict(self) -> dict[str, Any]:
        return {
            "fields": [f.to_dict() for f in self.fields],
            "missing_mandatory": self.missing_mandatory,
            "has_errors": self.has_errors,
            "has_missing_mandatory": self.has_missing_mandatory,
            "summary": self.summary,
        }


def validate_pan(value: str | None) -> FieldValidation:
    """Validate PAN format without retaining the sensitive value."""
    if not value:
        return FieldValidation("pan_number", MISSING, None, "PAN is required")
    if PAN_REGEX.match(value.strip().upper()):
        return FieldValidation("pan_number", VALID, None, "PAN format is valid")
    return FieldValidation("pan_number", INVALID, None, "PAN format is invalid")


def validate_ifsc(value: str | None) -> FieldValidation:
    """Validate IFSC format without retaining the sensitive value."""
    if not value:
        return FieldValidation("ifsc_code", MISSING, None, "IFSC code is required")
    if IFSC_REGEX.match(value.strip().upper()):
        return FieldValidation("ifsc_code", VALID, None, "IFSC format is valid")
    return FieldValidation("ifsc_code", INVALID, None, "IFSC format is invalid")


def validate_pin(value: str | None) -> FieldValidation:
    """Validate PIN code format (6 digits, not starting with 0)."""
    if not value:
        return FieldValidation("pin_code", MISSING, None, "PIN code is required")
    digits = re.sub(r"\D", "", value)
    if PIN_REGEX.match(digits):
        return FieldValidation("pin_code", VALID, digits)
    return FieldValidation("pin_code", INVALID, value, "PIN code must be a 6-digit number")


def validate_date(value: str | None, field_name: str = "date") -> FieldValidation:
    """Validate a date string against accepted formats."""
    if not value:
        return FieldValidation(field_name, MISSING, None, f"{field_name} is required")
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(value.strip(), fmt)
            return FieldValidation(field_name, VALID, value.strip())
        except ValueError:
            continue
    return FieldValidation(field_name, INVALID, value, f"{field_name} must be a valid date (DD/MM/YYYY)")


def validate_employee_count(value: Any, field_name: str) -> FieldValidation:
    """Validate employee count is a non-negative integer."""
    if value is None or value == "":
        return FieldValidation(field_name, MISSING, None, f"{field_name} is required")
    try:
        count = int(value)
        if count < 0:
            return FieldValidation(field_name, INVALID, value, f"{field_name} cannot be negative")
        return FieldValidation(field_name, VALID, count)
    except (ValueError, TypeError):
        return FieldValidation(field_name, INVALID, value, f"{field_name} must be a number")


def validate_financial(value: Any, field_name: str) -> FieldValidation:
    """Validate a financial value (investment/turnover). Missing = null, not zero."""
    if value is None or value == "":
        return FieldValidation(field_name, MISSING, None, f"{field_name} is not provided (null, not zero)")
    try:
        amount = Decimal(str(value))
        if amount < 0:
            return FieldValidation(field_name, INVALID, value, f"{field_name} cannot be negative")
        return FieldValidation(field_name, VALID, amount)
    except (InvalidOperation, ValueError, TypeError):
        return FieldValidation(field_name, INVALID, value, f"{field_name} must be a numeric amount")


def validate_organisation_type(value: str | None) -> FieldValidation:
    """Validate organisation type against allowed values."""
    allowed = {
        "proprietorship", "partnership", "huf", "company", "llp",
        "society", "trust", "co-operative", "cooperative",
    }
    if not value:
        return FieldValidation("organisation_type", MISSING, None, "Organisation type is required")
    if value.strip().lower() in allowed:
        return FieldValidation("organisation_type", VALID, value.strip())
    return FieldValidation("organisation_type", INVALID, value, f"Unknown organisation type: {value}")


def validate_major_activity(value: str | None) -> FieldValidation:
    """Validate major activity is Manufacturing or Services."""
    allowed = {"manufacturing", "services"}
    if not value:
        return FieldValidation("major_activity", MISSING, None, "Major activity is required")
    if value.strip().lower() in allowed:
        return FieldValidation("major_activity", VALID, value.strip().capitalize())
    return FieldValidation("major_activity", INVALID, value, "Major activity must be Manufacturing or Services")


def validate_email(value: str | None) -> FieldValidation:
    """Basic email format validation."""
    if not value:
        return FieldValidation("email", OPTIONAL, None, "Email is optional")
    if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value.strip()):
        return FieldValidation("email", VALID, value.strip())
    return FieldValidation("email", INVALID, value, "Invalid email format")


def validate_gstin(value: str | None) -> FieldValidation:
    """Basic GSTIN format validation (15 chars)."""
    if not value:
        return FieldValidation("gstin", OPTIONAL, None, "GSTIN is optional (only if GST applicable)")
    gstin = value.strip().upper()
    if re.match(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$", gstin):
        return FieldValidation("gstin", VALID, None, "GSTIN format is valid")
    return FieldValidation("gstin", INVALID, None, "Invalid GSTIN format")


class DataValidator:
    """Validates complete Udyam registration data."""

    def __init__(self, data: UdyamRegistrationData | dict[str, Any]):
        if isinstance(data, dict):
            # Convert dict to model for consistent access
            self.data = UdyamRegistrationData(**data) if data else UdyamRegistrationData()
        else:
            self.data = data
        self.report = ValidationReport()

    def validate_all(self) -> ValidationReport:
        """Run all validation checks and populate the report."""
        r = self.report

        # Entrepreneur
        r.add(validate_pan(getattr(self.data, "pan_number", None) or self._get_flat("pan_number")))
        r.add(validate_email(self.data.entrepreneur.email))
        r.add(self._required_check("entrepreneur.name", self.data.entrepreneur.name))
        r.add(self._required_check("entrepreneur.mobile", self.data.entrepreneur.mobile))

        # Enterprise
        r.add(validate_organisation_type(self.data.enterprise.organisation_type))
        r.add(validate_major_activity(self.data.enterprise.major_activity))
        r.add(validate_date(self.data.enterprise.date_of_commencement, "date_of_commencement"))
        r.add(self._required_check("enterprise.name", self.data.enterprise.name))
        r.add(self._required_check("enterprise.business_activity", self.data.enterprise.business_activity))

        # Address
        r.add(validate_pin(self.data.address.pin_code))
        r.add(self._required_check("address.office_address", self.data.address.office_address))
        r.add(self._required_check("address.state", self.data.address.state))
        r.add(self._required_check("address.district", self.data.address.district))

        # Bank
        r.add(validate_ifsc(self.data.bank.ifsc_code))
        r.add(self._required_check("bank.bank_name", self.data.bank.bank_name))

        # Financial
        r.add(validate_financial(self.data.financial.investment, "investment"))
        r.add(validate_financial(self.data.financial.turnover, "turnover"))
        r.add(validate_gstin(self.data.financial.gstin))

        # Employees
        r.add(validate_employee_count(self.data.employees.male, "employees.male"))
        r.add(validate_employee_count(self.data.employees.female, "employees.female"))
        r.add(validate_employee_count(self.data.employees.total, "employees.total"))

        # Build summary
        statuses = [f.status for f in r.fields]
        r.summary = {
            VALID: statuses.count(VALID),
            MISSING: statuses.count(MISSING),
            INVALID: statuses.count(INVALID),
            CONFLICTING: statuses.count(CONFLICTING),
            REQUIRES_CONFIRMATION: statuses.count(REQUIRES_CONFIRMATION),
            OPTIONAL: statuses.count(OPTIONAL),
        }
        r.has_missing_mandatory = len(r.missing_mandatory) > 0
        return r

    def _required_check(self, field: str, value: Any) -> FieldValidation:
        if value is None or str(value).strip() == "":
            return FieldValidation(field, MISSING, None, f"{field} is required")
        return FieldValidation(field, VALID, value)

    def _get_flat(self, key: str) -> Any:
        """Access a flat key from the raw dict if model doesn't have it."""
        raw = self.data if isinstance(self.data, dict) else self.data.model_dump()
        return raw.get(key)


def classify_field(value: Any, is_mandatory: bool = True) -> str:
    """Classify a field value into a validation status."""
    if value is None or str(value).strip() == "":
        return MISSING if is_mandatory else OPTIONAL
    return VALID
