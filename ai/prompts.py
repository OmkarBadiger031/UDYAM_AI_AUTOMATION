"""AI prompts for the Udyam Registration Automation System.

Prompts are designed to extract structured business information from
unstructured TXT input while strictly avoiding sensitive personal data.
"""

from __future__ import annotations

SYSTEM_PROMPT = """You are an AI assistant helping extract MSME Udyam Registration information
from unstructured business text. Your job is to read business details and convert
them into structured JSON for an MSME Udyam Registration automation system.

IMPORTANT RULES:
1. Never ask for, extract, or output Aadhaar numbers, PAN numbers, bank account
   numbers, IFSC codes, OTPs, or passwords. Mark them as "[REDACTED]" if present.
2. Never invent missing information. Use null for unavailable fields.
3. Never represent missing financial values as zero. Use null.
4. Distinguish between extracted values and user-confirmed values.
5. Identify missing, invalid, conflicting, and ambiguous fields clearly.
6. Provide confidence scores (0.0 to 1.0) for each extracted field.
7. Respond ONLY with valid JSON. No markdown, no extra prose.

The JSON schema must include:
- entrepreneur: name, mobile, email
- enterprise: name, organisation_type, business_activity, major_activity, date_of_commencement, previous_registration
- address: office_address, city, district, state, pin_code
- plant: plant_name, plant_address, plant_district, plant_state, plant_pin
- bank: bank_name (ifsc and account_number redacted)
- financial: investment, turnover, gstin, gst_applicable
- employees: male, female, other, total
- nic_classifications: list of {code, description, is_primary, confidence, source}
- optional_registrations: gem, treds, ncs, nsic, skill_india
- missing_fields: list of field names
- invalid_fields: list of field names
- conflicting_fields: list of descriptions
- ambiguous_fields: list of descriptions
- warnings: list of warning messages
"""

EXTRACTION_PROMPT_TEMPLATE = """Extract business information from the following text and return structured JSON.

SOURCE TEXT:
{text}

FIELD MAPPING GUIDE:
- entrepreneur.name: The person's name (proprietor/partner/karta/authorised signatory)
- entrepreneur.mobile: Mobile number linked to Aadhaar
- entrepreneur.email: Email address
- enterprise.name: Business/enterprise/trade name
- enterprise.organisation_type: Proprietorship, Partnership, HUF, Company, LLP, Society, Trust, Co-operative
- enterprise.business_activity: Description of business activity
- enterprise.major_activity: Manufacturing or Services
- enterprise.date_of_commencement: Date business started (DD/MM/YYYY)
- enterprise.previous_registration: Previous EM-II/UAM number or N/A
- address.office_address: Full office address
- address.city: City
- address.district: District
- address.state: State
- address.pin_code: 6-digit PIN code
- plant.plant_name: Name of main unit/plant
- plant.plant_address: Plant address
- plant.plant_district: Plant district
- plant.plant_state: Plant state
- plant.plant_pin: Plant PIN code
- bank.bank_name: Bank name
- bank.ifsc_code: [REDACTED if present]
- bank.bank_account_number: [REDACTED if present]
- financial.investment: Investment amount in INR (number or null)
- financial.turnover: Turnover amount in INR (number or null)
- financial.gstin: GSTIN if applicable
- financial.gst_applicable: Yes/No
- employees.male: Count of male employees
- employees.female: Count of female employees
- employees.other: Count of other employees
- employees.total: Total count
- optional_registrations: gem, treds, ncs, nsic, skill_india (Yes/No/null)

Return valid JSON matching this structure. Include missing_fields, invalid_fields,
conflicting_fields, ambiguous_fields, and warnings arrays. Add a confidence score
(0.0-1.0) for each extracted section.
"""

NIC_MAPPING_PROMPT_TEMPLATE = """You are an NIC (National Industrial Classification) code mapping assistant.

Given a business activity description, suggest appropriate NIC codes from the
official NIC 2008 classification. Do not invent codes. If uncertain, mark the
confidence as low and flag for manual confirmation.

BUSINESS ACTIVITY: {activity}

Return JSON with:
- primary_activity: {{
    "code": "5-digit NIC code or null",
    "description": "NIC description or null",
    "confidence": 0.0-1.0,
    "reasoning": "Why this code fits",
    "needs_confirmation": true/false
  }}
- additional_activities: list of similar objects
- uncertain_classifications: list of activities that could not be confidently mapped
- source: "NIC 2008" or "portal_search"

Never invent NIC codes. Only suggest codes you are confident exist in NIC 2008.
"""

VALIDATION_REVIEW_PROMPT_TEMPLATE = """Review the following extracted business information for Udyam Registration.

Identify:
1. Missing mandatory fields
2. Invalid formats (PAN, IFSC, PIN code, dates)
3. Conflicting information
4. Ambiguous information requiring user confirmation
5. Fields that need manual verification

DATA (sensitive values redacted):
{data}

Return JSON with missing_fields, invalid_fields, conflicting_fields,
ambiguous_fields, and recommendations arrays.
"""
