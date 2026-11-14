"""Safe Udyam form filler.

Uses only explicitly confirmed portal field mappings.
Rejects missing, ambiguous, hidden, disabled and read-only fields.
Never clicks the final Submit button.
"""

from __future__ import annotations

from typing import Any

from automation.browser import BrowserManager
from automation.portal_inspector import PortalInspector
from automation.field_mappings import CONFIRMED_FIELD_MAPPINGS
from config import get_config
from utils.logger import get_logger

logger = get_logger("form_filler")


class FormFiller:
    """Fills only explicitly mapped and verified form fields."""

    ALLOWED_TYPES = {
        "text",
        "email",
        "tel",
        "number",
        "date",
        "month",
        "url",
        "search",
    }

    def __init__(
        self,
        browser: BrowserManager,
        inspector: PortalInspector,
        field_mappings: dict[str, dict[str, str]] | None = None,
    ):
        self.browser = browser
        self.inspector = inspector
        self.cfg = get_config()

        self.field_mappings = (
            field_mappings
            if field_mappings is not None
            else CONFIRMED_FIELD_MAPPINGS
        )

        # Values remain in memory only for verification.
        # Never include them in logs or result dictionaries.
        self.filled_fields: dict[str, str] = {}
        self.failed_fields: dict[str, str] = {}

    def fill_from_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Fill applicable fields using confirmed mappings."""

        results: dict[str, Any] = {
            "filled": {},
            "failed": {},
            "skipped": {},
            "verification": {},
        }

        if not self.browser.page:
            raise RuntimeError("No browser page available")

        # Inspect the page, but do not infer mappings from its fields.
        self.inspector.detect_form_fields()

        fillers = [
            self._fill_entrepreneur,
            self._fill_enterprise,
            self._fill_address,
            self._fill_plant,
            self._fill_bank,
            self._fill_financial,
            self._fill_employees,
            self._fill_nic,
            self._fill_optional_registrations,
        ]

        for filler in fillers:
            try:
                filler(data, {}, results)
            except Exception as exc:
                logger.error(
                    "Filler %s failed (%s)",
                    filler.__name__,
                    type(exc).__name__,
                )
                results["skipped"][filler.__name__] = (
                    "Section could not be processed safely"
                )

        results["verification"] = self.verify_all(data)

        logger.info(
            "Form filling complete: %d filled, %d failed, %d skipped",
            len(results["filled"]),
            len(results["failed"]),
            len(results["skipped"]),
        )

        return results

    def _fill_entrepreneur(self, data: dict, fields: dict, results: dict) -> None:
        ent = data.get("entrepreneur", {})
        self._fill_mappings(
            {
                "entrepreneur.name": ent.get("name"),
                "entrepreneur.mobile": ent.get("mobile"),
                "entrepreneur.email": ent.get("email"),
            },
            results,
        )

    def _fill_enterprise(self, data: dict, fields: dict, results: dict) -> None:
        ent = data.get("enterprise", {})
        self._fill_mappings(
            {
                "enterprise.name": ent.get("name"),
                "enterprise.business_activity": ent.get("business_activity"),
                "enterprise.date_of_commencement": ent.get(
                    "date_of_commencement"
                ),
            },
            results,
        )

    def _fill_address(self, data: dict, fields: dict, results: dict) -> None:
        addr = data.get("address", {})
        self._fill_mappings(
            {
                "address.office_address": addr.get("office_address"),
                "address.city": addr.get("city"),
                "address.district": addr.get("district"),
                "address.state": addr.get("state"),
                "address.pin_code": addr.get("pin_code"),
            },
            results,
        )

    def _fill_plant(self, data: dict, fields: dict, results: dict) -> None:
        plant = data.get("plant", {})
        self._fill_mappings(
            {
                "plant.plant_name": plant.get("plant_name"),
                "plant.plant_address": plant.get("plant_address"),
                "plant.plant_pin": plant.get("plant_pin"),
            },
            results,
        )

    def _fill_bank(self, data: dict, fields: dict, results: dict) -> None:
        bank = data.get("bank", {})

        self._fill_mappings(
            {"bank.bank_name": bank.get("bank_name")},
            results,
        )

        if bank.get("ifsc_code"):
            results["skipped"]["bank.ifsc_code"] = (
                "Manual entry and verification required"
            )

        if bank.get("bank_account_number"):
            results["skipped"]["bank.bank_account_number"] = (
                "Manual entry and verification required"
            )

    def _fill_financial(self, data: dict, fields: dict, results: dict) -> None:
        fin = data.get("financial", {})

        self._fill_mappings(
            {
                "financial.investment": fin.get("investment"),
                "financial.turnover": fin.get("turnover"),
            },
            results,
        )

        if fin.get("gstin"):
            results["skipped"]["financial.gstin"] = (
                "Portal may retrieve this after PAN validation"
            )

    def _fill_employees(self, data: dict, fields: dict, results: dict) -> None:
        emp = data.get("employees", {})

        self._fill_mappings(
            {
                "employees.male": emp.get("male"),
                "employees.female": emp.get("female"),
                "employees.other": emp.get("other"),
                "employees.total": emp.get("total"),
            },
            results,
        )

    def _fill_nic(self, data: dict, fields: dict, results: dict) -> None:
        nics = data.get("nic_classifications", [])

        for index, nic in enumerate(nics):
            results.setdefault("nic_pending", []).append(
                {
                    "index": index,
                    "status": "Manual confirmation required",
                }
            )

    def _fill_optional_registrations(
        self,
        data: dict,
        fields: dict,
        results: dict,
    ) -> None:
        opt = data.get("optional_registrations", {})

        for key in ("gem", "treds", "ncs", "nsic", "skill_india"):
            if opt.get(key):
                results.setdefault("optional_pending", []).append(
                    {
                        "field": key,
                        "status": "Manual confirmation required",
                    }
                )

    def _fill_mappings(
        self,
        mappings: dict[str, Any],
        results: dict,
    ) -> None:
        """Fill only fields with confirmed, unique mappings."""

        for field_key, value in mappings.items():
            if value is None or str(value).strip() == "":
                results["skipped"][field_key] = "Empty value"
                continue

            element, reason = self._resolve_field(field_key)

            if element is None:
                results["failed"][field_key] = reason
                self.failed_fields[field_key] = reason
                continue

            try:
                expected = str(value)
                element.fill(expected)

                actual = element.input_value() or ""

                if actual.strip().casefold() == expected.strip().casefold():
                    self.filled_fields[field_key] = expected

                    # Store status, not the user's personal value.
                    results["filled"][field_key] = "verified"

                    logger.info("Field filled and verified: %s", field_key)
                else:
                    results["failed"][field_key] = (
                        "Entered value did not pass verification"
                    )
                    self.failed_fields[field_key] = "Verification mismatch"

            except Exception as exc:
                results["failed"][field_key] = (
                    f"Fill operation failed ({type(exc).__name__})"
                )
                self.failed_fields[field_key] = "Fill operation failed"

                logger.warning(
                    "Could not fill field %s (%s)",
                    field_key,
                    type(exc).__name__,
                )

    def _resolve_field(self, field_key: str) -> tuple[Any | None, str]:
        """Resolve exactly one confirmed and safe field."""

        page = self.browser.page

        if not page:
            return None, "No browser page"

        mapping = self.field_mappings.get(field_key)

        if not mapping:
            return None, "No confirmed portal mapping"

        selector = mapping.get("selector")
        expected_tag = mapping.get("tag", "").lower()
        expected_type = mapping.get("type", "").lower()

        if not selector:
            return None, "Mapping has no selector"

        if expected_tag not in {"input", "textarea"}:
            return None, "Unsupported mapped element type"

        if expected_tag == "input" and expected_type not in self.ALLOWED_TYPES:
            return None, "Unsupported input type"

        try:
            locator = page.locator(selector)
            count = locator.count()

            if count == 0:
                return None, "Mapped field not found"

            if count != 1:
                return None, "Ambiguous mapping: selector matched multiple fields"

            element = locator.nth(0)

            if not element.is_visible():
                return None, "Mapped field is not visible"

            if not element.is_enabled():
                return None, "Mapped field is disabled"

            details = element.evaluate(
                """el => ({
                    tag: el.tagName.toLowerCase(),
                    type: (el.type || '').toLowerCase(),
                    readOnly: Boolean(el.readOnly),
                    disabled: Boolean(el.disabled)
                })"""
            )

            if details["tag"] != expected_tag:
                return None, "Mapped element tag does not match"

            if expected_tag == "input" and details["type"] != expected_type:
                return None, "Mapped input type does not match"

            if details["readOnly"] or details["disabled"]:
                return None, "Mapped field is not editable"

            return element, "OK"

        except Exception as exc:
            logger.debug(
                "Field resolution failed for %s (%s)",
                field_key,
                type(exc).__name__,
            )
            return None, "Field resolution error"

    def _locate_field(self, field_key: str) -> Any | None:
        """Compatibility helper using strict field resolution."""

        element, _ = self._resolve_field(field_key)
        return element

    def verify_all(self, data: dict[str, Any]) -> dict[str, Any]:
        """Verify only fields successfully filled by this instance."""

        verification: dict[str, Any] = {
            "matched": 0,
            "mismatched": 0,
            "not_found": 0,
            "details": {},
        }

        if not self.browser.page:
            return verification

        for field_key, expected in self.filled_fields.items():
            element, reason = self._resolve_field(field_key)

            if element is None:
                verification["not_found"] += 1
                verification["details"][field_key] = reason
                continue

            try:
                actual = element.input_value() or ""

                if actual.strip().casefold() == expected.strip().casefold():
                    verification["matched"] += 1
                    verification["details"][field_key] = "matched"
                else:
                    verification["mismatched"] += 1
                    verification["details"][field_key] = "mismatched"

            except Exception:
                verification["not_found"] += 1
                verification["details"][field_key] = "verification_error"

        return verification

    def _flatten_data(self, data: dict) -> dict[str, Any]:
        """Flatten nested data into field-key/value pairs."""

        flat: dict[str, Any] = {}

        def flatten(obj: Any, prefix: str = "") -> None:
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_key = f"{prefix}.{key}" if prefix else key
                    flatten(value, new_key)

            elif isinstance(obj, list):
                for index, value in enumerate(obj):
                    flatten(value, f"{prefix}_{index}")

            else:
                flat[prefix] = obj

        flatten(data)
        return flat

    def should_block_submit(self) -> bool:
        """Return the configured final-submission safety setting."""

        return self.browser.block_final_submit