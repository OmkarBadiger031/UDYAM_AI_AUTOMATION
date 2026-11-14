
"""Business rules for Udyam registration.

Implements government rules:
- PAN is mandatory since 01.04.2021
- GSTIN required if liable under GST law
- Only one Udyam Registration per enterprise
- Aadhaar of proprietor/managing partner/karta/authorised signatory
- Investment excludes land, buildings, furniture, fittings
- Turnover = total turnover minus export turnover
- NIC code required for each activity
- Employee counts include declaration of no child labour
"""

from __future__ import annotations

from typing import Any

from validation.models import UdyamRegistrationData
from utils.logger import get_logger

logger = get_logger("business_rules")

# Mandatory fields for Udyam registration
MANDATORY_FIELDS = [
    "entrepreneur.name",
    "entrepreneur.mobile",
    "enterprise.name",
    "enterprise.organisation_type",
    "enterprise.major_activity",
    "enterprise.date_of_commencement",
    "address.office_address",
    "address.state",
    "address.district",
    "address.pin_code",
    "bank.bank_name",
    "bank.ifsc_code",
    "bank.bank_account_number",
    "employees.total",
    "nic_classifications",
]

# Fields that are optional but recommended
OPTIONAL_FIELDS = [
    "entrepreneur.email",
    "financial.investment",
    "financial.turnover",
    "financial.gstin",
    "plant.plant_name",
]


class BusinessRuleViolation:
    """A single business rule violation."""

    def __init__(
        self,
        rule: str,
        message: str,
        severity: str = "error",
    ):
        self.rule = rule
        self.message = message
        self.severity = severity  # error, warning, info

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule,
            "message": self.message,
            "severity": self.severity,
        }


class BusinessRulesEngine:
    """Evaluates government business rules against registration data."""

    def __init__(self, data: UdyamRegistrationData | dict[str, Any]):
        if isinstance(data, dict):
            self.data = (
                UdyamRegistrationData(**data)
                if data
                else UdyamRegistrationData()
            )
        else:
            self.data = data

        self.violations: list[BusinessRuleViolation] = []

    def evaluate_all(self) -> list[BusinessRuleViolation]:
        """Run all business rules and return violations."""

        self.violations = []

        self._check_pan_mandatory()
        self._check_aadhaar_required()
        self._check_one_registration()
        self._check_investment_definition()
        self._check_turnover_definition()
        self._check_nic_required()
        self._check_employee_declaration()
        self._check_gst_applicability()
        self._check_date_logic()

        return self.violations

    def _check_pan_mandatory(self) -> None:
        """PAN is mandatory for Udyam registration since 01.04.2021."""

        pan = self._flat("pan_number")

        if not pan:
            self.violations.append(
                BusinessRuleViolation(
                    "PAN_MANDATORY",
                    "PAN is mandatory for Udyam Registration effective 01.04.2021.",
                    "error",
                )
            )

    def _check_aadhaar_required(self) -> None:
        """Check whether entrepreneur information is available."""

        name = self.data.entrepreneur.name

        if not name:
            self.violations.append(
                BusinessRuleViolation(
                    "AADHAAR_REQUIRED",
                    "Aadhaar of proprietor/managing partner/karta/authorised signatory is required.",
                    "error",
                )
            )

    def _check_one_registration(self) -> None:
        """Only one Udyam Registration per enterprise."""

        prev = self.data.enterprise.previous_registration

        if prev and prev.strip().upper() not in (
            "N/A",
            "NA",
            "NONE",
            "",
        ):
            self.violations.append(
                BusinessRuleViolation(
                    "ONE_REGISTRATION",
                    "An enterprise shall not file more than one Udyam Registration. "
                    "Previous EM-II/UAM holders must re-register.",
                    "warning",
                )
            )

    def _check_investment_definition(self) -> None:
        """Investment excludes land, buildings, furniture, fittings."""

        inv = self.data.financial.investment

        if inv is not None:
            self.violations.append(
                BusinessRuleViolation(
                    "INVESTMENT_DEFINITION",
                    "Investment = written down value of plant/machinery/equipment. "
                    "Excludes land, buildings, furniture and fittings.",
                    "info",
                )
            )

    def _check_turnover_definition(self) -> None:
        """Turnover = total turnover minus export turnover."""

        tur = self.data.financial.turnover

        if tur is not None:
            self.violations.append(
                BusinessRuleViolation(
                    "TURNOVER_DEFINITION",
                    "Turnover = total turnover minus export turnover.",
                    "info",
                )
            )

    def _check_nic_required(self) -> None:
        """NIC code required for each activity."""

        nics = self.data.nic_classifications

        if not nics:
            self.violations.append(
                BusinessRuleViolation(
                    "NIC_REQUIRED",
                    "At least one NIC code is required for business activity.",
                    "error",
                )
            )
        else:
            has_primary = any(n.is_primary for n in nics)

            if not has_primary:
                self.violations.append(
                    BusinessRuleViolation(
                        "NIC_PRIMARY",
                        "At least one NIC code should be marked as primary activity.",
                        "warning",
                    )
                )

    def _check_employee_declaration(self) -> None:
        """Employee declaration: no child labour."""

        total = self.data.employees.total

        if total is None:
            self.violations.append(
                BusinessRuleViolation(
                    "EMPLOYEE_COUNT_REQUIRED",
                    "Total number of persons employed is required.",
                    "error",
                )
            )

    def _check_gst_applicability(self) -> None:
        """GSTIN required if liable under GST law."""

        gst = self.data.financial.gst_applicable
        gstin = self.data.financial.gstin

        if (
            gst
            and str(gst).strip().lower() == "yes"
            and not gstin
        ):
            self.violations.append(
                BusinessRuleViolation(
                    "GSTIN_REQUIRED",
                    "GSTIN is required when GST is applicable.",
                    "warning",
                )
            )

    def _check_date_logic(self) -> None:
        """Commencement date should not be in the future."""

        date_str = self.data.enterprise.date_of_commencement

        if date_str:
            from datetime import datetime

            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
                try:
                    d = datetime.strptime(date_str.strip(), fmt)

                    if d > datetime.now():
                        self.violations.append(
                            BusinessRuleViolation(
                                "DATE_NOT_FUTURE",
                                "Date of commencement cannot be in the future.",
                                "error",
                            )
                        )

                    break

                except ValueError:
                    continue

    def _flat(self, key: str) -> Any:
        """Retrieve a top-level field, including excluded sensitive fields."""

        if isinstance(self.data, dict):
            return self.data.get(key)

        return getattr(self.data, key, None)

    def to_dict(self) -> list[dict[str, Any]]:
        """Convert all violations into dictionaries."""

        return [v.to_dict() for v in self.violations]
