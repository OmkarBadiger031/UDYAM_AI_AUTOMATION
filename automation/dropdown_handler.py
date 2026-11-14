"""Safe dropdown and conditional field handler."""

from __future__ import annotations

from typing import Any

from automation.browser import BrowserManager
from utils.logger import get_logger

logger = get_logger("dropdown_handler")


class DropdownHandler:
    """Handles safe dropdown selection and dependent fields."""

    def __init__(self, browser: BrowserManager):
        self.browser = browser
        self.selections: dict[str, str] = {}

    # ---------------------------------------------------------
    # SELECT DROPDOWN
    # ---------------------------------------------------------

    def select_by_label(
        self,
        field_label: str,
        option_text: str,
    ) -> bool:
        """Select an exact, unique option and verify the result."""

        if not isinstance(option_text, str) or not option_text.strip():
            logger.warning("Invalid dropdown option: %s", field_label)
            return False

        page = self.browser.page

        if not page:
            logger.error("No browser page available")
            return False

        element = self._find_dropdown(field_label)

        if not element:
            logger.warning(
                "Dropdown missing or ambiguous: %s",
                field_label,
            )
            return False

        try:
            options = element.locator("option").all()
            matches: list[tuple[str, str]] = []

            for option in options:
                try:
                    text = (option.inner_text() or "").strip()
                    value = option.get_attribute("value")

                    if (
                        text.casefold() == option_text.strip().casefold()
                        and value is not None
                        and value.strip() != ""
                    ):
                        matches.append((text, value))

                except Exception:
                    continue

            # Require exactly one valid match.
            if len(matches) != 1:
                logger.warning(
                    "Exact option missing or ambiguous: %s",
                    field_label,
                )
                return False

            matched_text, matched_value = matches[0]

            # Select the exact option value.
            element.select_option(value=matched_value)

            # Verify the actual selection.
            if not self.verify_selection(
                field_label,
                matched_text,
            ):
                logger.warning(
                    "Selection verification failed: %s",
                    field_label,
                )
                return False

            self.selections[field_label] = matched_text

            logger.info(
                "Dropdown selection verified: %s",
                field_label,
            )

            return True

        except Exception as exc:
            logger.error(
                "Dropdown selection failed for %s (%s)",
                field_label,
                type(exc).__name__,
            )
            return False

    # ---------------------------------------------------------
    # FIELD-SPECIFIC METHODS
    # ---------------------------------------------------------

    def select_state(self, state_name: str) -> bool:
        return self.select_by_label("State", state_name)

    def select_district(self, district_name: str) -> bool:
        return self.select_by_label("District", district_name)

    def select_organisation_type(self, org_type: str) -> bool:
        return self.select_by_label(
            "Organisation Type",
            org_type,
        )

    def select_major_activity(self, activity: str) -> bool:
        return self.select_by_label(
            "Major Activity",
            activity,
        )

    # ---------------------------------------------------------
    # WAIT FOR DEPENDENT DROPDOWN
    # ---------------------------------------------------------

    def wait_for_dependent_dropdown(
        self,
        field_label: str,
        timeout_ms: int = 10000,
    ) -> bool:
        """Wait until a dependent dropdown receives options."""

        page = self.browser.page

        if not page:
            return False

        try:
            element = self._find_dropdown(field_label)

            if not element:
                logger.warning(
                    "Dependent dropdown missing or ambiguous: %s",
                    field_label,
                )
                return False

            handle = element.element_handle()

            if not handle:
                return False

            page.wait_for_function(
                """
                element => (
                    element &&
                    element.tagName === "SELECT" &&
                    element.options &&
                    element.options.length > 1
                )
                """,
                arg=handle,
                timeout=timeout_ms,
            )

            return True

        except Exception as exc:
            logger.warning(
                "Dependent dropdown wait failed for %s (%s)",
                field_label,
                type(exc).__name__,
            )
            return False

    # ---------------------------------------------------------
    # VERIFY SELECTION
    # ---------------------------------------------------------

    def verify_selection(
        self,
        field_label: str,
        expected: str,
    ) -> bool:
        """Verify the exact selected option text or value."""

        page = self.browser.page

        if not page:
            return False

        try:
            element = self._find_dropdown(field_label)

            if not element:
                return False

            selected = element.locator("option:checked")

            if selected.count() != 1:
                return False

            selected_option = selected.first

            selected_text = (
                selected_option.inner_text() or ""
            ).strip()

            selected_value = (
                selected_option.get_attribute("value") or ""
            ).strip()

            expected = expected.strip()

            matched = (
                selected_text.casefold() == expected.casefold()
                or selected_value.casefold() == expected.casefold()
            )

            if matched:
                logger.info(
                    "Dropdown selection verified: %s",
                    field_label,
                )
                return True

            logger.warning(
                "Dropdown selection mismatch: %s",
                field_label,
            )

            return False

        except Exception as exc:
            logger.error(
                "Selection verification failed for %s (%s)",
                field_label,
                type(exc).__name__,
            )
            return False

    # ---------------------------------------------------------
    # GET AVAILABLE OPTIONS
    # ---------------------------------------------------------

    def get_available_options(
        self,
        field_label: str,
    ) -> list[str]:
        """Return available options from a unique dropdown."""

        element = self._find_dropdown(field_label)

        if not element:
            return []

        try:
            options = element.locator("option").all()
            available: list[str] = []

            for option in options:
                text = (option.inner_text() or "").strip()

                if text:
                    available.append(text)

            return available

        except Exception as exc:
            logger.warning(
                "Could not read dropdown options for %s (%s)",
                field_label,
                type(exc).__name__,
            )
            return []

    # ---------------------------------------------------------
    # FIND DROPDOWN
    # ---------------------------------------------------------

    def _find_dropdown(
        self,
        field_label: str,
    ) -> Any | None:
        """Find exactly one visible and enabled SELECT element."""

        page = self.browser.page

        if not page:
            return None

        try:
            # First attempt: accessible label.
            labelled = page.get_by_label(
                field_label,
                exact=True,
            )

            count = labelled.count()

            if count > 1:
                return None

            if count == 1:
                element = labelled.first

                if element.evaluate("(el) => el.tagName") != "SELECT":
                    return None

                if not element.is_visible():
                    return None

                if not element.is_enabled():
                    return None

                return element

            # Second attempt: find an exact matching HTML label.
            labels = page.locator("label").all()
            matching_labels = []

            for label in labels:
                try:
                    text = " ".join(
                        (label.inner_text() or "").split()
                    )

                    if text.casefold() == field_label.casefold():
                        matching_labels.append(label)

                except Exception:
                    continue

            if len(matching_labels) != 1:
                return None

            label = matching_labels[0]
            for_attr = label.get_attribute("for")

            if for_attr:
                matching_selects = []

                for select in page.locator("select").all():
                    if select.get_attribute("id") == for_attr:
                        matching_selects.append(select)

                if len(matching_selects) != 1:
                    return None

                element = matching_selects[0]

            else:
                nested = label.locator("select")

                if nested.count() != 1:
                    return None

                element = nested.first

            if not element.is_visible():
                return None

            if not element.is_enabled():
                return None

            return element

        except Exception as exc:
            logger.warning(
                "Could not resolve dropdown %s (%s)",
                field_label,
                type(exc).__name__,
            )
            return None

    # ---------------------------------------------------------
    # CONDITIONAL FIELD VISIBILITY
    # ---------------------------------------------------------

    def handle_conditional_visibility(
        self,
        condition_field: str,
        condition_value: str,
        target_field: str,
    ) -> bool:
        """Select a condition and wait for its target field."""

        page = self.browser.page

        if not page:
            return False

        try:
            # Select the condition first.
            if not self.select_by_label(
                condition_field,
                condition_value,
            ):
                return False

            # Find the target field by its accessible label.
            target = page.get_by_label(
                target_field,
                exact=True,
            )

            if target.count() != 1:
                logger.warning(
                    "Conditional target missing or ambiguous: %s",
                    target_field,
                )
                return False

            target.wait_for(
                state="visible",
                timeout=10000,
            )

            if not target.is_enabled():
                return False

            logger.info(
                "Conditional field became visible: %s",
                target_field,
            )

            return True

        except Exception as exc:
            logger.error(
                "Conditional handling failed (%s)",
                type(exc).__name__,
            )
            return False