"""Review verifier.

Verifies only fields successfully filled by FormFiller.

Never clicks the final Submit button and never claims that
submission is technically blocked.
"""

from __future__ import annotations

from typing import Any

from automation.browser import BrowserManager
from automation.form_filler import FormFiller
from utils.logger import get_logger

logger = get_logger("review_verifier")


class ReviewVerificationResult:
    """Result of the final review verification."""

    def __init__(self) -> None:
        self.reached_review_stage: bool = False
        self.fields_matched: int = 0
        self.fields_mismatched: int = 0
        self.fields_not_found: int = 0

        self.incomplete_fields: list[str] = []
        self.mismatched_fields: list[str] = []

        # The verifier itself never submits.
        self.safe_stop: bool = True

        # Detection is not technical blocking.
        self.submit_blocked: bool = False

        self.details: dict[str, str] = {}
        self.success: bool = False


class ReviewVerifier:
    """Verifies successfully filled fields and detects review stage."""

    def __init__(
        self,
        browser: BrowserManager,
        form_filler: FormFiller,
    ):
        self.browser = browser
        self.form_filler = form_filler

    def verify_against_data(
        self,
        data: dict[str, Any],
        expected_fields: list[str] | None = None,
    ) -> ReviewVerificationResult:
        """Verify only fields previously filled successfully."""

        result = ReviewVerificationResult()
        page = self.browser.page

        if not page:
            logger.warning(
                "Review verification skipped: no browser page."
            )
            return result

        result.reached_review_stage = self._is_review_stage(page)

        logger.info(
            "Review stage reached: %s",
            result.reached_review_stage,
        )

        # Only fields successfully filled by FormFiller are eligible.
        filled_fields = self.form_filler.filled_fields

        if expected_fields is not None:
            allowed_fields = set(expected_fields)
            filled_fields = {
                key: value
                for key, value in filled_fields.items()
                if key in allowed_fields
            }

        for field_key, expected in filled_fields.items():

            if expected is None or str(expected).strip() == "":
                continue

            try:
                # Uses the same confirmed mapping and safety checks
                # as the original filling operation.
                element, reason = self.form_filler._resolve_field(
                    field_key
                )

                if element is None:
                    result.fields_not_found += 1
                    result.incomplete_fields.append(field_key)
                    result.details[field_key] = reason
                    continue

                actual = element.input_value() or ""

                if (
                    str(expected).strip().casefold()
                    == actual.strip().casefold()
                ):
                    result.fields_matched += 1
                    result.details[field_key] = "matched"

                else:
                    result.fields_mismatched += 1
                    result.mismatched_fields.append(field_key)
                    result.details[field_key] = "mismatched"

            except Exception as exc:
                result.fields_not_found += 1
                result.incomplete_fields.append(field_key)
                result.details[field_key] = "verification_error"

                logger.warning(
                    "Review verification failed for %s (%s)",
                    field_key,
                    type(exc).__name__,
                )

        # This verifier never clicks Submit.
        result.safe_stop = True
        result.submit_blocked = False

        # An empty field set must never count as successful verification.
        result.success = (
            result.reached_review_stage
            and result.fields_matched > 0
            and result.fields_mismatched == 0
            and result.fields_not_found == 0
        )

        logger.info(
            "Review verification: %d matched, %d mismatched, "
            "%d not found, review_reached=%s, success=%s",
            result.fields_matched,
            result.fields_mismatched,
            result.fields_not_found,
            result.reached_review_stage,
            result.success,
        )

        return result

    def _is_review_stage(self, page: Any) -> bool:
        """Determine whether the current page appears to be a review stage."""

        try:
            url = (page.url or "").lower()
            title = (page.title() or "").lower()

            body_text = (
                page.locator("body").inner_text() or ""
            ).lower()

            url_indicators = (
                "review",
                "summary",
                "preview",
            )

            if any(indicator in url for indicator in url_indicators):
                return True

            title_indicators = (
                "application review",
                "application summary",
                "review application",
                "review your application",
                "application preview",
            )

            if any(indicator in title for indicator in title_indicators):
                return True

            body_indicators = (
                "review your application details",
                "review your application information",
                "application summary",
                "please review your details",
                "verify all details before final submission",
            )

            return any(
                indicator in body_text
                for indicator in body_indicators
            )

        except Exception:
            logger.warning(
                "Unable to determine the current review stage."
            )
            return False

    def detect_submit_button(self) -> dict[str, Any]:
        """Detect a possible Submit button without clicking it."""

        page = self.browser.page

        info = {
            "found": False,
            "blocked": False,
            "button_text": "",
        }

        if not page:
            return info

        try:
            buttons = page.locator(
                "button, input[type='submit']"
            ).all()

            for button in buttons:
                try:
                    text = (
                        button.inner_text()
                        or button.get_attribute("value")
                        or ""
                    ).strip()

                    normalized = text.casefold()

                    if any(
                        keyword in normalized
                        for keyword in (
                            "submit",
                            "final otp",
                            "register",
                        )
                    ):
                        info["found"] = True

                        # Do not expose arbitrary page text.
                        info["button_text"] = "Possible submission control"

                        # Detection does not mean the button is blocked.
                        info["blocked"] = False

                        logger.info(
                            "Possible submission control detected. "
                            "No click was performed."
                        )

                        return info

                except Exception:
                    continue

        except Exception:
            logger.warning(
                "Submit button detection failed."
            )

        return info

    def confirm_no_submission(self) -> bool:
        """Confirm that this verifier issued no Submit action."""

        logger.info(
            "Pre-submission stop confirmed: "
            "the review verifier did not click Submit."
        )

        return True