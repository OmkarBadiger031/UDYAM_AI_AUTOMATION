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

        logger.info("Report written: %s", filename)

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
        """Generate an execution report."""

        if submission_safety is None:
            submission_safety = {
                "final_submit_clicked": "not_independently_verified",
                "registration_completed": "not_independently_verified",
                "safety_guard_active": "not_independently_verified",
                "stopped_before_submission": "not_independently_verified",
                "technical_submission_prevention_guaranteed": False,
            }

        report = {
            "generated_at": datetime.now().isoformat(),
            "application": "Udyam AI Automation System",
            "status": status,
            "steps": steps or {},
            "errors": errors or [],
            "manual_actions_required": manual_actions or [],
            "final_review": final_review or {},
            "submission_safety": submission_safety,
            "privacy": {
                "report_payload_sanitized_before_write": True,
                "sanitization_is_heuristic": True,
                "complete_sensitive_data_removal_guaranteed": False,
                "logs_independently_audited": False,
                "sensitive_data_storage_independently_verified": False,
            },
        }

        return self.write_json(
            "execution_report.json",
            report,
        )

    def generate_validation_report(
        self,
        validation_result: dict[str, Any],
    ) -> Path:
        """Generate the validation report."""

        report = {
            "generated_at": datetime.now().isoformat(),
            "validation": validation_result,
        }

        return self.write_json(
            "validation_report.json",
            report,
        )

    def generate_nic_report(
        self,
        nic_result: dict[str, Any],
    ) -> Path:
        """Generate NIC recommendations report."""

        report = {
            "generated_at": datetime.now().isoformat(),
            "nic_recommendations": nic_result,
        }

        return self.write_json(
            "nic_recommendations.json",
            report,
        )

    def generate_extracted_data_report(
        self,
        data: dict[str, Any],
    ) -> Path:
        """Generate a sanitized extracted-data report."""

        return self.write_json(
            "extracted_data.json",
            data,
        )