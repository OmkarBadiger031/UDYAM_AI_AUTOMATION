
"""Main entry point for the Udyam AI Automation System.

Workflow:
1. Load configuration
2. Read business_data.txt
3. Prepare non-sensitive extraction context
4. Extract information using Gemini AI
5. Generate structured JSON
6. Validate information
7. Identify missing and invalid information
8. Generate NIC recommendations
9. Request explicit NIC confirmation
10. Generate validation report
11. Pause if mandatory information is missing
12. Launch Playwright and install SubmitGuard
13. Open the Udyam portal
14. Inspect the registration workflow
15. Fill applicable non-sensitive fields
16. Pause for manual OTP/CAPTCHA verification
17. Resume after manual verification
18. Handle permitted dropdowns
19. Detect validation errors
20. Verify entered information
21. Check review stage
22. Arm safety guard and stop before submission
23. Generate execution report

The application does not automate OTP, Aadhaar verification,
CAPTCHA, or final registration submission.

SubmitGuard is an additional safeguard, not an absolute
guarantee against every possible browser submission path.
"""

from __future__ import annotations

import sys
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai.extractor import Extractor
from ai.gemini_client import GeminiClient
from ai.nic_mapper import NICMapper

from automation.browser import BrowserManager
from automation.dropdown_handler import DropdownHandler
from automation.error_handler import ErrorHandler
from automation.form_filler import FormFiller
from automation.portal_inspector import PortalInspector
from automation.review_verifier import ReviewVerifier
from automation.submit_guard import SubmitGuard

from config import get_config, get_project_path, is_configured

from reports.report_generator import ReportGenerator

from utils.file_reader import (
    detect_conflicts,
    detect_duplicates,
    detect_missing_values,
    is_file_empty_or_whitespace,
    normalize_whitespace,
    read_text_file,
)

from utils.helpers import timestamp
from utils.logger import get_logger, setup_logging
from utils.privacy import mask_text

from validation.business_rules import BusinessRulesEngine
from validation.models import UdyamRegistrationData
from validation.validator import DataValidator


logger = get_logger("main")

INPUT_FILE = get_project_path("input", os.getenv("UDYAM_INPUT_FILE", "business_data.txt"))


def print_step(step: str, message: str) -> None:
    """Print a formatted progress step."""

    print(f"\n{'=' * 60}")
    print(f"STEP {step}: {message}")
    print(f"{'=' * 60}")


# ---------------------------------------------------------
# STEP 1
# ---------------------------------------------------------

def step1_load_config() -> Any:
    """Load application configuration."""

    print_step("1", "Load configuration")

    cfg = get_config()

    print(f"  Project root: {ROOT}")
    print(f"  Gemini model: {cfg.gemini_model}")
    print(f"  Portal URL: {cfg.udyam_portal_url}")
    print(f"  Headless: {cfg.headless}")
    print(f"  Safety guard (block submit): {cfg.block_final_submit}")

    if not is_configured():
        print("  WARNING: GEMINI_API_KEY is not configured.")
        print("  AI features may be unavailable.")
    else:
        print("  Gemini API key: configured")

    return cfg


# ---------------------------------------------------------
# STEP 2
# ---------------------------------------------------------

def step2_read_txt() -> str:
    """Read business_data.txt without exposing its contents."""

    print_step("2", "Read business_data.txt")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    if is_file_empty_or_whitespace(INPUT_FILE):
        raise ValueError(
            "Input file is empty or whitespace only."
        )

    text = read_text_file(INPUT_FILE)
    text = normalize_whitespace(text)

    print(f"  File: {INPUT_FILE.name}")
    print(f"  Size: {len(text)} characters")
    print("  Encoding: handled automatically")

    missing = detect_missing_values(text)
    duplicates = detect_duplicates(text.splitlines())
    conflicts = detect_conflicts(text)

    print(f"  Placeholder tokens found: {len(missing)}")
    print(f"  Duplicate lines found: {len(duplicates)}")
    print(f"  Potential conflicts found: {len(conflicts)}")

    return text


# ---------------------------------------------------------
# STEP 3
# ---------------------------------------------------------

