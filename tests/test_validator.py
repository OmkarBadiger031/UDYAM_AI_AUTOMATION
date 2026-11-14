"""Tests for the DataValidator."""

from validation.models import UdyamRegistrationData
from validation.validator import (
    DataValidator,
    validate_email,
    validate_financial,
    validate_ifsc,
    validate_major_activity,
    validate_organisation_type,
    validate_pan,
    validate_pin,
)


def test_validate_pan_valid():
    result = validate_pan("ABCDE1234F")
    assert result.status == "VALID"


def test_validate_pan_invalid():
    result = validate_pan("INVALID")
    assert result.status == "INVALID"


def test_validate_pan_missing():
    result = validate_pan(None)
    assert result.status == "MISSING"


def test_validate_ifsc_valid():
    result = validate_ifsc("SBIN0001234")
    assert result.status == "VALID"


def test_validate_ifsc_invalid():
    result = validate_ifsc("BADIFSC")
    assert result.status == "INVALID"


def test_validate_pin_valid():
    result = validate_pin("452001")
    assert result.status == "VALID"


def test_validate_pin_invalid():
    result = validate_pin("12345")
    assert result.status == "INVALID"


def test_validate_email_valid():
    result = validate_email("test@example.com")
    assert result.status == "VALID"


def test_validate_email_invalid():
    result = validate_email("not-an-email")
    assert result.status == "INVALID"


def test_validate_financial_missing_not_zero():
    result = validate_financial(None, "investment")
    assert result.status == "MISSING"
    assert result.value is None


def test_validate_financial_valid():
    result = validate_financial("500000", "investment")
    assert result.status == "VALID"


def test_validate_organisation_type_valid():
    result = validate_organisation_type("Proprietorship")
    assert result.status == "VALID"


def test_validate_organisation_type_invalid():
    result = validate_organisation_type("Unknown Type")
    assert result.status == "INVALID"


def test_validate_major_activity_valid():
    result = validate_major_activity("Services")
    assert result.status == "VALID"


def test_validate_major_activity_invalid():
    result = validate_major_activity("Trading")
    assert result.status == "INVALID"


def test_validator_full_report():
    data = UdyamRegistrationData(
        entrepreneur__name="John Doe",
        enterprise__name="Test Biz",
        enterprise__organisation_type="Proprietorship",
        enterprise__major_activity="Services",
        address__state="Madhya Pradesh",
        address__district="Indore",
        address__pin_code="452001",
    )
    validator = DataValidator(data)
    report = validator.validate_all()
    assert "VALID" in report.summary
    assert "MISSING" in report.summary
