"""Pydantic models for structured Udyam registration data.

All financial missing values use null (never zero). Sensitive fields
are typed as Optional[str] and must never be logged or uploaded to AI.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class Entrepreneur(BaseModel):
    name: Optional[str] = Field(default=None, description="Entrepreneur name as on Aadhaar")
    mobile: Optional[str] = Field(default=None, description="Aadhaar-linked mobile number")
    email: Optional[str] = Field(default=None, description="Email address")


class Enterprise(BaseModel):
    name: Optional[str] = Field(default=None, description="Enterprise/trade name")
    organisation_type: Optional[str] = Field(default=None)
    business_activity: Optional[str] = Field(default=None)
    major_activity: Optional[str] = Field(default=None, description="Manufacturing or Services")
    date_of_commencement: Optional[str] = Field(default=None, description="DD/MM/YYYY")
    previous_registration: Optional[str] = Field(default=None, description="EM-II/UAM or N/A")


class Address(BaseModel):
    office_address: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = Field(default=None, description="6-digit PIN code")


class Plant(BaseModel):
    plant_name: Optional[str] = None
    plant_address: Optional[str] = None
    plant_district: Optional[str] = None
    plant_state: Optional[str] = None
    plant_pin: Optional[str] = None


class Bank(BaseModel):
    bank_name: Optional[str] = None
    # Sensitive - never log, never upload to AI
    ifsc_code: Optional[str] = Field(default=None, exclude=True)
    bank_account_number: Optional[str] = Field(default=None, exclude=True)


class Financial(BaseModel):
    investment: Optional[Decimal] = Field(default=None, description="Investment in INR, null if missing")
    turnover: Optional[Decimal] = Field(default=None, description="Turnover in INR, null if missing")
    # Sensitive GSTIN: never include in serialized output.
    gstin: Optional[str] = Field(default=None, exclude=True)
    gst_applicable: Optional[str] = Field(default=None, description="Yes/No")


class Employees(BaseModel):
    male: Optional[int] = Field(default=None, ge=0)
    female: Optional[int] = Field(default=None, ge=0)
    other: Optional[int] = Field(default=None, ge=0)
    total: Optional[int] = Field(default=None, ge=0)


class NICClassification(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    reasoning: Optional[str] = None
    is_primary: bool = False
    needs_confirmation: bool = True
    source: Optional[str] = None


class OptionalRegistrations(BaseModel):
    gem: Optional[str] = None
    treds: Optional[str] = None
    ncs: Optional[str] = None
    nsic: Optional[str] = None
    skill_india: Optional[str] = None


class ExtractionWarning(BaseModel):
    field: Optional[str] = None
    message: str
    severity: str = Field(default="info", description="info, warning, error")


class UdyamRegistrationData(BaseModel):
    """Complete structured registration data."""

    # Sensitive PAN: never include in serialized output.
    pan_number: Optional[str] = Field(default=None, exclude=True)
    entrepreneur: Entrepreneur = Field(default_factory=Entrepreneur)
    enterprise: Enterprise = Field(default_factory=Enterprise)
    address: Address = Field(default_factory=Address)
    plant: Plant = Field(default_factory=Plant)
    bank: Bank = Field(default_factory=Bank)
    financial: Financial = Field(default_factory=Financial)
    employees: Employees = Field(default_factory=Employees)
    nic_classifications: list[NICClassification] = Field(default_factory=list)
    optional_registrations: OptionalRegistrations = Field(default_factory=OptionalRegistrations)

    # Data quality tracking
    missing_fields: list[str] = Field(default_factory=list)
    invalid_fields: list[str] = Field(default_factory=list)
    conflicting_fields: list[str] = Field(default_factory=list)
    ambiguous_fields: list[str] = Field(default_factory=list)
    warnings: list[ExtractionWarning] = Field(default_factory=list)
    confidence: dict[str, float] = Field(default_factory=dict)

    # Source tracking
    source_text: Optional[str] = Field(default=None, exclude=True)
    extracted_at: Optional[str] = None

    def to_json(self, include_sensitive: bool = False) -> str:
        """Serialize to JSON. Sensitive fields excluded by default."""
        return self.model_dump_json(indent=2, exclude={"source_text"}, exclude_none=not include_sensitive)

    def to_dict_safe(self) -> dict[str, Any]:
        """Return a privacy-safe dict for logging/reporting."""
        data = self.model_dump(exclude={"source_text", "bank"})
        data["bank"] = {"bank_name": self.bank.bank_name}
        return data
