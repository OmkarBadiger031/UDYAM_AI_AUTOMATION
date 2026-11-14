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

def test_pan_validation_does_not_retain_sensitive_value():
    result = validate_pan("ABCDE1234F")
    assert result.status == "VALID"
    assert result.value is None


def test_ifsc_validation_does_not_retain_sensitive_value():
    result = validate_ifsc("SBIN0001234")
    assert result.status == "VALID"
    assert result.value is None


def test_nested_bank_ifsc_is_validated():
    data = UdyamRegistrationData(
        bank={
            "bank_name": "Example Bank",
            "ifsc_code": "SBIN0001234",
        }
    )

    report = DataValidator(data).validate_all()
    ifsc_result = next(
        field for field in report.fields
        if field.field == "ifsc_code"
    )

    assert ifsc_result.status == "VALID"
    assert ifsc_result.value is None


def test_ifsc_is_excluded_from_model_serialization():
    data = UdyamRegistrationData(
        bank={
            "bank_name": "Example Bank",
            "ifsc_code": "SBIN0001234",
        }
    )

    assert "SBIN0001234" not in data.to_json(include_sensitive=True)
    assert "SBIN0001234" not in str(data.to_dict_safe())

def test_pan_is_validated_from_protected_model_field():
    data = UdyamRegistrationData(pan_number="ABCDE1234F")
    report = DataValidator(data).validate_all()

    pan_result = next(
        field for field in report.fields
        if field.field == "pan_number"
    )

    assert pan_result.status == "VALID"
    assert pan_result.value is None


def test_invalid_pan_is_rejected():
    result = validate_pan("INVALID123")
    assert result.status == "INVALID"
    assert result.value is None


def test_pan_is_excluded_from_model_serialization():
    data = UdyamRegistrationData(pan_number="ABCDE1234F")

    assert "ABCDE1234F" not in data.to_json(include_sensitive=True)
    assert "ABCDE1234F" not in str(data.to_dict_safe())

def test_valid_gstin_is_not_retained_in_validation_result():
    from validation.validator import validate_gstin

    result = validate_gstin("29ABCDE1234F1Z5")
    assert result.status == "VALID"
    assert result.value is None


def test_invalid_gstin_is_not_retained_in_validation_result():
    from validation.validator import validate_gstin

    result = validate_gstin("INVALID-GSTIN")
    assert result.status == "INVALID"
    assert result.value is None


def test_gstin_is_excluded_from_model_serialization():
    data = UdyamRegistrationData(
        financial={"gstin": "29ABCDE1234F1Z5"}
    )
    assert "29ABCDE1234F1Z5" not in data.to_json(include_sensitive=True)
    assert "29ABCDE1234F1Z5" not in str(data.to_dict_safe())