def step3_extract_non_sensitive(text: str) -> dict[str, Any]:
    """Extract protected and tax information locally."""

    print_step("3", "Extract local protected information")

    local_data = {
        "pan_number": None,
        "ifsc_code": None,
        "gstin": None,
        "gst_applicable": None,
    }

    for line in text.splitlines():
        if ":" not in line:
            continue

        label, value = line.split(":", 1)
        key = label.strip().casefold()
        value = value.strip() or None

        if key in ("pan number", "pan"):
            local_data["pan_number"] = value
        elif key == "ifsc code":
            local_data["ifsc_code"] = value
        elif key == "gstin":
            local_data["gstin"] = value
        elif key == "gst applicable":
            local_data["gst_applicable"] = value

    print("  PAN, IFSC and GST details extracted locally.")
    print("  IFSC and GST details extracted locally.")
    print("  Sensitive values are not displayed.")

    return local_data


# ---------------------------------------------------------
# STEP 4
# ---------------------------------------------------------

def step4_process_with_gemini(text: str) -> Any:
    """Process information using Gemini AI."""

    print_step("4", "Process information using Gemini AI")

    client = GeminiClient()
    extractor = Extractor(client)

    if not client.is_available():
        print(
            "  Gemini client unavailable. "
            "Using fallback extraction."
        )

        return extractor.extract(text)

    result = extractor.extract(text)

    if result.success:
        print("  Extraction successful")
        print(f"  Missing fields: {len(result.missing_fields)}")
        print(f"  Invalid fields: {len(result.invalid_fields)}")
        print(
            f"  Conflicting fields: "
            f"{len(result.conflicting_fields)}"
        )
        print(
            f"  Ambiguous fields: "
            f"{len(result.ambiguous_fields)}"
        )
    else:
        print("  Extraction failed.")

    return result


# ---------------------------------------------------------
# STEP 5
# ---------------------------------------------------------

def step5_generate_structured_json(
    result: Any,
) -> dict[str, Any]:
    """Generate and normalize structured JSON."""

    print_step("5", "Generate structured JSON")

    if not result.success:
        print("  Skipping JSON generation.")

        return {
            "error": "Extraction failed"
        }

    data = dict(result.structured_data or {})

    # Preserve confidence information separately.
    confidence_data = data.get("confidence") or {}

    if not isinstance(confidence_data, dict):
        confidence_data = {}

    confidence_data = dict(confidence_data)

    # Sections containing Gemini {value, confidence} fields.
    sections = [
        "entrepreneur",
        "enterprise",
        "address",
        "plant",
        "bank",
        "financial",
        "employees",
        "optional_registrations",
    ]

    for section in sections:

        section_data = data.get(section)

        if not isinstance(section_data, dict):
            continue

        normalized_section = {}

        for field, item in section_data.items():

            if (
                isinstance(item, dict)
                and "value" in item
            ):

                normalized_section[field] = item["value"]

                confidence = item.get("confidence")

                if (
                    isinstance(confidence, (int, float))
                    and not isinstance(confidence, bool)
                ):
                    confidence_data[
                        f"{section}.{field}"
                    ] = float(confidence)

            else:
                normalized_section[field] = item

        data[section] = normalized_section

    # Preserve confidence separately from the actual field values.
    data["confidence"] = confidence_data

    # Restrict bank information to bank_name.
    bank_data = data.get("bank") or {}

    if isinstance(bank_data, dict):
        data["bank"] = {
            "bank_name": bank_data.get("bank_name")
        }
    else:
        data["bank"] = {}

    print("  Structured JSON normalized successfully.")

    print(
        f"  Entrepreneur fields: "
        f"{len(data.get('entrepreneur', {}))}"
    )

    print(
        f"  Enterprise fields: "
        f"{len(data.get('enterprise', {}))}"
    )

    print(
        f"  NIC classifications: "
        f"{len(data.get('nic_classifications', []))}"
    )

    print("  Confidence information preserved.")

    return data


# ---------------------------------------------------------
# STEP 6
# ---------------------------------------------------------

