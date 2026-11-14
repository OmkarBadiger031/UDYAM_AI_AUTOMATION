"""Portal inspector.

Inspects the Udyam registration portal to identify form fields,
selectors, and element types before filling.
"""

from __future__ import annotations

from typing import Any

from utils.logger import get_logger

logger = get_logger("portal_inspector")

# Official Udyam portal URLs
UDYAM_HOME_URL = "https://udyamregistration.gov.in/"
UDYAM_REGISTRATION_URL = (
    "https://udyamregistration.gov.in/UdyamRegistration.aspx"
)

# Field categories observed in the Udyam registration form
PORTAL_SCREENS = [
    "Aadhaar Verification",
    "PAN Verification",
    "Basic Details",
    "Official Address",
    "Plant/Unit Details",
    "Other Details",
]


class PortalInspector:
    """Inspects the Udyam portal to map form fields to data."""

    def __init__(self, page: Any):
        self.page = page
        self.discovered_fields: dict[str, Any] = {}
        self.form_selectors: dict[str, str] = {}

    def inspect_homepage(self) -> dict[str, Any]:
        """Inspect the portal homepage to find registration entry points."""

        info: dict[str, Any] = {
            "url": self.page.url,
            "title": self.page.title(),
            "registration_links": [],
        }

        try:
            links = self.page.locator("a").all()

            for link in links:
                try:
                    text = (link.inner_text() or "").strip()
                    href = link.get_attribute("href") or ""

                    if any(
                        keyword in text.lower()
                        for keyword in [
                            "registration",
                            "udyam",
                            "new entrepreneur",
                            "msme",
                        ]
                    ):
                        info["registration_links"].append({
                            "text": text,
                            "href": href,
                        })

                except Exception:
                    continue

        except Exception as exc:
            logger.warning("Homepage inspection failed (%s)", type(exc).__name__)

        logger.info(
            "Homepage inspected: %d registration links found",
            len(info["registration_links"]),
        )

        return info

    def _is_usable(self, element: Any) -> bool:
        """Return True only if an element is visible and enabled."""

        try:
            return element.is_visible() and element.is_enabled()
        except Exception:
            return False

    def detect_form_fields(self) -> dict[str, Any]:
        """Detect visible and enabled form fields on the current page."""

        fields: dict[str, Any] = {
            "text_inputs": [],
            "textareas": [],
            "dropdowns": [],
            "radio_buttons": [],
            "checkboxes": [],
            "buttons": [],
        }

        if not self.page:
            return fields

        try:
            # ---------------------------------
            # Text inputs
            # ---------------------------------

            inputs = self.page.locator(
                "input[type='text'], "
                "input[type='email'], "
                "input[type='tel'], "
                "input[type='number'], "
                "input[type='date'], "
                "input[type='month'], "
                "input[type='url'], "
                "input[type='search']"
            ).all()

            for inp in inputs:
                try:
                    if not self._is_usable(inp):
                        continue

                    fields["text_inputs"].append({
                        "name": inp.get_attribute("name") or "",
                        "id": inp.get_attribute("id") or "",
                        "type": inp.get_attribute("type") or "",
                        "label": self._find_label(inp) or "",
                        "placeholder": (
                            inp.get_attribute("placeholder") or ""
                        ),
                    })

                except Exception:
                    continue

            # ---------------------------------
            # Textareas
            # ---------------------------------

            textareas = self.page.locator("textarea").all()

            for textarea in textareas:
                try:
                    if not self._is_usable(textarea):
                        continue

                    fields["textareas"].append({
                        "name": textarea.get_attribute("name") or "",
                        "id": textarea.get_attribute("id") or "",
                        "label": self._find_label(textarea) or "",
                        "placeholder": (
                            textarea.get_attribute("placeholder") or ""
                        ),
                    })

                except Exception:
                    continue

            # ---------------------------------
            # Dropdowns
            # ---------------------------------

            selects = self.page.locator("select").all()

            for sel in selects:
                try:
                    if not self._is_usable(sel):
                        continue

                    options = sel.locator("option").all()

                    fields["dropdowns"].append({
                        "name": sel.get_attribute("name") or "",
                        "id": sel.get_attribute("id") or "",
                        "label": self._find_label(sel) or "",
                        "option_count": len(options),
                    })

                except Exception:
                    continue

            # ---------------------------------
            # Radio buttons
            # ---------------------------------

            radios = self.page.locator(
                "input[type='radio']"
            ).all()

            for radio in radios:
                try:
                    if not self._is_usable(radio):
                        continue

                    fields["radio_buttons"].append({
                        "name": radio.get_attribute("name") or "",
                        "id": radio.get_attribute("id") or "",
                        "value": radio.get_attribute("value") or "",
                        "label": self._find_label(radio) or "",
                    })

                except Exception:
                    continue

            # ---------------------------------
            # Checkboxes
            # ---------------------------------

            checkboxes = self.page.locator(
                "input[type='checkbox']"
            ).all()

            for checkbox in checkboxes:
                try:
                    if not self._is_usable(checkbox):
                        continue

                    fields["checkboxes"].append({
                        "name": checkbox.get_attribute("name") or "",
                        "id": checkbox.get_attribute("id") or "",
                        "label": self._find_label(checkbox) or "",
                    })

                except Exception:
                    continue

            # ---------------------------------
            # Buttons
            # ---------------------------------

            buttons = self.page.locator(
                "button, input[type='submit'], input[type='button']"
            ).all()

            for button in buttons:
                try:
                    if not self._is_usable(button):
                        continue

                    fields["buttons"].append({
                        "text": (
                            button.inner_text()
                            or button.get_attribute("value")
                            or ""
                        ).strip(),
                        "id": button.get_attribute("id") or "",
                        "type": (
                            button.get_attribute("type") or "button"
                        ),
                    })

                except Exception:
                    continue

        except Exception as exc:
            logger.warning("Field detection failed (%s)", type(exc).__name__)

        # Save detected fields
        self.discovered_fields = fields

        logger.info(
            "Form fields detected: "
            "%d text inputs, "
            "%d textareas, "
            "%d dropdowns, "
            "%d radios, "
            "%d checkboxes, "
            "%d buttons",
            len(fields["text_inputs"]),
            len(fields["textareas"]),
            len(fields["dropdowns"]),
            len(fields["radio_buttons"]),
            len(fields["checkboxes"]),
            len(fields["buttons"]),
        )

        return fields

    def _find_label(self, element: Any) -> str | None:
        """Find the label text associated with an element."""

        try:
            element_id = element.get_attribute("id")

            if element_id:
                label = self.page.locator(
                    f"label[for='{element_id}']"
                )

                if label.count() > 0:
                    return label.first.inner_text().strip()

        except Exception:
            pass

        return None

    def find_field_by_label(
        self,
        label_text: str,
    ) -> Any | None:
        """Find a form field by its associated label text."""

        if not self.page:
            return None

        try:
            labels = self.page.locator(
                f"label:has-text('{label_text}')"
            ).all()

            for label in labels:
                for_attr = label.get_attribute("for")

                if for_attr:
                    element = self.page.locator(f"#{for_attr}")

                    if element.count() > 0:
                        return element.first

            return self.page.get_by_label(
                label_text,
                exact=False,
            ).first

        except Exception:
            return None

    def detect_validation_errors(self) -> list[str]:
        """Detect visible validation error messages on the page."""

        errors: list[str] = []

        if not self.page:
            return errors

        try:
            error_selectors = [
                ".error",
                ".field-validation-error",
                ".text-danger",
                "[class*='error']",
                ".validation-message",
                ".alert-danger",
            ]

            for selector in error_selectors:
                elements = self.page.locator(selector).all()

                for element in elements:
                    try:
                        if not element.is_visible():
                            continue

                        text = (element.inner_text() or "").strip()

                        if text and text not in errors:
                            errors.append(text)

                    except Exception:
                        continue

        except Exception as exc:
            logger.warning(
                "Error detection failed (%s)",
                type(exc).__name__,
            )

        return errors

    def get_page_summary(self) -> dict[str, Any]:
        """Return a summary of the current page state."""

        return {
            "url": self.page.url if self.page else "",
            "title": self.page.title() if self.page else "",
            "fields": self.discovered_fields,
        }