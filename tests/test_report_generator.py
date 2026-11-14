from reports.report_generator import ReportGenerator


def test_validation_report_does_not_store_field_values(tmp_path):
    generator = ReportGenerator(output_dir=tmp_path)

    validation_data = {
        "fields": [
            {
                "field": "name",
                "status": "VALID",
                "value": "Test Person",
                "message": "Name is valid",
            },
            {
                "field": "email",
                "status": "VALID",
                "value": "test@example.com",
                "message": "Email is valid",
            },
            {
                "field": "address",
                "status": "VALID",
                "value": "123 Example Street",
                "message": "Address is valid",
            },
        ],
        "missing_mandatory": [],
        "summary": {"VALID": 3},
    }

    report_path = generator.generate_validation_report(validation_data)
    report_text = report_path.read_text(encoding="utf-8")

    assert "Test Person" not in report_text
    assert "test@example.com" not in report_text
    assert "123 Example Street" not in report_text
    assert '"status": "VALID"' in report_text
    assert '"field": "name"' in report_text



def test_execution_report_excludes_personal_and_free_text_data(tmp_path):
    generator = ReportGenerator(output_dir=tmp_path)

    report_path = generator.generate_execution_report(
        status="paused",
        steps={
            "config_loaded": True,
            "dropdown_results": {
                "success": True,
                "requested": ["State"],
                "selected": ["District"],
                "failed": [],
                "private_value": "Private Business Name",
            },
            "private_note": "Private Address",
        },
        errors=[
            {
                "error_type": "validation",
                "message": "Private Person private@example.com",
                "field": "Private Address",
                "is_data_related": True,
                "is_retryable": False,
                "requires_manual": True,
            }
        ],
        manual_actions=["Private Person must verify details"],
        final_review={
            "verification_attempted": True,
            "fields_matched": 5,
            "private_note": "Private Address",
        },
        submission_safety={
            "safety_guard_installed": True,
            "private_note": "Private Business Name",
        },
    )

    report_text = report_path.read_text(encoding="utf-8")

    assert "Private Person" not in report_text
    assert "private@example.com" not in report_text
    assert "Private Address" not in report_text
    assert "Private Business Name" not in report_text
    assert "must verify details" not in report_text

    assert '"status": "paused"' in report_text
    assert '"requested_count": 1' in report_text
    assert '"fields_matched": 5' in report_text


def test_nic_report_excludes_free_text_and_business_details(tmp_path):
    generator = ReportGenerator(output_dir=tmp_path)

    nic_data = {
        "success": True,
        "source": "ai_suggestion",
        "primary": {
            "code": "62020",
            "description": "Private Business Activity",
            "confidence": 0.95,
            "reasoning": "Private Person operates this business",
            "is_primary": True,
            "needs_confirmation": False,
            "source": "ai_suggestion",
        },
        "additional": [],
        "uncertain": ["Private Address and Business Details"],
        "error": "Private Person private@example.com",
    }

    report_path = generator.generate_nic_report(nic_data)
    report_text = report_path.read_text(encoding="utf-8")

    assert "Private Business Activity" not in report_text
    assert "Private Person" not in report_text
    assert "Private Address" not in report_text
    assert "private@example.com" not in report_text
    assert "62020" in report_text
    assert '"success": true' in report_text
    assert '"confidence": 0.95' in report_text


def test_extracted_data_report_is_disabled(tmp_path):
    import pytest

    generator = ReportGenerator(output_dir=tmp_path)

    with pytest.raises(RuntimeError, match="disabled for privacy protection"):
        generator.generate_extracted_data_report({
            "name": "Private Person",
            "email": "private@example.com",
            "business_name": "Private Business",
        })

    assert not (tmp_path / "extracted_data.json").exists()