def step6_validate_information(
    data: dict[str, Any],
    local_protected_data: dict[str, Any] | None = None,
) -> Any:
    """Validate normalized extracted information."""

    print_step("6", "Validate information")

    normalized_data = dict(data or {})

    # Normalize Gemini warnings.
    warnings = normalized_data.get("warnings") or []

    if not isinstance(warnings, list):
        warnings = [warnings]

    normalized_warnings = []

    for warning in warnings:

        if isinstance(warning, str):

            normalized_warnings.append({
                "message": warning,
                "severity": "info",
            })

        elif isinstance(warning, dict):

            normalized_warnings.append(warning)

    normalized_data["warnings"] = normalized_warnings

    # Keep bank name from AI, but IFSC only from local extraction.
    bank_data = normalized_data.get("bank") or {}
    local_protected_data = local_protected_data or {}

    # PAN is supplied only from local extraction, never from Gemini.
    normalized_data["pan_number"] = local_protected_data.get("pan_number")

    normalized_data["bank"] = {
        "bank_name": (
            bank_data.get("bank_name")
            if isinstance(bank_data, dict)
            else None
        ),
        "ifsc_code": local_protected_data.get("ifsc_code"),
    }

    # Preserve AI financial values, but use locally extracted GST details.
    financial_data = normalized_data.get("financial") or {}

    if not isinstance(financial_data, dict):
        financial_data = {}

    financial_data["gstin"] = local_protected_data.get("gstin")
    financial_data["gst_applicable"] = (
        local_protected_data.get("gst_applicable")
    )

    normalized_data["financial"] = financial_data

    # Convert normalized data into the Pydantic model.
    try:

        udyam_data = UdyamRegistrationData(
            **normalized_data
        )

    except Exception as exc:

        logger.error(
            "Model conversion failed (%s)",
            type(exc).__name__,
        )

        if hasattr(exc, "errors"):

            for issue in exc.errors():

                field = ".".join(
                    str(part)
                    for part in issue.get("loc", ())
                )

                error_type = issue.get(
                    "type",
                    "unknown",
                )

                logger.error(
                    "Validation issue: field=%s, type=%s",
                    field,
                    error_type,
                )

        print("  Model conversion failed.")
        print("  Review validation issues in the log.")

        raise RuntimeError(
            "Extracted information could not be converted "
            "into the validation model."
        ) from None

    # Run field validation.
    validator = DataValidator(udyam_data)
    report = validator.validate_all()

    # Run business rule validation.
    rules_engine = BusinessRulesEngine(udyam_data)
    violations = rules_engine.evaluate_all()

    print(
        f"  Valid fields: "
        f"{report.summary.get('VALID', 0)}"
    )

    print(
        f"  Missing fields: "
        f"{report.summary.get('MISSING', 0)}"
    )

    print(
        f"  Invalid fields: "
        f"{report.summary.get('INVALID', 0)}"
    )

    print(
        f"  Business rule violations: "
        f"{len(violations)}"
    )

    for violation in violations:

        safe_message = mask_text(
            str(violation.message)
        )

        print(
            f"  - [{violation.severity}] "
            f"{violation.rule}: {safe_message}"
        )

    return {
        "validator": report,
        "business_rules": violations,
    }


# ---------------------------------------------------------
# STEP 7
# ---------------------------------------------------------

def step7_identify_missing_invalid(
    validation: Any,
) -> dict[str, Any]:
    """Identify missing and invalid information."""

    print_step("7", "Identify missing and invalid information")

    report = (
        validation.get("validator")
        if isinstance(validation, dict)
        else validation
    )

    missing = report.missing_mandatory if report else []

    print(f"  Missing mandatory fields: {len(missing)}")

    if missing:
        print("  Mandatory information requires attention.")

    return {
        "missing_mandatory": missing,
        "summary": report.summary if report else {},
    }


# ---------------------------------------------------------
# STEP 8
# ---------------------------------------------------------

def step8_generate_nic_recommendations(
    data: dict[str, Any],
) -> Any:
    """Generate NIC recommendations."""

    print_step("8", "Generate NIC recommendations")

    enterprise = data.get("enterprise", {})
    activity = enterprise.get("business_activity", "") or ""

    client = GeminiClient()
    mapper = NICMapper(client)

    result = mapper.map_activity(activity)

    if result.success:
        primary = result.primary

        print(
            f"  Primary NIC: "
            f"{primary.code if primary else 'None'}"
        )

        print(
            f"  Additional NICs: "
            f"{len(result.additional)}"
        )

        print(
            f"  Uncertain classifications: "
            f"{len(result.uncertain)}"
        )

        if mapper.needs_confirmation(result):
            print("  Manual NIC confirmation required.")

    else:
        print("  NIC mapping failed.")

    return result


# ---------------------------------------------------------
# STEP 9
# ---------------------------------------------------------

