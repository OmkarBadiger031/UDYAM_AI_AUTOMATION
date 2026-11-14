"""Error handler for the Udyam portal automation.

Detects validation errors, network errors, timeouts, and session issues.
Determines whether problems are data-related or automation-related.
Never retries OTP or registration operations blindly.
"""

from __future__ import annotations

from typing import Any

from automation.browser import BrowserManager
from automation.portal_inspector import PortalInspector
from utils.logger import get_logger
from utils.privacy import mask_text


logger = get_logger("error_handler")


class PortalError:
    """Represents a detected error on the portal."""

    def __init__(
        self,
        error_type: str,
        message: str,
        field: str | None = None,
        is_data_related: bool = True,
        is_retryable: bool = False,
        requires_manual: bool = False,
    ) -> None:
        # Sanitize text before storing it.
        self.error_type = mask_text(str(error_type))
        self.message = mask_text(str(message))
        self.field = mask_text(str(field)) if field else None

        self.is_data_related = is_data_related
        self.is_retryable = is_retryable
        self.requires_manual = requires_manual

    def to_dict(self) -> dict[str, Any]:
        """Return a privacy-safe dictionary representation."""

        return {
            "error_type": mask_text(self.error_type),
            "message": mask_text(self.message),
            "field": mask_text(self.field) if self.field else None,
            "is_data_related": self.is_data_related,
            "is_retryable": self.is_retryable,
            "requires_manual": self.requires_manual,
        }


class ErrorHandler:
    """Detects, classifies, and handles errors during portal automation."""

    def __init__(
        self,
        browser: BrowserManager,
        inspector: PortalInspector,
    ) -> None:
        self.browser = browser
        self.inspector = inspector

        self.errors: list[PortalError] = []
        self.resolved: list[PortalError] = []

    def detect_errors(self) -> list[PortalError]:
        """Scan the current page for validation errors and issues."""

        self.errors = []

        page = self.browser.page

        if not page:
            logger.warning(
                "Cannot detect errors: browser page is unavailable"
            )
            return self.errors

        # 1. Detect visible validation messages.
        try:
            error_messages = self.inspector.detect_validation_errors()

            for msg in error_messages:
                self.errors.append(
                    PortalError(
                        error_type="validation_message",
                        message=str(msg),
                        is_data_related=True,
                        is_retryable=False,
                        requires_manual=True,
                    )
                )

        except Exception:
            logger.exception("Failed to inspect validation messages")

        # 2. Check for page load issues.
        if self._page_not_loaded(page):
            self.errors.append(
                PortalError(
                    error_type="page_load",
                    message="Page did not load properly",
                    is_data_related=False,
                    is_retryable=True,
                    requires_manual=False,
                )
            )

        # 3. Check for session expiration.
        if self._session_expired(page):
            self.errors.append(
                PortalError(
                    error_type="session_expired",
                    message="Session may have expired",
                    is_data_related=False,
                    is_retryable=False,
                    requires_manual=True,
                )
            )

        # 4. Check required fields that are empty.
        self._check_required_empty(page)

        logger.info("Detected %d errors on page", len(self.errors))

        return self.errors

    def classify_error(self, error: PortalError) -> str:
        """Classify an error as data-related, automation-related, or manual."""

        if error.requires_manual:
            return "manual_intervention"

        if error.is_data_related:
            return "data_related"

        return "automation_related"

    def attempt_resolution(
        self,
        error: PortalError,
        data: dict[str, Any] | None = None,
    ) -> bool:
        """Attempt a safe resolution. Returns True only if resolved."""

        error_type = error.error_type

        if error_type == "page_load":
            return self._resolve_page_load()

        if error_type == "session_expired":
            logger.warning(
                "Session issue requires manual re-authentication"
            )
            return False

        if error_type in (
            "validation_message",
            "required_field_empty",
        ):
            return self._resolve_validation(error, data)

        logger.warning(
            "No resolution strategy for error type: %s",
            error_type,
        )

        return False

    def _resolve_page_load(self) -> bool:
        """Attempt to reload the page after a page-load issue."""

        page = self.browser.page

        if not page:
            logger.warning(
                "Cannot reload: browser page is unavailable"
            )
            return False

        try:
            page.reload(wait_until="domcontentloaded")

            logger.info("Page reload completed")

            return True

        except Exception:
            logger.exception("Page reload failed")
            return False

    def _resolve_validation(
        self,
        error: PortalError,
        data: dict[str, Any] | None,
    ) -> bool:
        """Keep validation errors for manual review.

        The system must not automatically change user-provided values.
        """

        logger.info(
            "Validation error requires manual review: "
            "type=%s, field=%s, data_related=%s",
            error.error_type,
            error.field,
            error.is_data_related,
        )

        return False

    def _page_not_loaded(self, page: Any) -> bool:
        """Check whether the page appears not to have loaded."""

        try:
            title = page.title()

            return not title or not title.strip()

        except Exception:
            logger.warning("Unable to read page title")
            return True

    def _session_expired(self, page: Any) -> bool:
        """Check for common session-expiration indicators."""

        try:
            url = str(page.url).lower()

            body_text = (
                page.locator("body").inner_text() or ""
            ).lower()

            indicators = [
                "session expired",
                "login again",
                "please login",
                "invalid session",
            ]

            body_indicates_expiry = any(
                indicator in body_text
                for indicator in indicators
            )

            url_indicates_login = (
                "/login" in url
                or "login.aspx" in url
            )

            return body_indicates_expiry or url_indicates_login

        except Exception:
            logger.warning("Unable to check session status")
            return False

    def _check_required_empty(self, page: Any) -> None:
        """Detect empty required input, select, and textarea fields."""

        try:
            required_fields = page.locator(
                "input[required], "
                "select[required], "
                "textarea[required]"
            ).all()

            for element in required_fields:
                try:
                    value = element.input_value() or ""

                    if not value.strip():
                        label = self._get_field_label(element)

                        self.errors.append(
                            PortalError(
                                error_type="required_field_empty",
                                message=f"Required field empty: {label}",
                                field=label,
                                is_data_related=True,
                                is_retryable=False,
                                requires_manual=True,
                            )
                        )

                except Exception:
                    continue

        except Exception:
            logger.exception("Failed to inspect required fields")

    def _get_field_label(self, element: Any) -> str:
        """Get a field label without exposing its entered value."""

        try:
            element_id = element.get_attribute("id")

            if element_id:
                escaped_id = (
                    element_id
                    .replace("\\", "\\\\")
                    .replace("'", "\\'")
                )

                label_locator = self.browser.page.locator(
                    f"label[for='{escaped_id}']"
                ).first

                if label_locator.count() > 0:
                    label_text = label_locator.inner_text() or ""

                    return mask_text(label_text.strip())

        except Exception:
            logger.debug("Could not retrieve field label")

        return "unknown_field"

    def get_summary(self) -> dict[str, Any]:
        """Return a privacy-safe summary of detected errors."""

        resolved_errors = getattr(self, "resolved", [])

        return {
            "total": len(self.errors),
            "resolved": len(resolved_errors),
            "data_related": sum(
                1
                for error in self.errors
                if error.is_data_related
            ),
            "automation_related": sum(
                1
                for error in self.errors
                if not error.is_data_related
            ),
            "requires_manual": sum(
                1
                for error in self.errors
                if error.requires_manual
            ),
            "errors": [
                error.to_dict()
                for error in self.errors
            ],
        }