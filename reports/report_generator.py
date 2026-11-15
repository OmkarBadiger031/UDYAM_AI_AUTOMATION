"""Report generator.

Generates execution reports while applying privacy sanitization.

Privacy sanitization is best-effort and does not guarantee that
all sensitive information is removed.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from config import get_config
from utils.helpers import ensure_dir, safe_json_dump
from utils.logger import get_logger
from utils.privacy import sanitize_for_log

logger = get_logger("report_generator")


class ReportGenerator:
    """Generates JSON reports for the automation run."""

    def __init__(self, output_dir: str | Path | None = None):
        cfg = get_config()
        self.output_dir = Path(output_dir or cfg.output_dir)
        ensure_dir(self.output_dir)

    def write_json(self, filename: str, data: Any) -> Path:
        """Sanitize and write a JSON report."""

        path = self.output_dir / filename
        ensure_dir(path.parent)

        safe_data = sanitize_for_log(data)

        path.write_text(
            safe_json_dump(safe_data),
            encoding="utf-8",
        )

        logger.info("Report written successfully")

        return path

    def generate_execution_report(
        self,
        status: str,
        steps: dict[str, Any],
        errors: list[dict[str, Any]] | None = None,
        manual_actions: list[str] | None = None,
        final_review: dict[str, Any] | None = None,
        submission_safety: dict[str, Any] | None = None,
    ) -> Path:
        """Generate an execution report using explicit safe fields."""

        allowed_statuses = {
            "paused",
            "cancelled",
            "completed",
            "dry_run_completed",
            "failed",
            "review_ready_stopped_before_submission",
        }

        safe_status = (
            status if status in allowed_statuses else "unknown"
        )

        allowed_steps = {
            "config_loaded",
            "txt_read",
            "non_sensitive_extracted",
            "ai_processed",
            "json_generated",
            "validation_done",
            "missing_identified",
            "nic_generated",
            "nic_confirmation_requested",
            "nic_confirmation_received",
            "validation_report",
            "pause_if_missing",
            "report_generated",
            "browser_launched",
            "safety_guard_installed",
            "portal_opened",
            "workflow_inspected",
            "fields_filled",
            "manual_verification_acknowledged",
            "resumed",
            "dropdowns_handled",
            "errors_detected",
            "verification_attempted",
            "verification_done",
            "verification_passed",
            "final_review_reached",
            "stopped_before_submit",
            "safety_guard_armed",
        }

        safe_steps = {}
        for key, value in (steps or {}).items():
            if key in allowed_steps and isinstance(value, bool):
                safe_steps[key] = value

        dropdowns = (steps or {}).get("dropdown_results")
        if isinstance(dropdowns, dict):
            safe_steps["dropdown_results"] = {
                "success": bool(dropdowns.get("success", False)),
                "requested_count": len(dropdowns.get("requested", [])),
                "selected_count": len(dropdowns.get("selected", [])),
                "failed_count": len(dropdowns.get("failed", [])),
            }

        error_items = errors or []
        safe_errors = {
            "count": len(error_items),
            "data_related_count": sum(
                1 for item in error_items
                if isinstance(item, dict)
                and item.get("is_data_related") is True
            ),
            "retryable_count": sum(
                1 for item in error_items
                if isinstance(item, dict)
                and item.get("is_retryable") is True
            ),
            "manual_required_count": sum(
                1 for item in error_items
                if isinstance(item, dict)
                and item.get("requires_manual") is True
            ),
        }

        safe_final_review = {}
        allowed_review_fields = {
            "verification_attempted",
            "verification_passed",
            "reached_review_stage",
            "fields_matched",
            "fields_mismatched",
            "fields_not_found",
        }

        for key, value in (final_review or {}).items():
            if key not in allowed_review_fields:
                continue
            if isinstance(value, bool):
                safe_final_review[key] = value
            elif isinstance(value, int) and not isinstance(value, bool):
                safe_final_review[key] = max(0, value)

        safe_submission_safety = {}
        allowed_safety_fields = {
            "application_issued_final_submit_action",
            "registration_completion_confirmed",
            "safety_guard_installed",
            "safety_guard_armed",
            "automation_stopped_before_submission",
            "technical_submission_prevention_guaranteed",
            "final_submit_clicked",
            "registration_completed",
            "safety_guard_active",
            "stopped_before_submission",
        }

        for key, value in (submission_safety or {}).items():
            if key not in allowed_safety_fields:
                continue
            if isinstance(value, bool):
                safe_submission_safety[key] = value
            elif value == "not_independently_verified":
                safe_submission_safety[key] = value

        report = {
            "generated_at": datetime.now().isoformat(),
            "application": "Udyam AI Automation System",
            "status": safe_status,
            "steps": safe_steps,
            "errors": safe_errors,
            "manual_actions_required_count": len(manual_actions or []),
            "final_review": safe_final_review,
            "submission_safety": safe_submission_safety,
            "privacy": {
                "execution_report_uses_explicit_allowlist": True,
                "free_text_error_messages_excluded": True,
                "manual_action_text_excluded": True,
                "submitted_field_values_excluded": True,
            },
        }

        return self.write_json("execution_report.json", report)

    def generate_validation_report(
        self,
        validation_result: dict[str, Any],
    ) -> Path:
        """Generate the validation report."""

        # Allow only known numeric validation counters.
        raw_summary = validation_result.get("summary", {})
        allowed_summary_keys = {
            "VALID", "MISSING", "INVALID",
            "CONFLICTING", "REQUIRES_CONFIRMATION", "OPTIONAL",
        }
        safe_summary = {
            key: value
            for key, value in raw_summary.items()
            if isinstance(raw_summary, dict)
            and key in allowed_summary_keys
            and type(value) is int
            and value >= 0
        } if isinstance(raw_summary, dict) else {}

        # Build a privacy-safe validation report.
        # Never serialize submitted field values or free-text messages.
        safe_validation = {
            "fields": [
                {
                    "field": str(item.get("field", "unknown")),
                    "status": str(item.get("status", "UNKNOWN")),
                }
                for item in validation_result.get("fields", [])
                if isinstance(item, dict)
            ],
            "missing_mandatory": [
                str(field)
                for field in validation_result.get("missing_mandatory", [])
            ],
            "has_errors": bool(validation_result.get("has_errors", False)),
            "has_missing_mandatory": bool(
                validation_result.get("has_missing_mandatory", False)
            ),
            "summary": safe_summary,
        }

        report = {
            "generated_at": datetime.now().isoformat(),
            "validation": safe_validation,
        }

        return self.write_json(
            "validation_report.json",
            report,
        )

    def generate_nic_report(
        self,
        nic_result: dict[str, Any],
    ) -> Path:
        """Generate a NIC report containing only approved structured data."""

        allowed_sources = {"ai_suggestion", "manual", "verified"}

        def safe_recommendation(item: Any) -> dict[str, Any] | None:
            if not isinstance(item, dict):
                return None

            code = item.get("code")
            safe_code = (
                str(code)
                if code is not None
                and str(code).isdigit()
                and 2 <= len(str(code)) <= 6
                else None
            )

            confidence = item.get("confidence")
            safe_confidence = None
            if (
                isinstance(confidence, (int, float))
                and not isinstance(confidence, bool)
                and 0 <= confidence <= 1
            ):
                safe_confidence = float(confidence)

            source = item.get("source")
            safe_source = (
                source if source in allowed_sources else "unknown"
            )

            return {
                "code": safe_code,
                "confidence": safe_confidence,
                "is_primary": item.get("is_primary") is True,
                "needs_confirmation": (
                    item.get("needs_confirmation") is True
                ),
                "source": safe_source,
            }

        primary = safe_recommendation(nic_result.get("primary"))
        additional = [
            safe_item
            for item in nic_result.get("additional", [])
            if (safe_item := safe_recommendation(item)) is not None
        ]

        report = {
            "generated_at": datetime.now().isoformat(),
            "nic_recommendations": {
                "success": nic_result.get("success") is True,
                "primary": primary,
                "additional": additional,
                "additional_count": len(additional),
                "uncertain_count": len(nic_result.get("uncertain", [])),
                "source": (
                    nic_result.get("source")
                    if nic_result.get("source") in allowed_sources
                    else "unknown"
                ),
            },
        }

        # The report is already built from an explicit privacy allowlist.
        # Avoid generic text redaction, which incorrectly masks NIC codes.
        path = self.output_dir / "nic_recommendations.json"
        ensure_dir(path.parent)
        path.write_text(safe_json_dump(report), encoding="utf-8")
        logger.info("NIC report written successfully")
        return path

    def generate_extracted_data_report(
        self,
        data: dict[str, Any],
    ) -> Path:
        """Prevent storage of raw extracted business information."""

        raise RuntimeError(
            "Extracted-data reports are disabled for privacy protection."
        )