def step9_request_nic_confirmation(
    nic_result: Any,
) -> bool:
    """Request explicit user confirmation of NIC recommendations."""

    print_step("9", "NIC confirmation")

    if not nic_result.success:
        print("  NIC mapping failed.")
        print("  NIC confirmation cannot be completed.")
        return False

    if nic_result.primary:
        print("\n  Primary NIC recommendation:")
        print(
            f"  {nic_result.primary.code} - "
            f"{nic_result.primary.description}"
        )

    if nic_result.additional:
        print("\n  Additional NIC recommendations:")

        for nic in nic_result.additional:
            print(
                f"  {nic.code} - {nic.description}"
            )

    if nic_result.uncertain:
        print(
            f"\n  Uncertain classifications: "
            f"{len(nic_result.uncertain)}"
        )

        for uncertain in nic_result.uncertain:
            print(f"  - {mask_text(str(uncertain))}")

    print(
        "\n  Please review the NIC recommendations "
        "before continuing."
    )

    try:
        answer = input(
            "Have you reviewed and confirmed these NIC recommendations? "
            "(yes/no): "
        ).strip().casefold()

    except EOFError:
        print("  NIC confirmation was not received.")
        return False

    if answer not in {"yes", "y"}:
        print("  NIC confirmation not provided.")
        return False

    print("  NIC recommendations acknowledged by user.")

    return True


# ---------------------------------------------------------
# STEP 10
# ---------------------------------------------------------

def step10_generate_validation_report(
    validation: Any,
    report_gen: ReportGenerator,
) -> Any:
    """Generate validation report."""

    print_step("10", "Generate validation report")

    report = (
        validation.get("validator")
        if isinstance(validation, dict)
        else validation
    )

    rules = (
        validation.get("business_rules", [])
        if isinstance(validation, dict)
        else []
    )

    validation_report = {
        "summary": report.summary if report else {},
        "missing_mandatory": (
            report.missing_mandatory if report else []
        ),
        "fields": (
            [field.to_dict() for field in report.fields]
            if report
            else []
        ),
        "business_rules": [
            violation.to_dict()
            for violation in rules
        ],
    }

    report_gen.generate_validation_report(
        validation_report
    )

    print("  Validation report generated.")

    return validation_report


# ---------------------------------------------------------
# STEP 11
# ---------------------------------------------------------

def step11_pause_if_missing(
    missing_info: dict[str, Any],
) -> bool:
    """Pause if mandatory information is missing."""

    print_step("11", "Check mandatory information")

    missing = missing_info.get("missing_mandatory", [])

    if missing:
        print(
            f"  PAUSED: {len(missing)} mandatory fields missing."
        )

        print(
            "  Update input/business_data.txt and rerun."
        )

        return True

    print("  No missing mandatory fields.")

    return False


# ---------------------------------------------------------
# STEP 12
# ---------------------------------------------------------

def step12_launch_playwright() -> BrowserManager:
    """Launch browser and install the submission safety guard."""

    print_step("12", "Launch Playwright browser")

    browser = BrowserManager(headless=False)

    try:
        if not browser.block_final_submit:
            raise RuntimeError(
                "SAFETY ERROR: Final submission blocking is disabled."
            )

        browser.launch()
        browser.new_context()

        page = browser.new_page()

        submit_guard = SubmitGuard()

        installed = submit_guard.install(page)

        if not installed or not submit_guard.is_installed():
            raise RuntimeError(
                "SAFETY ERROR: SubmitGuard installation failed."
            )

        if submit_guard.is_armed():
            raise RuntimeError(
                "SAFETY ERROR: Guard unexpectedly armed at startup."
            )

        browser.submit_guard = submit_guard

        print("  Chromium launched successfully.")
        print("  SubmitGuard installed and verified.")
        print("  Guard remains unarmed during manual verification.")

        return browser

    except Exception:
        browser.close()
        raise


# ---------------------------------------------------------
# STEP 13
# ---------------------------------------------------------

def step13_open_portal(
    browser: BrowserManager,
) -> None:
    """Open official Udyam portal."""

    print_step("13", "Open official Udyam portal")

    cfg = get_config()

    browser.navigate(cfg.udyam_portal_url)

    print("  Portal navigation completed.")


# ---------------------------------------------------------
# STEP 14
# ---------------------------------------------------------

def step14_navigate_workflow(
    browser: BrowserManager,
    inspector: PortalInspector,
) -> None:
    """Inspect the current portal page."""

    print_step("14", "Inspect registration workflow")

    homepage_info = inspector.inspect_homepage()

    print(
        f"  Registration links found: "
        f"{len(homepage_info.get('registration_links', []))}"
    )

    inspector.detect_form_fields()

    print("  Form field inspection completed.")


# ---------------------------------------------------------
# STEP 15
# ---------------------------------------------------------

def step15_fill_fields(
    browser: BrowserManager,
    inspector: PortalInspector,
    form_filler: FormFiller,
    data: dict[str, Any],
) -> Any:
    """Fill applicable non-sensitive fields."""

    print_step("15", "Fill applicable form fields")

    results = form_filler.fill_from_data(data)

    print(f"  Filled: {len(results.get('filled', {}))}")
    print(f"  Failed: {len(results.get('failed', {}))}")
    print(f"  Skipped: {len(results.get('skipped', {}))}")

    return results


