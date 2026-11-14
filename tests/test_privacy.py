from utils.privacy import (
    redact_text,
    redact_for_ai,
    sanitize_for_log,
    is_sensitive_key,
)


def test_redact_aadhaar():
    result = redact_text("Aadhaar: 1234 5678 9012")
    assert "1234 5678 9012" not in result
    assert "AADHAAR_REDACTED" in result


def test_redact_pan():
    result = redact_text("PAN: ABCDE1234F")
    assert "ABCDE1234F" not in result
    assert "PAN_REDACTED" in result


def test_redact_gstin():
    result = redact_text("GSTIN: 29ABCDE1234F1Z5")
    assert "29ABCDE1234F1Z5" not in result
    assert "GSTIN_REDACTED" in result


def test_redact_ifsc():
    result = redact_text("IFSC: SBIN0001234")
    assert "SBIN0001234" not in result
    assert "IFSC_REDACTED" in result


def test_redact_mobile():
    result = redact_text("Mobile: 9876543210")
    assert "9876543210" not in result
    assert "MOBILE_REDACTED" in result


def test_redact_bank_account():
    result = redact_text("Account Number: 123456789012")
    assert "123456789012" not in result
    assert "BANK_ACCOUNT_REDACTED" in result


def test_redact_otp():
    result = redact_text("OTP: 123456")
    assert "123456" not in result
    assert "OTP_REDACTED" in result


def test_redact_sensitive_nested_dictionary():
    data = {
        "business": {
            "aadhaar_number": "123456789012",
            "name": "Test Business",
        }
    }

    result = redact_for_ai(data)

    assert result["business"]["aadhaar_number"] == "[REDACTED]"
    assert result["business"]["name"] == "Test Business"


def test_redact_sensitive_strings_inside_lists():
    data = {
        "notes": [
            "Mobile number: 9876543210",
            "Business information",
        ]
    }

    result = redact_for_ai(data)

    assert "9876543210" not in result["notes"][0]
    assert result["notes"][1] == "Business information"


def test_sanitize_strings_inside_lists():
    data = [
        "Mobile number: 9876543210",
        "Normal business information",
    ]

    result = sanitize_for_log(data)

    assert "9876543210" not in result[0]
    assert result[1] == "Normal business information"


# Regression tests for sensitive dictionary keys.

def test_company_name_is_not_sensitive():
    assert is_sensitive_key("company_name") is False


def test_pan_number_is_sensitive():
    assert is_sensitive_key("pan_number") is True


def test_bank_account_number_is_sensitive():
    assert is_sensitive_key("bank_account_number") is True


def test_camel_case_pan_number_is_sensitive():
    assert is_sensitive_key("panNumber") is True