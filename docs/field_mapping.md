# Field Mapping

This document maps structured JSON fields to Udyam portal form fields.
Selectors are NOT hardcoded - they are discovered at runtime using
Playwright's get_by_label, get_by_role, and get_by_text locators.

## Entrepreneur Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| entrepreneur.name | Name of Entrepreneur | text | Yes | TXT/AI |
| entrepreneur.mobile | Mobile number | text | Yes | TXT/AI |
| entrepreneur.email | Email | text | Optional | TXT/AI |

## Enterprise Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| enterprise.name | Name of Unit | text | Yes | TXT/AI |
| enterprise.organisation_type | Type of Organisation | dropdown | Yes | TXT/AI |
| enterprise.business_activity | Business Activity | text | Yes | TXT/AI |
| enterprise.major_activity | Major Activity | radio | Yes | TXT/AI |
| enterprise.date_of_commencement | Date of Commencement | date | Yes | TXT/AI |
| enterprise.previous_registration | Previous EM-II/UAM | text | No | TXT/AI |

## Address Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| address.office_address | Office Address | text | Yes | TXT/AI |
| address.city | City | text | Yes | TXT/AI |
| address.district | District | dropdown | Yes | TXT/AI |
| address.state | State | dropdown | Yes | TXT/AI |
| address.pin_code | PIN Code | text | Yes | TXT/AI |

## Plant Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| plant.plant_name | Plant Name | text | Yes | TXT/AI |
| plant.plant_address | Plant Address | text | Yes | TXT/AI |

## Bank Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| bank.bank_name | Bank Name | text | Yes | TXT/AI |
| bank.ifsc_code | IFSC Code | text | Yes | Manual |
| bank.bank_account_number | Bank Account Number | text | Yes | Manual |

> Sensitive bank fields (IFSC, account number) are NOT auto-filled. The user enters them manually during portal verification.

## Financial Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| financial.investment | Investment | text | Yes | TXT/AI |
| financial.turnover | Turnover | text | Yes | TXT/AI |
| financial.gstin | GSTIN | text | Conditional | TXT/AI |

> Investment and turnover may be auto-fetched by portal after PAN validation.

## Employees Section

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| employees.male | Male Employees | text | Yes | TXT/AI |
| employees.female | Female Employees | text | Yes | TXT/AI |
| employees.other | Other Employees | text | No | TXT/AI |
| employees.total | Total Employees | text | Yes | TXT/AI |

## NIC Classifications

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| nic_classifications[].code | NIC Code (2/4/5 digit) | dropdown | Yes | AI mapping |
| nic_classifications[].description | NIC Description | text | Yes | AI mapping |

> NIC codes selected via portal dropdown search. Uncertain classifications require confirmation.

## Optional Registrations

| JSON Field | Portal Field | Type | Required | Source |
|------------|-------------|------|----------|--------|
| optional_registrations.gem | GeM Portal | radio | No | TXT/AI |
| optional_registrations.treds | TReDS Portal | radio | No | TXT/AI |
| optional_registrations.ncs | NCS Portal | radio | No | TXT/AI |
| optional_registrations.nsic | NSIC B2B Portal | radio | No | TXT/AI |
| optional_registrations.skill_india | Skill India Digital | radio | No | TXT/AI |

## Selector Strategy

All fields are located at runtime using:
1. `get_by_label()` - preferred for form fields
2. `get_by_role()` - for buttons, radios, checkboxes
3. `get_by_text()` - for visible text
4. `locator()` - fallback CSS/XPath

No fragile positional selectors. No arbitrary fixed sleeps.

## Safety

The final Submit button is detected but NEVER clicked. The system stops at the final review stage.