# ---------------------------------------------------------
# STEP 16
# ---------------------------------------------------------

def step16_pause_manual_verification() -> None:
    """Require manual OTP/CAPTCHA verification."""

    print_step("16", "Manual verification checkpoint")

    print("=" * 55)
    print("MANUAL ACTION REQUIRED")
    print("1. Complete any Aadhaar verification yourself.")
    print("2. Enter OTP manually in the browser.")
    print("3. Complete CAPTCHA yourself if presented.")
    print("4. Confirm that manual verification is complete.")
    print("=" * 55)

    try:
        input(
            "Press ENTER after completing manual verification..."
        )

    except EOFError as exc:
        raise RuntimeError(
            "Manual verification was not acknowledged. "
            "Automation stopped."
        ) from exc

    print("  Manual verification checkpoint acknowledged.")


# ---------------------------------------------------------
# STEP 17
# ---------------------------------------------------------

def step17_resume_after_verification(
    browser: BrowserManager,
) -> None:
    """Resume after manual verification."""

    print_step("17", "Resume after manual verification")

    if not browser.is_loaded():
        raise RuntimeError(
            "Browser is not available after manual verification."
        )

    guard = getattr(browser, "submit_guard", None)

    if guard is None or not guard.is_installed():
        raise RuntimeError(
            "SAFETY ERROR: SubmitGuard is missing."
        )

    if guard.is_armed():
        raise RuntimeError(
            "SAFETY ERROR: Guard should remain unarmed "
            "during intermediate workflow steps."
        )

    print("  Browser session available.")
    print("  SubmitGuard remains installed and unarmed.")


# ---------------------------------------------------------
# STEP 18
# ---------------------------------------------------------

