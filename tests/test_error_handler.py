"""Tests for error handler (offline, uses mock page)."""

from automation.error_handler import ErrorHandler, PortalError


def test_portal_error_to_dict():
    error = PortalError(
        error_type="validation_message",
        message="Field required",
        field="pan_number",
        is_data_related=True,
        is_retryable=False,
        requires_manual=True,
    )

    result = error.to_dict()

    assert result["error_type"] == "validation_message"
    assert result["message"] == "Field required"
    assert result["field"] == "pan_number"
    assert result["requires_manual"] is True


def test_error_handler_summary():
    # Create an object without calling __init__.
    handler = ErrorHandler.__new__(ErrorHandler)

    handler.errors = [
        PortalError("validation", "msg1", "f1", True, False, True),
        PortalError("page_load", "msg2", None, False, True, False),
    ]

    summary = handler.get_summary()

    assert summary["total"] == 2
    assert summary["resolved"] == 0
    assert summary["data_related"] == 1
    assert summary["automation_related"] == 1
    assert summary["requires_manual"] == 1
    assert len(summary["errors"]) == 2


def test_portal_error_masks_sensitive_information():
    sensitive_values = [
        "123456789012",
        "ABCDE1234F",
        "9876543210",
        "1234567890123456",
    ]

    error = PortalError(
        error_type="validation_message",
        message=(
            "Aadhaar: 123456789012, "
            "PAN: ABCDE1234F, "
            "Mobile: 9876543210, "
            "Bank Account: 1234567890123456"
        ),
        field="PAN: ABCDE1234F",
    )

    result = error.to_dict()

    for value in sensitive_values:
        assert value not in error.message
        assert value not in result["message"]
        assert value not in (result["field"] or "")


def test_portal_error_preserves_safe_information():
    error = PortalError(
        error_type="validation_message",
        message="Please enter a valid business name",
        field="business_name",
        requires_manual=True,
    )

    result = error.to_dict()

    assert result["message"] == "Please enter a valid business name"
    assert result["field"] == "business_name"
    assert result["requires_manual"] is True