def step18_handle_dropdowns(
    browser: BrowserManager,
    dropdown_handler: DropdownHandler,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Handle permitted dropdowns and track selection results."""

    print_step("18", "Handle dropdowns")

    address = data.get("address") or {}
    enterprise = data.get("enterprise") or {}

    results: dict[str, Any] = {
        "success": True,
        "requested": [],
        "selected": [],
        "failed": [],
    }

    def record_selection(
        field_name: str,
        selection_result: bool,
    ) -> None:
        results["requested"].append(field_name)

        if selection_result is True:
            results["selected"].append(field_name)
            print(f"  {field_name}: selected")
        else:
            results["failed"].append(field_name)
            results["success"] = False
            print(f"  {field_name}: FAILED")

    def safely_select(
        field_name: str,
        selection_function: Any,
        value: Any,
    ) -> None:
        if value is None or not str(value).strip():
            return

        try:
            selection_result = selection_function(value)

            record_selection(
                field_name,
                selection_result is True,
            )

        except Exception as exc:
            record_selection(field_name, False)

            logger.error(
                "Dropdown selection failed for %s (%s)",
                field_name,
                type(exc).__name__,
            )

    safely_select(
        "State",
        dropdown_handler.select_state,
        address.get("state"),
    )

    district = address.get("district")

    if district is not None and str(district).strip():
        try:
            district_ready = (
                dropdown_handler.wait_for_dependent_dropdown(
                    "District",
                    timeout_ms=10000,
                )
            )

            if district_ready:
                safely_select(
                    "District",
                    dropdown_handler.select_district,
                    district,
                )
            else:
                record_selection("District", False)

        except Exception as exc:
            record_selection("District", False)

            logger.error(
                "District dropdown loading failed (%s)",
                type(exc).__name__,
            )

    safely_select(
        "Organisation type",
        dropdown_handler.select_organisation_type,
        enterprise.get("organisation_type"),
    )

    safely_select(
        "Major activity",
        dropdown_handler.select_major_activity,
        enterprise.get("major_activity"),
    )

    print("\n  Dropdown summary:")
    print(f"  Requested: {len(results['requested'])}")
    print(f"  Selected: {len(results['selected'])}")
    print(f"  Failed: {len(results['failed'])}")

    if results["failed"]:
        print(
            "\n  WARNING: One or more requested dropdown "
            "selections failed."
        )
    else:
        print("\n  All requested dropdowns were selected.")

    return results


# ---------------------------------------------------------
# STEP 19
# ---------------------------------------------------------

def step19_detect_errors(
    browser: BrowserManager,
    inspector: PortalInspector,
    error_handler: ErrorHandler,
    data: dict[str, Any] | None,
) -> list[Any]:
    """Detect portal validation errors."""

    print_step("19", "Detect validation errors")

    errors = error_handler.detect_errors()
    summary = error_handler.get_summary()

    print(f"  Errors detected: {summary['total']}")
    print(f"  Data-related: {summary['data_related']}")
    print(f"  Automation-related: {summary['automation_related']}")
    print(f"  Requires manual: {summary['requires_manual']}")

    for error in errors:
        safe_type = mask_text(str(error.error_type))
        safe_message = mask_text(str(error.message))

        print(
            f"  - [{safe_type}] {safe_message}"
        )

    return errors


# ---------------------------------------------------------
# STEP 20
# ---------------------------------------------------------

def step20_verify_information(
    review_verifier: ReviewVerifier,
    data: dict[str, Any],
) -> Any:
    """Verify entered information."""

    print_step("20", "Verify entered information")

    result = review_verifier.verify_against_data(data)

    print(f"  Fields matched: {result.fields_matched}")
    print(f"  Fields mismatched: {result.fields_mismatched}")
    print(f"  Fields not found: {result.fields_not_found}")
    print(f"  Verification successful: {result.success}")

    return result


# ---------------------------------------------------------
# STEP 21
# ---------------------------------------------------------

def step21_reach_final_review(
    browser: BrowserManager,
    review_verifier: ReviewVerifier,
) -> bool:
    """Check whether the current page appears to be a review stage."""

    print_step("21", "Check final review stage")

    reached = (
        review_verifier._is_review_stage(browser.page)
        if browser.page
        else False
    )

    submit_info = review_verifier.detect_submit_button()

    print(f"  Review stage detected: {reached}")
    print(
        f"  Possible submission control detected: "
        f"{submit_info['found']}"
    )

    print(
        "  Detection is informational and is not proof "
        "of submission prevention."
    )

    return reached


# ---------------------------------------------------------
# STEP 22
# ---------------------------------------------------------

def step22_stop_before_submit(
    browser: BrowserManager,
    review_verifier: ReviewVerifier,
) -> None:
    """Arm the safety guard and stop before final submission."""

    print_step("22", "Stop before final submission")

    if not browser.block_final_submit:
        raise RuntimeError(
            "SAFETY ERROR: Submission blocking is disabled."
        )

    guard = getattr(browser, "submit_guard", None)

    if guard is None:
        raise RuntimeError(
            "SAFETY ERROR: SubmitGuard object is missing."
        )

    if not guard.is_installed():
        raise RuntimeError(
            "SAFETY ERROR: SubmitGuard is not installed."
        )

    if not guard.is_armed():
        guard.arm()

    if not guard.is_armed():
        raise RuntimeError(
            "SAFETY ERROR: Could not verify active SubmitGuard."
        )

    verifier_confirmation = (
        review_verifier.confirm_no_submission()
    )

    if verifier_confirmation is not True:
        raise RuntimeError(
            "Could not confirm that the review verifier "
            "issued no submission action."
        )

    print("  SubmitGuard installed: YES")
    print("  SubmitGuard armed: YES")
    print("  Review verifier issued no Submit action.")
    print("  Automation is stopping before submission.")

    print(
        "  Note: Guard status does not prove that every "
        "possible browser submission path is blocked."
    )


# ---------------------------------------------------------
# STEP 23
# ---------------------------------------------------------

def step23_generate_execution_report(
    report_gen: ReportGenerator,
    status: str,
    steps: dict[str, Any],
    errors: list[Any],
    manual_actions: list[str],
    review_result: Any,
    browser: BrowserManager | None,
) -> None:
    """Generate execution report with observed application state."""

    print_step("23", "Generate execution report")

    final_review = {
        "verification_attempted": (
            review_result is not None
        ),
        "verification_passed": (
            getattr(review_result, "success", False)
        ),
        "reached_review_stage": (
            getattr(review_result, "reached_review_stage", False)
        ),
        "fields_matched": (
            getattr(review_result, "fields_matched", 0)
        ),
        "fields_mismatched": (
            getattr(review_result, "fields_mismatched", 0)
        ),
        "fields_not_found": (
            getattr(review_result, "fields_not_found", 0)
        ),
    } if review_result else {}

    guard = (
        getattr(browser, "submit_guard", None)
        if browser is not None
        else None
    )

    guard_installed = (
        guard.is_installed()
        if guard is not None
        else False
    )

    guard_armed = (
        guard.is_armed()
        if guard is not None and guard_installed
        else False
    )

    submission_safety = {
        "application_issued_final_submit_action": False,
        "registration_completion_confirmed": False,
        "safety_guard_installed": guard_installed,
        "safety_guard_armed": guard_armed,
        "automation_stopped_before_submission": True,
        "technical_submission_prevention_guaranteed": False,
    }

    report_gen.generate_execution_report(
        status=status,
        steps=steps,
        errors=[
            error.to_dict()
            if hasattr(error, "to_dict")
            else str(error)
            for error in errors
        ],
        manual_actions=manual_actions,
        final_review=final_review,
        submission_safety=submission_safety,
    )

    print("  Execution report generated.")


# ---------------------------------------------------------
# MAIN WORKFLOW
# ---------------------------------------------------------

def main() -> int:
    """Execute the Udyam automation workflow."""

    print("=" * 60)
    print("GERMIN8 ADVISORS - Udyam AI Automation System")
    print("=" * 60)

    print(f"Started: {timestamp()}")

    steps: dict[str, Any] = {}
    errors: list[Any] = []
    manual_actions: list[str] = []

    browser: BrowserManager | None = None
    report_gen: ReportGenerator | None = None
    review_result: Any = None

    try:

        # STEP 1
        cfg = step1_load_config()

        steps["config_loaded"] = True

        if not cfg.block_final_submit:
            raise RuntimeError(
                "SAFETY ERROR: BLOCK_FINAL_SUBMIT must be true."
            )

        # STEP 2
        text = step2_read_txt()

        steps["txt_read"] = True

        # STEP 3
        local_protected_data = step3_extract_non_sensitive(text)

        steps["non_sensitive_extracted"] = True

        # STEP 4
        extraction_result = step4_process_with_gemini(text)

        steps["ai_processed"] = extraction_result.success

        # STEP 5
        data = step5_generate_structured_json(
            extraction_result
        )

        steps["json_generated"] = bool(
            data and not data.get("error")
        )

        if not extraction_result.success:
            raise RuntimeError(
                "AI extraction failed. Workflow stopped."
            )

        # STEP 6
        validation = step6_validate_information(
            data,
            local_protected_data,
        )

        steps["validation_done"] = True

        # STEP 7
        missing_info = step7_identify_missing_invalid(
            validation
        )

        steps["missing_identified"] = True

        # STEP 8
        nic_result = step8_generate_nic_recommendations(data)

        steps["nic_generated"] = nic_result.success

        # STEP 9
        nic_confirmed = step9_request_nic_confirmation(
            nic_result
        )

        steps["nic_confirmation_requested"] = True
        steps["nic_confirmation_received"] = nic_confirmed

        if not nic_confirmed:
            print(
                "\nWorkflow cancelled: NIC recommendations "
                "were not confirmed."
            )

            report_gen = ReportGenerator()
            report_gen.generate_execution_report(
                status="cancelled",
                steps=steps,
                errors=errors,
                manual_actions=[
                    "Review NIC recommendations before restarting."
                ],
                final_review={},
                submission_safety={
                    "application_issued_final_submit_action": False,
                    "registration_completion_confirmed": False,
                    "safety_guard_installed": False,
                    "safety_guard_armed": False,
                    "automation_stopped_before_submission": True,
                    "technical_submission_prevention_guaranteed": False,
                },
            )

            print("Cancellation report generated.")
            return 0

        # STEP 10
        report_gen = ReportGenerator()

        step10_generate_validation_report(
            validation,
            report_gen,
        )

        steps["validation_report"] = True

        # STEP 11
        paused = step11_pause_if_missing(missing_info)

        steps["pause_if_missing"] = paused

        if paused:
            print(
                "\nAutomation paused because mandatory "
                "information is missing."
            )

            report_gen.generate_execution_report(
                status="paused",
                steps=steps,
                errors=errors,
                manual_actions=[
                    "Complete missing fields in business_data.txt"
                ],
                final_review={},
                submission_safety={
                    "application_issued_final_submit_action": False,
                    "registration_completion_confirmed": False,
                    "safety_guard_installed": False,
                    "safety_guard_armed": False,
                    "automation_stopped_before_submission": True,
                    "technical_submission_prevention_guaranteed": False,
                },
            )

            return 0

        # DRY RUN SAFETY CHECK
        import os

        dry_run = (
            os.getenv("DRY_RUN", "true").strip().lower()
            == "true"
        )

        if dry_run:
            print("\nDRY RUN MODE ENABLED")
            print("  Steps 12-22 will not be executed.")
            print("  No browser will be launched.")
            print("  No portal fields will be filled.")
            print("  No registration submission will occur.")

            report_gen = ReportGenerator()

            step23_generate_execution_report(
                report_gen=report_gen,
                status="dry_run_completed",
                steps=steps,
                errors=errors,
                manual_actions=manual_actions,
                review_result=None,
                browser=None,
            )

            steps["report_generated"] = True

            return 0

        # STEP 12
        browser = step12_launch_playwright()

        steps["browser_launched"] = True
        steps["safety_guard_installed"] = True

        try:

            # STEP 13
            step13_open_portal(browser)

            steps["portal_opened"] = True

            # STEP 14
            inspector = PortalInspector(browser.page)

            step14_navigate_workflow(
                browser,
                inspector,
            )

            steps["workflow_inspected"] = True

            # STEP 15
            form_filler = FormFiller(
                browser,
                inspector,
            )

            fill_results = step15_fill_fields(
                browser,
                inspector,
                form_filler,
                data,
            )

            steps["fields_filled"] = bool(
                fill_results.get("filled")
            )

            # STEP 16
            step16_pause_manual_verification()

            manual_actions.append(
                "Manual OTP/CAPTCHA verification acknowledged"
            )

            steps["manual_verification_acknowledged"] = True

            # STEP 17
            step17_resume_after_verification(browser)

            steps["resumed"] = True

            # STEP 18
            dropdown_handler = DropdownHandler(browser)

            dropdown_results = step18_handle_dropdowns(
                browser,
                dropdown_handler,
                data,
            )

            steps["dropdowns_handled"] = (
                dropdown_results["success"]
            )

            steps["dropdown_results"] = dropdown_results

            if not dropdown_results["success"]:
                raise RuntimeError(
                    "One or more requested dropdown selections failed. "
                    "Automation stopped."
                )

            # STEP 19
            error_handler = ErrorHandler(
                browser,
                inspector,
            )

            errors = step19_detect_errors(
                browser,
                inspector,
                error_handler,
                data,
            )

            steps["errors_detected"] = True

            # STEP 20
            review_verifier = ReviewVerifier(
                browser,
                form_filler,
            )

            review_result = step20_verify_information(
                review_verifier,
                data,
            )

            steps["verification_attempted"] = True
            steps["verification_done"] = (
                review_result.success
            )
            steps["verification_passed"] = (
                review_result.success
            )

            # STEP 21
            reached_review = step21_reach_final_review(
                browser,
                review_verifier,
            )

            steps["final_review_reached"] = reached_review

            # STEP 22
            step22_stop_before_submit(
                browser,
                review_verifier,
            )

            steps["stopped_before_submit"] = True
            steps["safety_guard_armed"] = True

            if not review_result.success:
                raise RuntimeError(
                    "Field verification failed. "
                    "Automation stopped before submission."
                )

            if not reached_review:
                raise RuntimeError(
                    "Review stage was not detected. "
                    "Automation stopped before submission."
                )

            # STEP 23
            step23_generate_execution_report(
                report_gen=report_gen,
                status="review_ready_stopped_before_submission",
                steps=steps,
                errors=errors,
                manual_actions=manual_actions,
                review_result=review_result,
                browser=browser,
            )

            steps["report_generated"] = True

        finally:
            print(
                "\nBrowser session ending. "
                "The application is stopping before submission."
            )

            browser.close()

        print("\n" + "=" * 60)
        print("Udyam AI Automation workflow finished.")
        print("Review checkpoint processing finished.")
        print("No registration completion is claimed.")
        print(f"Finished: {timestamp()}")
        print("=" * 60)

        return 0

    except Exception as exc:

        logger.error(
            "Fatal error during automation (%s)",
            type(exc).__name__,
        )

        print(
            f"\nFATAL ERROR: {type(exc).__name__}"
        )

        print("Automation stopped.")

        errors.append({
            "error_type": "fatal",
            "message": type(exc).__name__,
        })

        try:

            if report_gen is None:
                report_gen = ReportGenerator()

            step23_generate_execution_report(
                report_gen=report_gen,
                status="failed",
                steps=steps,
                errors=errors,
                manual_actions=manual_actions,
                review_result=review_result,
                browser=browser,
            )

        except Exception as report_error:

            logger.error(
                "Could not generate failure report (%s)",
                type(report_error).__name__,
            )

        return 1

    finally:

        if browser is not None:

            try:
                browser.close()

            except Exception as close_error:
                logger.error(
                    "Browser cleanup failed (%s)",
                    type(close_error).__name__,
                )


if __name__ == "__main__":
    setup_logging()
    raise SystemExit(main())
